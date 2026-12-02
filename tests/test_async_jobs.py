"""Private HTTP contracts and local serial execution; no provider deployment."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

from PIL import Image
from api.job_domain import (Settings, SQLiteJobStore, LocalArtifacts, QueueFull,
                           cleanup, cleanup_local_orphans, cleanup_local_work)
from api.jobs_app import create_app
from api.job_worker import LocalExecutor, worker_lock, run_worker
from api.render_executor import RenderExecutor, workflow_app


TOKEN = "test-private-token-not-a-production-secret"
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><path d="M1 1h10v10H1z"/></svg>'


def png():
    stream = io.BytesIO()
    Image.new("RGB", (16, 16), "#31abc1").save(stream, format="PNG")
    return stream.getvalue()


async def request(app, method, path, body=b"", headers=None, authenticated=True):
    sent = []
    base = [(b"host", b"localhost")]
    if authenticated:
        base.append((b"authorization", ("Bearer "+TOKEN).encode()))
    base += headers or []
    delivered = False
    async def receive():
        nonlocal delivered
        if not delivered:
            delivered = True
            return {"type": "http.request", "body": body, "more_body": False}
        await asyncio.Event().wait()
    async def send(message):
        sent.append(message)
    await app({"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
               "method": method, "scheme": "http", "path": path, "raw_path": path.encode(),
               "query_string": b"", "root_path": "", "headers": base,
               "server": ("localhost", 80), "client": ("127.0.0.1", 123)}, receive, send)
    starts = [m for m in sent if m["type"] == "http.response.start"]
    assert len(starts) == 1, sent
    data = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return starts[0]["status"], data, dict(starts[0]["headers"])


def multipart(data, name="logo.png"):
    boundary = b"ChromaPathTestBoundary"
    body = b"--"+boundary+b'\r\nContent-Disposition: form-data; name="file"; filename="'+name.encode()+b'"\r\nContent-Type: image/png\r\n\r\n'+data+b"\r\n--"+boundary+b"--\r\n"
    return body, [(b"content-type", b"multipart/form-data; boundary="+boundary)]


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.now = [100.]
        self.settings = Settings(Path(self.temp.name), TOKEN, max_pending=2, timeout=20,
                                 result_ttl=60, queued_ttl=100)
        self.store = SQLiteJobStore(self.settings, lambda: self.now[0])
        self.files = LocalArtifacts(self.settings.root)

    def tearDown(self):
        self.temp.cleanup()

    def add(self):
        job_id = uuid.uuid4().hex
        self.files.put_input(job_id, ".png", io.BytesIO(png()))
        return self.store.create(job_id, "logo.svg", ".png", "legacy")

    def test_fifo_and_only_one_global_processing_job(self):
        first, second = self.add(), self.add()
        self.assertEqual(self.store.claim()["id"], first["id"])
        self.assertIsNone(SQLiteJobStore(self.settings, self.store.clock).claim())
        self.assertEqual(self.store.get(second["id"])["status"], "queued")
        with self.assertRaises(QueueFull):
            self.store.create(uuid.uuid4().hex, "logo.svg", ".png", "legacy")

    def test_atomic_claim_under_simultaneous_workers(self):
        self.add(); self.add()
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda _: self.store.claim(), range(2)))
        self.assertEqual(sum(r is not None for r in results), 1)

    def test_fencing_and_no_late_completion(self):
        job = self.add()
        ticket = self.store.claim()
        self.assertFalse(self.store.finish(job["id"], "wrong"))
        self.now[0] += 21
        self.assertEqual(self.store.get(job["id"])["status"], "failed")
        self.assertIsNone(self.store.claim())
        self.assertFalse(self.store.finish(job["id"], ticket["token"]))
        self.assertEqual(self.store.get(job["id"])["error"], "timeout")

    def test_job_started_near_queue_expiry_keeps_its_processing_window(self):
        job = self.add()
        self.now[0] += 99
        ticket = self.store.claim()
        self.now[0] += 2
        current = self.store.get(job["id"])
        self.assertEqual(current["status"], "processing")
        self.assertGreater(current["expires_at"], ticket["deadline_at"])

    def test_expiration_deletes_files_and_metadata(self):
        job = self.add(); self.now[0] += 101
        self.assertIsNone(self.store.get(job["id"]))
        cleanup(self.store, self.files)
        self.assertNotIn(job["id"], self.store.known_ids())
        self.assertFalse(self.files.directory(job["id"]).exists())

    def test_lost_expired_job_loses_files_without_releasing_execution_slot(self):
        job = self.add(); ticket = self.store.claim()
        work = self.settings.root/"work"/f"{job['id']}-{ticket['token']}-orphan"
        work.mkdir(parents=True); (work/"input.png").write_bytes(png())
        self.now[0] += 101
        self.assertIsNone(self.store.get(job["id"]))
        cleanup(self.store, self.files); cleanup_local_work(self.store)
        self.assertFalse(self.files.directory(job["id"]).exists())
        self.assertFalse(work.exists())
        self.assertTrue(self.store.has_processing())
        self.assertIsNone(self.store.claim())

    def test_completed_result_has_terminal_ttl(self):
        job = self.add(); ticket = self.store.claim()
        self.files.put_result(job["id"], SVG)
        self.assertTrue(self.store.finish(job["id"], ticket["token"]))
        self.now[0] += 59
        self.assertEqual(self.files.result(job["id"]), SVG)
        self.now[0] += 2
        cleanup(self.store, self.files)
        self.assertIsNone(self.store.get(job["id"]))

    def test_stale_attempt_cannot_publish(self):
        job = self.add(); ticket = self.store.claim()
        publish = unittest.mock.Mock()
        self.assertFalse(self.store.finish(job["id"], "wrong", publish=publish))
        publish.assert_not_called()
        self.now[0] += 21
        self.assertFalse(self.store.finish(job["id"], ticket["token"], publish=publish))
        publish.assert_not_called()

    def test_recovery_fails_inflight_and_invalidates_token(self):
        job = self.add(); ticket = self.store.claim()
        self.assertEqual(self.store.recover(), [job["id"]])
        self.assertEqual(self.store.get(job["id"])["error"], "worker_lost")
        self.assertFalse(self.store.finish(job["id"], ticket["token"]))

    def test_cleanup_never_removes_active_scratch(self):
        self.add(); ticket = self.store.claim()
        path = self.settings.root/"work"/f"{ticket['id']}-{ticket['token']}-test"
        path.mkdir(parents=True); (path/"data").write_bytes(b"private")
        cleanup_local_work(self.store)
        self.assertTrue(path.exists())
        self.store.recover(); cleanup_local_work(self.store)
        self.assertFalse(path.exists())

    def test_artifacts_reject_traversal(self):
        with self.assertRaises(ValueError):
            self.files.remove("../../")
        with self.assertRaises(ValueError):
            self.files.put_input(uuid.uuid4().hex, "/outside", io.BytesIO(b""))

    def test_orphan_upload_cleanup_preserves_unrelated_directory(self):
        orphan = uuid.uuid4().hex
        self.files.put_input(orphan, ".png", io.BytesIO(png()))
        path = self.files.directory(orphan)
        os.utime(path, (1, 1))
        unrelated = self.files.root/"not-a-job"
        unrelated.mkdir()
        self.now[0] += 200
        cleanup_local_orphans(self.store, self.files)
        self.assertFalse(path.exists())
        self.assertTrue(unrelated.exists())


class HTTPTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.settings = Settings(Path(self.temp.name), TOKEN, max_pending=2)
        self.store = SQLiteJobStore(self.settings)
        self.files = LocalArtifacts(self.settings.root)
        self.app = create_app(self.settings, self.store, self.files)

    def tearDown(self):
        self.temp.cleanup()

    async def upload(self, data=None, name="logo.png"):
        body, headers = multipart(png() if data is None else data, name)
        return await request(self.app, "POST", "/jobs", body, headers)

    async def test_post_returns_202_without_calling_converter(self):
        with patch("src.preprocess.preprocess_and_vectorize", side_effect=AssertionError("HTTP converted")):
            status, data, headers = await self.upload()
        self.assertEqual(status, 202)
        job = json.loads(data)
        self.assertEqual(job["status"], "queued")
        self.assertIsNone(job["progress"])
        self.assertNotIn("token", job)
        self.assertEqual(headers[b"location"].decode(), job["status_url"])
        self.assertEqual(self.store.get(job["job_id"])["profile"], "legacy")

    async def test_status_result_and_failed_result_contracts(self):
        _, data, _ = await self.upload()
        job = json.loads(data); base = job["status_url"]
        self.assertEqual((await request(self.app, "GET", base+"/result"))[0], 409)
        ticket = self.store.claim()
        self.assertEqual(json.loads((await request(self.app, "GET", base))[1])["status"], "processing")
        self.files.put_result(ticket["id"], SVG)
        self.store.finish(ticket["id"], ticket["token"])
        code, body, headers = await request(self.app, "GET", base+"/result")
        self.assertEqual((code, body), (200, SVG))
        self.assertIn(b"attachment", headers[b"content-disposition"])
        self.assertEqual(headers[b"cache-control"], b"no-store")
        _, data, _ = await self.upload()
        failed = json.loads(data); ticket = self.store.claim()
        self.store.finish(ticket["id"], ticket["token"], "conversion_failed")
        self.assertEqual((await request(self.app, "GET", failed["status_url"]+"/result"))[0], 409)
        self.assertEqual(json.loads((await request(self.app, "GET", failed["status_url"]))[1])["error"]["code"], "conversion_failed")

    async def test_private_before_body_parsing_and_preflight(self):
        self.assertEqual((await request(self.app, "POST", "/jobs", b"broken", authenticated=False))[0], 401)
        code, _, headers = await request(self.app, "OPTIONS", "/jobs", authenticated=False,
            headers=[(b"origin", b"http://localhost:5173"), (b"access-control-request-method", b"POST"),
                     (b"access-control-request-headers", b"authorization,content-type")])
        self.assertEqual(code, 200)
        self.assertEqual(headers[b"access-control-allow-origin"], b"http://localhost:5173")

    async def test_invalid_empty_mismatched_and_unknown(self):
        for data, name in ((b"", "a.png"), (b"not PNG", "a.png"), (png(), "a.jpg"), (png(), "a.exe")):
            self.assertEqual((await self.upload(data, name))[0], 400)
        self.assertFalse(self.store.known_ids())
        self.assertEqual((await request(self.app, "GET", "/jobs/no-such-id"))[0], 404)

    async def test_full_queue_and_expiration(self):
        await self.upload(); await self.upload()
        self.assertEqual((await self.upload())[0], 503)
        self.assertEqual(len(list(self.files.root.iterdir())), 2)
        self.store.clock = lambda: time.time()+4000
        job_id = next(iter(self.store.known_ids()))
        self.assertEqual((await request(self.app, "GET", "/jobs/"+job_id))[0], 404)
        cleanup(self.store, self.files)
        self.assertFalse(list(self.files.root.iterdir()))

    async def test_body_cap_before_multipart_parsing(self):
        app = create_app(Settings(self.settings.root, TOKEN, upload_bytes=64), self.store, self.files)
        body, headers = multipart(b"x"*66000)
        self.assertEqual((await request(app, "POST", "/jobs", body, headers))[0], 413)
        self.assertFalse(self.store.known_ids())

    async def test_legacy_endpoint_is_not_replaced(self):
        from api.app import app
        body, headers = multipart(png())
        with patch("api.app.preprocess_and_vectorize") as convert:
            def write(input_path, output_path):
                output_path.write_bytes(SVG)
                return output_path
            convert.side_effect = write
            code, data, _ = await request(app, "POST", "/vectorize", body, headers)
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(data)["svg"], SVG.decode())
        self.assertNotIn("/jobs", {route.path for route in app.routes})


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.settings = Settings(Path(self.temp.name), TOKEN)
        self.store = SQLiteJobStore(self.settings)
        self.files = LocalArtifacts(self.settings.root)
        self.job_id = uuid.uuid4().hex
        self.files.put_input(self.job_id, ".png", io.BytesIO(png()))
        self.store.create(self.job_id, "logo.svg", ".png", "legacy")

    def tearDown(self):
        self.temp.cleanup()

    def test_real_separate_process_matches_legacy_pipeline(self):
        from src.preprocess import preprocess_and_vectorize
        direct_in, direct_out = self.settings.root/"direct.png", self.settings.root/"direct.svg"
        direct_in.write_bytes(png())
        preprocess_and_vectorize(direct_in, direct_out)
        ticket = self.store.claim()
        LocalExecutor(self.store, self.files).submit(ticket)
        self.assertEqual(self.store.get(self.job_id)["status"], "completed")
        self.assertEqual(self.files.result(self.job_id), direct_out.read_bytes())
        self.assertFalse((self.files.directory(self.job_id)/"input.png").exists())
        self.assertFalse(list((self.settings.root/"work").iterdir()))

    def test_failure_after_partial_svg_never_publishes(self):
        executor = LocalExecutor(self.store, self.files)
        def fail(job, source, output, work):
            output.write_bytes(b"<svg partial")
            raise RuntimeError("private stack / secret")
        executor.run_process = fail
        executor.submit(self.store.claim())
        job = self.store.get(self.job_id)
        self.assertEqual((job["status"], job["error"]), ("failed", "conversion_failed"))
        self.assertFalse(self.files.directory(self.job_id).exists())

    def test_nonzero_child_after_partial_svg_never_publishes(self):
        executor=LocalExecutor(self.store,self.files)
        original=executor.run_process
        def fail(job,source,output,work):
            code=("import sys,pathlib;sys.stdin.readline();"
                  "pathlib.Path(sys.argv[1]).write_bytes(b'<svg partial');sys.exit(1)")
            executor.command=[sys.executable,"-c",code,str(output)]
            original(job,source,output,work)
        executor.run_process=fail
        executor.submit(self.store.claim())
        self.assertEqual(self.store.get(self.job_id)["status"],"failed")
        self.assertFalse(self.files.directory(self.job_id).exists())

    def test_duplicate_delivery_keeps_completed_result(self):
        ticket = self.store.claim()
        self.files.put_result(self.job_id, SVG)
        self.store.finish(self.job_id, ticket["token"])
        executor = LocalExecutor(self.store, self.files)
        with patch.object(executor, "run_process", side_effect=AssertionError("duplicate executed")):
            executor.submit(ticket)
        self.assertEqual(self.files.result(self.job_id), SVG)
        self.assertEqual(self.store.get(self.job_id)["status"], "completed")

    def test_timeout_kills_owned_process_and_does_not_publish(self):
        ticket = self.store.claim()
        ticket["deadline_at"] = time.time()+.5
        command = [sys.executable, "-c", "import time; time.sleep(30)"]
        began = time.monotonic()
        LocalExecutor(self.store, self.files, command=command).submit(ticket)
        self.assertLess(time.monotonic()-began, 5)
        self.assertEqual(self.store.get(self.job_id)["error"], "timeout")
        self.assertFalse(self.files.directory(self.job_id).exists())

    def test_all_pipeline_temporary_files_stay_inside_job_scratch(self):
        executor = LocalExecutor(self.store, self.files)
        original = executor.run_process
        def run(job, source, output, work):
            code = ("import tempfile, pathlib, sys; "
                    "assert pathlib.Path(tempfile.gettempdir()).parent == pathlib.Path(sys.argv[1]).parent; "
                    "tempfile.mkdtemp(prefix='intermediate-'); "
                    f"pathlib.Path(sys.argv[1]).write_bytes({SVG!r})")
            executor.command = [sys.executable, "-c", code, str(output)]
            original(job, source, output, work)
        executor.run_process = run
        executor.submit(self.store.claim())
        self.assertEqual(self.store.get(self.job_id)["status"], "completed")
        self.assertFalse(list((self.settings.root/"work").iterdir()))

    @unittest.skipUnless(os.name == "nt", "Windows Job containment; Linux needs deployment validation")
    def test_timeout_terminates_owned_descendants_too(self):
        from tools.oracle_web_budget.resources import Job
        reports = []
        class ObservedJob(Job):
            def close(self):
                if self.handle:
                    reports.append(self.report())
                super().close()
        ticket = self.store.claim()
        ticket["deadline_at"] = time.time()+1
        code = ("import sys,subprocess,time; sys.stdin.readline(); "
                "subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)']);time.sleep(30)")
        with patch("tools.oracle_web_budget.resources.Job", ObservedJob):
            LocalExecutor(self.store, self.files, command=[sys.executable, "-c", code]).submit(ticket)
        self.assertEqual(self.store.get(self.job_id)["error"], "timeout")
        self.assertEqual(reports[-1]["active_processes"], 0)
        self.assertEqual(reports[-1]["total_processes"], 2)

    def test_oracle_requires_worker_opt_in(self):
        with self.store.connection() as db:
            db.execute("UPDATE jobs SET profile='frozen-oracle' WHERE id=?", (self.job_id,))
        executor = LocalExecutor(self.store, self.files)
        with patch.object(executor, "run_process", side_effect=AssertionError("oracle started")):
            executor.submit(self.store.claim())
        self.assertEqual(self.store.get(self.job_id)["error"], "oracle_disabled")

    def test_only_one_local_supervisor_can_start(self):
        with worker_lock(self.settings.root):
            with self.assertRaisesRegex(RuntimeError, "Another local worker"):
                with worker_lock(self.settings.root):
                    pass

    def test_queue_survives_http_restart_and_worker_processes_once(self):
        restarted = SQLiteJobStore(self.settings)
        self.assertEqual(restarted.get(self.job_id)["status"], "queued")
        run_worker(self.settings, once=True)
        self.assertEqual(restarted.get(self.job_id)["status"], "completed")

    def test_private_band_transport_uses_existing_frozen_pipeline(self):
        from api.job_convert import convert
        from src.oracle import transport
        with patch("src.preprocess.preprocess_and_vectorize") as pipeline:
            def inspect(*args, **kwargs):
                self.assertEqual(kwargs, {"use_oracle": True})
                with patch.object(transport.Session.__bases__[0], "__init__", return_value=None) as init:
                    transport.Session("runtime", "directory", mode="full-pipe")
                self.assertEqual(init.call_args.kwargs["mode"], "band-pipe")
                self.assertEqual(init.call_args.kwargs["strip_native_rows"], 128)
                self.assertFalse(init.call_args.kwargs["renderer_cache"])
            pipeline.side_effect = inspect
            convert(Path("input"), Path("output"), "frozen-oracle")


class ProviderBoundaryTests(unittest.TestCase):
    def test_render_dispatch_uses_only_claimed_id_and_fence_not_binary(self):
        client = SimpleNamespace(workflows=SimpleNamespace(start_task=unittest.mock.Mock(return_value=SimpleNamespace(id="run-1"))))
        executor = RenderExecutor(client, "workflow/vectorize_private")
        ticket = dict(id="abc", status="processing", token="private-fence", profile="frozen-oracle")
        self.assertEqual(executor.submit(ticket), "run-1")
        client.workflows.start_task.assert_called_once_with(
            "workflow/vectorize_private", {"job_id": "abc", "attempt_token": "private-fence"},
            idempotency_key="chromapath:abc:private-fence")
        with self.assertRaises(ValueError):
            executor.submit(dict(ticket, status="queued"))

    def test_render_task_flex_timeout_and_no_retry_are_isolated(self):
        class Workflows:
            def task(self, **kwargs):
                self.options = kwargs
                def decorate(function):
                    self.function = function
                    return function
                return decorate
        execute = unittest.mock.Mock()
        app = workflow_app(execute, Workflows, lambda **kw: kw)
        self.assertEqual(app.options, dict(name="vectorize_private", plan="flex",
            timeout_seconds=600, retry=dict(max_retries=0, wait_duration_ms=1000)))
        self.assertEqual(app.function(None, "id", "fence"), {"job_id": "id"})
        execute.assert_called_once_with("id", "fence")

    def test_private_settings_fail_closed(self):
        with self.assertRaises(ValueError):
            Settings(Path("not-created"), "")


if __name__ == "__main__":
    unittest.main()
