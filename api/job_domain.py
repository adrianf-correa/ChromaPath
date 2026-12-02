"""Private asynchronous experiment. No HTTP or provider SDK in the domain."""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol
import os
import re
import shutil
import sqlite3
import time
import uuid


EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
TERMINAL = {"completed", "failed"}


@dataclass(frozen=True)
class Settings:
    root: Path
    token: str
    profile: str = "legacy"
    upload_bytes: int = 16 * 1024 * 1024
    max_pending: int = 16
    queued_ttl: int = 3600
    result_ttl: int = 3600
    timeout: int = 600

    def __post_init__(self):
        if len(self.token) < 24:
            raise ValueError("Private jobs require a token of at least 24 characters.")
        if self.profile not in {"legacy", "frozen-oracle"}:
            raise ValueError("Unknown worker profile.")
        if min(self.upload_bytes, self.max_pending, self.queued_ttl,
               self.result_ttl, self.timeout) <= 0:
            raise ValueError("Job limits must be positive.")

    @classmethod
    def environment(cls):
        root = os.environ.get("CHROMAPATH_JOBS_ROOT")
        if not root:
            raise ValueError("Set CHROMAPATH_JOBS_ROOT to a dedicated temporary directory.")
        return cls(Path(root), os.environ.get("CHROMAPATH_JOBS_TOKEN", ""),
                   os.environ.get("CHROMAPATH_JOBS_PROFILE", "legacy"))


class QueueFull(Exception):
    pass


class JobStore(Protocol):
    def create(self, job_id: str, filename: str, extension: str, profile: str) -> dict: ...
    def get(self, job_id: str) -> dict | None: ...
    def claim(self, job_id: str | None = None) -> dict | None: ...
    def finish(self, job_id: str, token: str, error: str | None = None,
               publish: Callable[[], None] | None = None) -> bool: ...
    def recover(self) -> list[str]: ...
    def expired(self) -> list[str]: ...
    def delete_expired(self, job_id: str) -> None: ...


class ArtifactStore(Protocol):
    def put_input(self, job_id: str, extension: str, stream) -> None: ...
    def copy_input(self, job: dict, target: Path) -> None: ...
    def put_result(self, job_id: str, data: bytes) -> None: ...
    def result(self, job_id: str) -> bytes: ...
    def drop_input(self, job: dict) -> None: ...
    def remove(self, job_id: str) -> None: ...


class Executor(Protocol):
    # Dispatch a previously CLAIMED ticket, not an image or SVG.
    # A remote implementation returns without waiting for conversion.
    def submit(self, ticket: dict) -> str | None: ...


class SQLiteJobStore:
    """FIFO durable queue, one global processing slot, fenced publication."""
    def __init__(self, settings: Settings, clock=time.time):
        self.settings, self.clock = settings, clock
        settings.root.mkdir(parents=True, exist_ok=True)
        self.path = settings.root / "jobs.sqlite3"
        with self.connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, filename TEXT NOT NULL, extension TEXT NOT NULL,
                profile TEXT NOT NULL, status TEXT NOT NULL, created_at REAL NOT NULL,
                started_at REAL, finished_at REAL, expires_at REAL NOT NULL,
                deadline_at REAL, token TEXT, error TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS jobs_fifo ON jobs(status, created_at)")

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            yield db
        finally:
            db.close()

    def create(self, job_id, filename, extension, profile):
        now = self.clock()
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            count = db.execute(
                "SELECT count(*) FROM jobs WHERE status IN ('queued','processing') AND expires_at>?",
                (now,)).fetchone()[0]
            if count >= self.settings.max_pending:
                raise QueueFull()
            db.execute("INSERT INTO jobs (id,filename,extension,profile,status,created_at,expires_at) "
                       "VALUES (?,?,?,?,'queued',?,?)",
                       (job_id, filename, extension, profile, now, now+self.settings.queued_ttl))
            db.execute("COMMIT")
        return self.get(job_id)

    def get(self, job_id):
        with self.connection() as db:
            row = db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        if row is None:
            return None
        job = dict(row)
        now = self.clock()
        if job["expires_at"] <= now:
            return None
        # Expose a lost worker promptly; do not release its execution slot here.
        # Only a supervised worker can recover it after acquiring its lifetime lock.
        if job["status"] == "processing" and job["deadline_at"] <= now:
            job.update(status="failed", error="timeout", finished_at=job["deadline_at"])
        return job

    def claim(self, job_id=None):
        now = self.clock()
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM jobs WHERE status='processing' LIMIT 1").fetchone():
                return None
            query = "SELECT * FROM jobs WHERE status='queued' AND expires_at>?"
            params = [now]
            if job_id is not None:
                query += " AND id=?"
                params.append(job_id)
            row = db.execute(query+" ORDER BY created_at,rowid LIMIT 1", params).fetchone()
            if row is None:
                return None
            token = uuid.uuid4().hex
            db.execute("UPDATE jobs SET status='processing',started_at=?,deadline_at=?,expires_at=?,token=? WHERE id=?",
                       (now, now+self.settings.timeout,
                        now+max(self.settings.timeout, self.settings.queued_ttl), token, row["id"]))
            db.execute("COMMIT")
        return self.get(row["id"])

    def finish(self, job_id, token, error=None, publish=None):
        now = self.clock()
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM jobs WHERE id=? AND token=? AND status='processing'",
                             (job_id, token)).fetchone()
            if row is None:
                return False
            if now >= row["deadline_at"]:
                error = "timeout"
            if not error and publish is not None:
                # Token/status/deadline checked under the SAME transaction as
                # publication. A stale delivery cannot overwrite a completed SVG.
                publish()
            db.execute("UPDATE jobs SET status=?,finished_at=?,expires_at=?,error=?,token=NULL WHERE id=?",
                       ("failed" if error else "completed", now, now+self.settings.result_ttl,
                        error, job_id))
            db.execute("COMMIT")
        return error is None

    def recover(self):
        """Call only with exclusive worker lock and prior process tree terminated."""
        now = self.clock()
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            ids = [r[0] for r in db.execute("SELECT id FROM jobs WHERE status='processing'")]
            db.execute("UPDATE jobs SET status='failed',error='worker_lost',finished_at=?,"
                       "expires_at=?,token=NULL WHERE status='processing'",
                       (now, now+self.settings.result_ttl))
            db.execute("COMMIT")
        return ids

    def expired(self):
        with self.connection() as db:
            return [r[0] for r in db.execute(
                "SELECT id FROM jobs WHERE expires_at<=?", (self.clock(),))]

    def has_processing(self):
        # Includes expired/invisible attempts: expiration must not release capacity.
        with self.connection() as db:
            return bool(db.execute("SELECT 1 FROM jobs WHERE status='processing' LIMIT 1").fetchone())

    def delete_expired(self, job_id):
        with self.connection() as db:
            db.execute("DELETE FROM jobs WHERE id=? AND expires_at<=? AND status!='processing'",
                       (job_id, self.clock()))

    def known_ids(self):
        with self.connection() as db:
            return {r[0] for r in db.execute("SELECT id FROM jobs")}


