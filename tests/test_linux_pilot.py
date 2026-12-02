"""Host-neutral serial coordination tests; NOT evidence of Linux oracle parity."""
import asyncio
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch
import uuid

from api.job_domain import Settings,SQLiteJobStore,LocalArtifacts
from api.jobs_app import create_app
from api.render_executor import RenderExecutor
from tools.pilot_serial_dispatch import SQLiteExecutionLedger,SerialDispatcher
from tools.linux_pilot_preflight import validate
from test_async_jobs import TOKEN,SVG,png,request,multipart


class OfflineExecutor:
    def __init__(self):
        self.calls=[];self.states={};self.uncertain=False
    def submit(self,ticket):
        self.calls.append(ticket)
        if self.uncertain:raise TimeoutError("ambiguous dispatch")
        run_id="offline-"+ticket["id"]
        self.states[run_id]="pending"
        return run_id
    def status(self,run_id):
        return self.states[run_id]


class SerialCoordinationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.now=[100.]
        self.settings=Settings(Path(self.temp.name),TOKEN,max_pending=6)
        self.store=SQLiteJobStore(self.settings,lambda:self.now[0])
        self.files=LocalArtifacts(self.settings.root)
        self.ledger=SQLiteExecutionLedger(self.settings.root/"jobs.sqlite3")
        self.executor=OfflineExecutor()
        self.dispatch=SerialDispatcher(self.store,self.ledger,self.executor)
    def tearDown(self):self.temp.cleanup()
    def add(self):
        job_id=uuid.uuid4().hex
        self.files.put_input(job_id,".png",io.BytesIO(png()))
        self.store.create(job_id,"input.svg",".png","legacy")
        return job_id
    def complete(self,job_id,data=SVG):
        ticket=next(x for x in self.executor.calls if x["id"]==job_id)
        self.store.finish(job_id,ticket["token"],publish=lambda:self.files.put_result(job_id,data))
        self.executor.states["offline-"+job_id]="completed"

    def test_three_fifo_jobs_and_no_next_before_provider_terminal(self):
        first,second,third=[self.add() for _ in range(3)]
        self.assertEqual(self.dispatch.tick(),"dispatched")
        self.assertEqual(self.executor.calls[0]["id"],first)
        self.assertEqual(self.dispatch.tick(),"active")
        self.complete(first)
        self.executor.states["offline-"+first]="running"
        self.assertEqual(self.dispatch.tick(),"active")
        self.assertEqual(len(self.executor.calls),1)
        self.executor.states["offline-"+first]="completed"
        self.assertEqual(self.dispatch.tick(),"terminal")
        self.assertEqual(self.dispatch.tick(),"dispatched")
        self.assertEqual(self.executor.calls[-1]["id"],second)
        self.assertEqual(self.store.get(third)["status"],"queued")

    def test_first_failure_releases_only_after_confirmed_termination(self):
        first,second=self.add(),self.add()
        self.dispatch.tick();self.executor.states["offline-"+first]="failed"
        self.assertEqual(self.dispatch.tick(),"terminal")
        self.assertEqual(self.store.get(first)["status"],"failed")
        self.assertEqual(self.dispatch.tick(),"dispatched")
        self.assertEqual(self.executor.calls[-1]["id"],second)
        self.assertFalse((self.files.directory(first)/"result.svg").exists())

    def test_timeout_does_not_start_second_while_executor_running(self):
        first,second=self.add(),self.add()
        self.dispatch.tick();self.now[0]+=601
        self.assertEqual(self.store.get(first)["status"],"failed")
        self.assertEqual(self.dispatch.tick(),"active")
        self.assertEqual(self.store.get(second)["status"],"queued")
        self.executor.states["offline-"+first]="failed"
        self.assertEqual(self.dispatch.tick(),"terminal")
        self.assertEqual(self.dispatch.tick(),"dispatched")

    def test_restart_keeps_remote_reference_without_redelivery(self):
        first=self.add();self.add();self.dispatch.tick()
        restarted=SerialDispatcher(SQLiteJobStore(self.settings,self.store.clock),
            SQLiteExecutionLedger(self.ledger.path),self.executor)
        self.assertEqual(restarted.tick(),"active")
        self.assertEqual(len(self.executor.calls),1)
        self.complete(first)
        self.assertEqual(restarted.tick(),"terminal")

    def test_duplicate_delivery_cannot_replace_completed_svg(self):
        first=self.add();self.dispatch.tick();ticket=self.executor.calls[0]
        self.complete(first)
        self.assertFalse(self.store.finish(first,ticket["token"],publish=lambda:self.files.put_result(first,b"wrong")))
        self.assertEqual(self.files.result(first),SVG)
        self.assertEqual(self.dispatch.tick(),"terminal")
        self.assertEqual(self.dispatch.tick(),"idle")
        self.assertEqual(len(self.executor.calls),1)

    def test_uncertain_dispatch_never_blindly_retries_or_frees_slot(self):
        self.add();second=self.add();self.executor.uncertain=True
        self.assertEqual(self.dispatch.tick(),"dispatch_unknown")
        restarted=SerialDispatcher(self.store,SQLiteExecutionLedger(self.ledger.path),self.executor)
        self.assertEqual(restarted.tick(),"dispatch_unknown")
        self.assertEqual(len(self.executor.calls),1)
        self.assertEqual(self.store.get(second)["status"],"queued")

    def test_expired_hidden_attempt_still_needs_provider_termination(self):
        first=self.add();self.dispatch.tick();self.now[0]+=4000
        self.assertIsNone(self.store.get(first))
        self.assertEqual(self.dispatch.tick(),"active")
        self.executor.states["offline-"+first]="failed"
        self.assertEqual(self.dispatch.tick(),"terminal")
        self.assertFalse(self.store.has_processing())

    def test_unknown_provider_state_is_not_success(self):
        first=self.add();self.dispatch.tick()
        self.executor.states["offline-"+first]="future_unknown_state"
        self.assertEqual(self.dispatch.tick(),"active")
        self.assertTrue(self.store.has_processing())


