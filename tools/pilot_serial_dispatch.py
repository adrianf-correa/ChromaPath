"""Experimental coordination model, NOT connected to a Render account.

Persist the remote reference before releasing capacity. Unknown dispatch or
unknown provider state remains reserved. No automatic retry of a heavy fit.
Production shared storage/confirmed container termination are separate gates.
"""
import sqlite3
from contextlib import contextmanager


class SQLiteExecutionLedger:
    def __init__(self,path):
        self.path=path
        with self.connection() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS pilot_executions(
                job_id TEXT PRIMARY KEY, token TEXT NOT NULL, run_id TEXT,
                phase TEXT NOT NULL)""")

    @contextmanager
    def connection(self):
        db=sqlite3.connect(self.path,timeout=10,isolation_level=None)
        db.row_factory=sqlite3.Row
        try:yield db
        finally:db.close()

    def reserve(self,ticket):
        with self.connection() as db:
            db.execute("INSERT INTO pilot_executions VALUES(?,?,NULL,'dispatching')",
                       (ticket["id"],ticket["token"]))

    def set(self,job_id,phase,run_id=None):
        with self.connection() as db:
            db.execute("UPDATE pilot_executions SET phase=?,run_id=COALESCE(?,run_id) WHERE job_id=?",
                       (phase,run_id,job_id))

    def active(self):
        with self.connection() as db:
            return [dict(r) for r in db.execute("SELECT * FROM pilot_executions WHERE phase!='terminal'")]


class SerialDispatcher:
    def __init__(self,store,ledger,executor):
        self.store,self.ledger,self.executor=store,ledger,executor

    def tick(self):
        active=self.ledger.active()
        if active:
            item=active[0]
            if item["run_id"] is None:
                return "dispatch_unknown"  # could have started before acknowledgment/crash
            try:
                state=self.executor.status(item["run_id"])
            except Exception:
                return "status_unknown"
            if state not in {"completed","failed","canceled"}:
                return "active"  # pending/running/paused/unknown: never assume termination
            # A logically expired job may be invisible to HTTP but retain its slot.
            # finish is token-fenced and cannot overwrite a completed/other attempt.
            self.store.finish(item["job_id"],item["token"],"conversion_failed")
            if self.store.has_processing():
                return "domain_reconciliation_required"
            self.ledger.set(item["job_id"],"terminal")
            return "terminal"  # next job only on a subsequent tick
        if self.store.has_processing():
            return "untracked_attempt"  # crash between domain claim and ledger reserve
        ticket=self.store.claim()
        if ticket is None:return "idle"
        self.ledger.reserve(ticket)
        try:
            run_id=self.executor.submit(ticket)
        except Exception:
            self.ledger.set(ticket["id"],"unknown")
            return "dispatch_unknown"
        if not run_id:
            self.ledger.set(ticket["id"],"unknown")
            return "dispatch_unknown"
        self.ledger.set(ticket["id"],"active",run_id)
        return "dispatched"
