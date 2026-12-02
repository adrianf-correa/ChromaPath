import hashlib
import tempfile
import unittest
from pathlib import Path
import numpy as np
from unittest.mock import patch
from src.oracle import pipeline, transport
from tools.oracle_web_budget.resources import simulated_budget,Job,affinity_bits
from tools.oracle_web_budget.audit import session_class


class ResourceMeasurementTests(unittest.TestCase):
    def test_trace_budget_is_explicit_simulation(self):
        rows=[dict(seconds=0,rss=400*1024**2),dict(seconds=1,rss=600*1024**2)]
        r=simulated_budget(rows,512)
        self.assertTrue(r["exceeds_observed_rss"])
        self.assertEqual(r["first_excess_seconds"],1)
        self.assertEqual(r["headroom_bytes"],-88*1024**2)
        self.assertIn("not an actual OOM",r["kind"])

    def test_trace_with_headroom_is_not_cloud_approval(self):
        r=simulated_budget([dict(seconds=0,rss=10)],1024)
        self.assertFalse(r["exceeds_observed_rss"])
        self.assertIsNone(r["first_excess_seconds"])
        self.assertIn("Excludes web/OS overhead",r["kind"])

    def test_owned_job_accounting_without_process_assignment(self):
        job=Job(512,1)
        try:
            r=job.report()
            self.assertEqual(r["memory_limit_mib"],512)
            self.assertEqual(r["queried_job_memory_limit_bytes"],512*1024**2)
            self.assertEqual(r["queried_job_affinity_mask"],affinity_bits()[0])
            self.assertEqual(r["total_processes"],0)
            self.assertEqual(r["cpu_total_seconds"],0)
        finally:job.close()
        self.assertIsNone(job.handle)

    def test_affinity_only_uses_available_processors(self):
        bits=affinity_bits()
        self.assertTrue(bits)
        self.assertTrue(all(n&(n-1)==0 for n in bits))
        self.assertEqual(len(bits),len(set(bits)))


class StripeTransportTests(unittest.TestCase):
    def test_error_after_frame_header_closes_stream_without_deadlock(self):
        from tools.oracle_web_budget import audit
        with tempfile.TemporaryDirectory() as temporary,patch.object(audit,"OUT",Path(temporary)):
            audit.failure_probe("unit")
            result=audit.read(Path(temporary)/"failure-protocol/unit/probe.json")
            self.assertFalse(result["watchdog_fired"])
            self.assertEqual(result["exit_code"],0)
            self.assertTrue(result["explicit_failure"]["explicit_failure"])
            self.assertEqual(result["explicit_failure"]["kind"],"EOFError")
            self.assertEqual(result["job"]["total_processes"],2)
            self.assertEqual(result["job"]["active_processes"],0)

    def test_invalid_stripe_height_rejected_before_child_start(self):
        with self.assertRaisesRegex(ValueError,"stripe"):
            transport.Session(None,"not-used",strip_native_rows=0)

    def test_real_stripes_match_full_raw_and_native_bits(self):
        runtime=pipeline.Runtime.configured()
        svg='<svg xmlns="http://www.w3.org/2000/svg" width="17" height="13"><path fill="#f35eab" d="M1,1 C16,0 3,12 16,12 L1,12Z"/></svg>'
        jobs=[dict(id=i,name="normal",source=svg,size=(17,13),scale=s,phase=p,padding=pad)
              for i,(s,p,pad) in enumerate(((2,(0,0),1),(4,(.25,.75),1),(8,(.5,.5),3)))]
        with tempfile.TemporaryDirectory() as temporary:
            with transport.Session(runtime,Path(temporary)/"full",mode="full-pipe",fast=True,hash_pixels=True) as session:
                session.submit(jobs);baseline=[session.next()[0] for _ in jobs]
                hashes=[r["raw_sha256"] for r in session.records]
            for stripe in (1,2,64):
                with session_class("stripe",stripe)(runtime,Path(temporary)/f"stripe-{stripe}",
                                   mode="full-pipe",fast=True,hash_pixels=True) as session:
                    session.submit(jobs)
                    for i in range(len(jobs)):
                        actual=session.next()[0]
                        np.testing.assert_array_equal(actual,baseline[i])
                        self.assertEqual(hashlib.sha256(memoryview(actual)).digest(),
                                         hashlib.sha256(memoryview(baseline[i])).digest())
                        self.assertEqual(session.records[-1]["raw_sha256"],hashes[i])
                self.assertEqual(list((Path(temporary)/f"stripe-{stripe}").glob("*.rgb")),[])


if __name__=="__main__":unittest.main()