class PilotHTTPTests(unittest.IsolatedAsyncioTestCase):
    async def test_two_simultaneous_uploads_and_job_bound_results(self):
        with tempfile.TemporaryDirectory() as root:
            settings=Settings(Path(root),TOKEN)
            store=SQLiteJobStore(settings);files=LocalArtifacts(settings.root)
            app=create_app(settings,store,files)
            body,headers=multipart(png(), "../../untrusted.png")
            replies=await asyncio.gather(*[request(app,"POST","/jobs",body,headers) for _ in range(2)])
            ids=[json.loads(r[1])["job_id"] for r in replies]
            self.assertTrue(all(r[0]==202 for r in replies))
            self.assertNotEqual(ids[0],ids[1])
            for index,job_id in enumerate(ids):
                ticket=store.claim(job_id)
                value=SVG.replace(b'width="16"',f'width="{16+index}"'.encode())
                store.finish(job_id,ticket["token"],publish=lambda:files.put_result(job_id,value))
                reply=await request(app,"GET",f"/jobs/{job_id}/result")
                self.assertEqual(reply[1],value)
            self.assertEqual((await request(app,"GET",f"/jobs/{ids[0]}/result",authenticated=False))[0],401)
            self.assertFalse((settings.root.parent/"untrusted.png").exists())


class SDKAndLinuxGates(unittest.TestCase):
    def test_cloud_entrypoint_is_disabled_without_authorization(self):
        from deploy.render_workflow import configured_workflow
        with patch.dict(__import__("os").environ,{"CHROMAPATH_PRIVATE_PILOT_AUTHORIZED":""}):
            with self.assertRaisesRegex(RuntimeError,"explicit authorization"):
                configured_workflow()

    def test_adapter_idempotency_key_and_status_normalization(self):
        start=Mock(return_value=SimpleNamespace(id="trn-offline"))
        get=Mock(return_value=SimpleNamespace(status=SimpleNamespace(value="completed")))
        client=SimpleNamespace(workflows=SimpleNamespace(start_task=start,get_task_run=get))
        executor=RenderExecutor(client,"workflow/vectorize_private")
        ticket=dict(id="id",token="fence",status="processing")
        self.assertEqual(executor.submit(ticket),executor.submit(ticket))
        self.assertEqual([x.kwargs["idempotency_key"] for x in start.call_args_list],
                         ["chromapath:id:fence"]*2)
        self.assertEqual(executor.status("trn-offline"),"completed")

    @unittest.skipIf(__import__("sys").platform=="linux","This gate tests a non-Linux host refusal")
    def test_windows_report_cannot_be_called_linux_validation(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(validate(Path(root)),2)
            report=json.loads((Path(root)/"linux-result.json").read_text())
            self.assertFalse(report["linux_executed"])
            self.assertFalse(report["oracle_approved"])
