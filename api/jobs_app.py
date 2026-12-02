"""Opt-in PRIVATE app. The existing api.app remains unchanged."""
import asyncio
from contextlib import asynccontextmanager
import hmac
import io
import logging
from pathlib import Path
import sqlite3
import uuid
from urllib.parse import quote

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool
from starlette.formparsers import MultiPartException
from starlette.responses import JSONResponse, Response
from PIL import Image, UnidentifiedImageError

from .job_domain import (Settings, SQLiteJobStore, LocalArtifacts, EXTENSIONS,
                         QueueFull, cleanup, cleanup_local_orphans, cleanup_local_work)


log = logging.getLogger(__name__)


class UploadTooLarge(MultiPartException):
    pass


class PrivateBoundary:
    """Authenticate and bound the BODY before multipart parsing, including chunked."""
    def __init__(self, app, token, maximum):
        self.app, self.expected, self.maximum = app, "Bearer "+token, maximum

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = dict(scope["headers"])
        if (scope["method"] == "OPTIONS" and b"origin" in headers
                and b"access-control-request-method" in headers):
            return await self.app(scope, receive, send)
        auth = headers.get(b"authorization", b"")
        if not hmac.compare_digest(auth, self.expected.encode()):
            return await JSONResponse({"detail": "Private experimental API."}, 401)(
                scope, receive, send)
        size, exceeded = 0, False
        async def bounded():
            nonlocal size, exceeded
            message = await receive()
            size += len(message.get("body", b""))
            if size > self.maximum:
                exceeded = True
                # Multipart parser closes any already-open spooled upload files.
                raise UploadTooLarge("Upload too large.")
            return message
        async def bounded_send(message):
            if not exceeded:
                await send(message)
        try:
            await self.app(scope, bounded, bounded_send)
        except UploadTooLarge:
            pass
        if exceeded:
            await JSONResponse({"detail": "Upload too large."}, 413)(scope, receive, send)


def public_job(job):
    status = job["status"]
    return dict(job_id=job["id"], status=status,
                created_at=job["created_at"], started_at=job["started_at"],
                finished_at=job["finished_at"], expires_at=job["expires_at"],
                progress=None,  # no fabricated percentage
                error={"code": job["error"], "message": "O processamento falhou; envie um novo job."}
                if job["error"] else None,
                status_url=f"/jobs/{job['id']}",
                result_url=f"/jobs/{job['id']}/result" if status == "completed" else None)


def validate_upload(data, extension):
    formats = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP"}
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format != formats[extension]:
                raise ValueError("Extension does not match image.")
            if getattr(image, "n_frames", 1) != 1:
                raise ValueError("Animated input is not supported by this experiment.")
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as error:
        raise HTTPException(400, "Imagem inválida ou formato incompatível.") from error


def create_app(settings: Settings, store=None, files=None):
    store = store or SQLiteJobStore(settings)
    files = files or LocalArtifacts(settings.root)

    async def sweep():
        while True:
            try:
                await run_in_threadpool(cleanup, store, files)
                if isinstance(store, SQLiteJobStore) and isinstance(files, LocalArtifacts):
                    await run_in_threadpool(cleanup_local_orphans, store, files)
                    await run_in_threadpool(cleanup_local_work, store)
            except Exception:
                log.exception("Temporary job cleanup failed; will retry.")
            await asyncio.sleep(60)

    @asynccontextmanager
    async def lifespan(app):
        task = asyncio.create_task(sweep())
        try:
            yield
        finally:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    app = FastAPI(title="ChromaPath PRIVATE jobs experiment", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                       allow_methods=["POST", "GET"], allow_headers=["Authorization", "Content-Type"])
    # Preflight must pass without a bearer, but actual requests stay private.
    app.add_middleware(PrivateBoundary, token=settings.token,
                       maximum=settings.upload_bytes+64*1024)

    def load(job_id):
        job = store.get(job_id)
        if job is None:
            raise HTTPException(404, "Job inexistente ou expirado.")
        return job

    @app.post("/jobs", status_code=202)
    async def submit(file: UploadFile = File(...)):
        job_id = uuid.uuid4().hex
        try:
            extension = Path(file.filename or "").suffix.lower()
            if extension not in EXTENSIONS:
                raise HTTPException(400, "Use PNG, JPG, JPEG ou WEBP.")
            data = await file.read(settings.upload_bytes+1)
            if not data:
                raise HTTPException(400, "O arquivo enviado está vazio.")
            if len(data) > settings.upload_bytes:
                raise HTTPException(413, "Upload too large.")
            await run_in_threadpool(validate_upload, data, extension)
            await run_in_threadpool(files.put_input, job_id, extension, io.BytesIO(data))
            # Queue becomes visible only after input is complete. Never convert here.
            filename = Path((file.filename or "image").replace("\\", "/")).stem+".svg"
            try:
                job = await run_in_threadpool(store.create, job_id, filename, extension, settings.profile)
            except (QueueFull, sqlite3.Error) as error:
                await run_in_threadpool(files.remove, job_id)
                raise HTTPException(503, "Fila indisponível ou cheia. Tente novamente.") from error
            return JSONResponse(public_job(job), 202,
                                headers={"Location": f"/jobs/{job_id}", "Retry-After": "2",
                                         "Cache-Control": "no-store"})
        finally:
            await file.close()

    @app.get("/jobs/{job_id}")
    def status(job_id: str):
        return JSONResponse(public_job(load(job_id)),
                            headers={"Cache-Control": "no-store", "Retry-After": "2"})

    @app.get("/jobs/{job_id}/result")
    def result(job_id: str):
        job = load(job_id)
        if job["status"] != "completed":
            raise HTTPException(409, {"status": job["status"], "error": job["error"]})
        try:
            data = files.result(job_id)
        except FileNotFoundError as error:
            raise HTTPException(410, "Resultado indisponível; envie um novo job.") from error
        return Response(data, media_type="image/svg+xml",
                        headers={"Content-Disposition": "attachment; filename*=UTF-8''"+quote(job["filename"], safe=""),
                                 "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})

    app.state.job_store, app.state.artifact_store = store, files
    return app


def configured_app():
    return create_app(Settings.environment())
