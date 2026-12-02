"""Serial private worker: no conversion in the HTTP server, no automatic retry."""
from contextlib import contextmanager
from pathlib import Path
import argparse
import logging
import os
import signal
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

from .job_domain import (Settings, SQLiteJobStore, LocalArtifacts, cleanup,
                        cleanup_local_orphans, cleanup_local_work)


log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def worker_lock(root):
    """Single supervisor across local HTTP processes and local worker instances."""
    root.mkdir(parents=True, exist_ok=True)
    with (root / "worker.lock").open("a+b") as handle:
        handle.seek(0)
        if os.name == "nt":
            import msvcrt
            if os.fstat(handle.fileno()).st_size == 0:
                handle.write(b"0"); handle.flush()
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as error:
                raise RuntimeError("Another local worker owns this queue.") from error
        else:
            import fcntl
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as error:
                raise RuntimeError("Another local worker owns this queue.") from error
        try:
            yield
        finally:
            if os.name == "nt":
                handle.seek(0); msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)


class LocalExecutor:
    def __init__(self, store, files, allow_oracle=False, command=None):
        self.store, self.files = store, files
        self.allow_oracle, self.command = allow_oracle, command

    def run_process(self, job, input_path, output_path, work):
        command = self.command or [sys.executable, "-B", "-m", "api.job_convert",
                                   str(input_path), str(output_path), job["profile"]]
        owned = None
        scratch = work / "scratch"
        scratch.mkdir()
        env = dict(os.environ, TEMP=str(scratch), TMP=str(scratch), TMPDIR=str(scratch))
        with (work / "process.log").open("wb") as errors:
            process = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE,
                                       stdout=subprocess.PIPE, stderr=errors,
                                       start_new_session=os.name != "nt", env=env)
            try:
                if os.name == "nt":
                    # Reuse tested experimental descendant containment; not a quality/RAM cap.
                    from tools.oracle_web_budget.resources import Job
                    owned = Job()
                    owned.assign(process)
                process.stdin.write(b"go\n"); process.stdin.flush()
                # communicate drains output and bounds startup AND conversion.
                process.communicate(timeout=max(.01, job["deadline_at"]-self.store.clock()))
                if process.returncode != 0:
                    raise RuntimeError("converter_failed")
            except BaseException:
                if owned is not None:
                    owned.terminate()
                elif os.name != "nt":
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                else:
                    process.kill()
                process.communicate()
                raise
            finally:
                if owned is not None:
                    owned.close()  # kills any remaining owned descendants even after success

    def submit(self, ticket):
        job_id, token = ticket["id"], ticket["token"]
        current = self.store.get(job_id)
        if (current is None or current["status"] != "processing"
                or current["token"] != token):
            return None  # stale/duplicate delivery must not touch existing artifacts
        try:
            if ticket["profile"] == "frozen-oracle" and not self.allow_oracle:
                raise RuntimeError("oracle_disabled")
            work_root = self.store.settings.root / "work"
            work_root.mkdir(exist_ok=True)
            with tempfile.TemporaryDirectory(prefix=f"{job_id}-{token}-", dir=work_root) as temporary:
                work = Path(temporary)
                input_path, output_path = work / ("input"+ticket["extension"]), work / "output.svg"
                self.files.copy_input(ticket, input_path)
                self.run_process(ticket, input_path, output_path, work)
                data = output_path.read_bytes()
                if not data or ET.fromstring(data).tag != "{http://www.w3.org/2000/svg}svg":
                    raise RuntimeError("invalid_result")
                self.store.finish(job_id, token,
                                  publish=lambda: self.files.put_result(job_id, data))
        except Exception as error:
            code = ("timeout" if isinstance(error, subprocess.TimeoutExpired)
                    else "oracle_disabled" if str(error) == "oracle_disabled" else "conversion_failed")
            log.warning("Job %s failed: %s", job_id, code)
            current = self.store.get(job_id)
            if current is not None and current["token"] == token:
                self.store.finish(job_id, token, code)
                self.files.remove(job_id)  # partial/full orphan output is never accessible
        finally:
            self.files.drop_input(ticket)
        return None


def run_worker(settings, once=False, allow_oracle=False):
    store, files = SQLiteJobStore(settings), LocalArtifacts(settings.root)
    executor = LocalExecutor(store, files, allow_oracle)
    with worker_lock(settings.root):
        # On Windows the previous supervisor's KILL_ON_JOB_CLOSE killed its children.
        # POSIX abrupt parent death needs container/process supervisor containment.
        if os.name != "nt" and store.has_processing():
            raise RuntimeError("Confirm old process/container termination before recovery on POSIX.")
        for job_id in store.recover():
            files.remove(job_id)
        while True:
            cleanup(store, files)
            cleanup_local_orphans(store, files)
            cleanup_local_work(store)
            ticket = store.claim()
            if ticket is not None:
                executor.submit(ticket)  # synchronous HERE, never in HTTP; exactly one at a time
            if once:
                return
            if ticket is None:
                time.sleep(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PRIVATE serial ChromaPath job worker")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--allow-oracle", action="store_true")
    args = parser.parse_args()
    run_worker(Settings.environment(), args.once, args.allow_oracle)
