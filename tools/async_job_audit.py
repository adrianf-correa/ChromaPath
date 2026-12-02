"""Local loopback HTTP + serial worker proof; no cloud runs, no performance study."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from src.preprocess import preprocess_and_vectorize


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/backend-investigation/async-jobs"


def audit(input_path, profile):
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="chromapath-http-proof-") as temporary:
        work = Path(temporary)
        token = secrets.token_urlsafe(32)
        env = dict(os.environ, CHROMAPATH_JOBS_ROOT=str(work/"jobs"),
                   CHROMAPATH_JOBS_TOKEN=token, CHROMAPATH_JOBS_PROFILE=profile)
        with socket.socket() as bound:
            bound.bind(("127.0.0.1", 0)); port = bound.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        def call(method, path, body=None, content_type=None):
            headers = {"Authorization": "Bearer "+token}
            if content_type:
                headers["Content-Type"] = content_type
            req = Request(base+path, data=body, headers=headers, method=method)
            try:
                with urlopen(req, timeout=10) as response:
                    return response.status, response.read()
            except HTTPError as error:
                return error.code, error.read()
        def submit():
            boundary = "ChromaPathAuditBoundary"
            data = input_path.read_bytes()
            body = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
                    f'filename="input{input_path.suffix}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()
            body += data+f"\r\n--{boundary}--\r\n".encode()
            code, result = call("POST", "/jobs", body, f"multipart/form-data; boundary={boundary}")
            assert code == 202, (code, result)
            return json.loads(result)
        with (work/"http.log").open("wb") as log:
            server = subprocess.Popen([sys.executable, "-B", "-m", "uvicorn",
                "api.jobs_app:configured_app", "--factory", "--host", "127.0.0.1",
                "--port", str(port)], cwd=ROOT, env=env, stdout=log, stderr=log)
            worker = None
            try:
                deadline = time.monotonic()+20
                while True:
                    try:
                        if call("GET", "/jobs/missing")[0] == 404:
                            break
                    except URLError:
                        pass
                    if server.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError("HTTP startup failed; see temporary server log.")
                    time.sleep(.05)
                first, second = submit(), submit()
                assert first["status"] == second["status"] == "queued"
                assert call("GET", first["status_url"]+"/result")[0] == 409
                # Independent existing public pipeline, not new fit/quality logic.
                expected = work/"expected.svg"
                preprocess_and_vectorize(input_path, expected, use_oracle=profile == "frozen-oracle")
                with (work/"worker.log").open("wb") as worker_log:
                    command = [sys.executable, "-B", "-m", "api.job_worker", "--once"]
                    if profile == "frozen-oracle":
                        command.append("--allow-oracle")
                    worker = subprocess.Popen(command, cwd=ROOT, env=env,
                                              stdout=worker_log, stderr=worker_log)
                    worker_pid = worker.pid
                    states = ["queued"]
                    deadline = time.monotonic()+620
                    while True:
                        code, data = call("GET", first["status_url"])
                        job = json.loads(data)
                        assert code == 200
                        if job["status"] != states[-1]:
                            states.append(job["status"])
                        other = json.loads(call("GET", second["status_url"])[1])
                        assert other["status"] == "queued", other
                        if job["status"] in {"completed", "failed"}:
                            break
                        if time.monotonic() > deadline:
                            raise RuntimeError("Worker exceeded the audit deadline.")
                        time.sleep(.05)
                    worker.wait(timeout=15)
                assert worker.returncode == 0 and job["status"] == "completed", job
                assert states == ["queued", "processing", "completed"], states
                code, data = call("GET", first["status_url"]+"/result")
                assert code == 200 and data == expected.read_bytes()
                report = dict(profile=profile,real_loopback_http=True,post_status=202,
                    states=states,second_job_remained_queued=True,
                    http_pid=server.pid,worker_pid=worker_pid,processes_separate=server.pid!=worker_pid,
                    svg_byte_exact_against_existing_pipeline=True,
                    result_sha256=hashlib.sha256(data).hexdigest(),
                    input_sha256=hashlib.sha256(input_path.read_bytes()).hexdigest(),
                    no_candidate_or_protocol_changes=True,no_provider_run=True,
                    input_and_results_removed_with_temporary_directory=True)
                (OUT/f"{profile}-complete-flow.json").write_text(
                    json.dumps(report, indent=2), encoding="utf-8")
                print(json.dumps(report), flush=True)
            finally:
                if worker is not None and worker.poll() is None:
                    worker.terminate(); worker.wait(timeout=15)
                server.terminate(); server.wait(timeout=15)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--profile", choices=("legacy", "frozen-oracle"), default="legacy")
    args = parser.parse_args()
    audit(args.input.resolve(), args.profile)