class LocalArtifacts:
    def __init__(self, root):
        self.root = (Path(root) / "objects").resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def directory(self, job_id):
        if not re.fullmatch(r"[0-9a-f]{32}", job_id):
            raise ValueError("Invalid artifact ID.")
        target = (self.root / job_id).resolve()
        if target.parent != self.root or target.name != job_id:
            raise ValueError("Artifact outside dedicated root.")
        return target

    def put_input(self, job_id, extension, stream):
        if extension not in EXTENSIONS:
            raise ValueError("Invalid extension.")
        target = self.directory(job_id)
        target.mkdir()
        with (target / "upload.tmp").open("xb") as output:
            shutil.copyfileobj(stream, output)
        (target / "upload.tmp").replace(target / ("input"+extension))

    def copy_input(self, job, target):
        if job["extension"] not in EXTENSIONS:
            raise ValueError("Invalid extension.")
        shutil.copyfile(self.directory(job["id"]) / ("input"+job["extension"]), target)

    def put_result(self, job_id, data):
        target = self.directory(job_id)
        with (target / "result.tmp").open("xb") as output:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        (target / "result.tmp").replace(target / "result.svg")

    def result(self, job_id):
        return (self.directory(job_id) / "result.svg").read_bytes()

    def drop_input(self, job):
        (self.directory(job["id"]) / ("input"+job["extension"])).unlink(missing_ok=True)

    def remove(self, job_id):
        target = self.directory(job_id)
        if target.exists():
            shutil.rmtree(target)


def cleanup(store: JobStore, files: ArtifactStore):
    for job_id in store.expired():
        files.remove(job_id)  # delete metadata only after file deletion succeeds
        store.delete_expired(job_id)


def cleanup_local_orphans(store: SQLiteJobStore, files: LocalArtifacts):
    known = store.known_ids()
    for path in files.root.iterdir():
        if (path.is_dir() and re.fullmatch(r"[0-9a-f]{32}", path.name)
                and path.name not in known
                and path.stat().st_mtime < store.clock()-store.settings.queued_ttl):
            files.remove(path.name)


def cleanup_local_work(store: SQLiteJobStore):
    """Owned scratch only. Never remove the workspace or an active attempt."""
    root = (store.settings.root / "work").resolve()
    if not root.exists():
        return
    for path in root.iterdir():
        match = re.fullmatch(r"([0-9a-f]{32})-([0-9a-f]{32})-[a-zA-Z0-9_]+", path.name)
        if match is None or not path.is_dir():
            continue
        job = store.get(match[1])
        if job is not None and job["token"] is not None:
            continue
        target = path.resolve()
        if target.parent != root or target.name != path.name:
            raise ValueError("Scratch outside dedicated root.")
        shutil.rmtree(target)
