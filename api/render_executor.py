"""Optional provider boundary. No SDK import, credentials, or deployment at import."""


class RenderExecutor:
    """Submit only tickets reserved by a SERIAL dispatcher backed by a shared store.

    This adapter does not claim that provider compute limits enforce concurrency=1.
    Remote worker must fence the ticket token and publish through ArtifactStore.
    Never pass raster/SVG bytes, credentials, local paths, or public download URLs.
    """
    def __init__(self, client, task_slug):
        self.client, self.task_slug = client, task_slug

    def submit(self, ticket):
        if ticket["status"] != "processing" or not ticket["token"]:
            raise ValueError("Render requires an exclusively claimed ticket.")
        run = self.client.workflows.start_task(
            self.task_slug, {"job_id": ticket["id"], "attempt_token": ticket["token"]},
            idempotency_key=f"chromapath:{ticket['id']}:{ticket['token']}")
        return run.id

    def status(self, run_id):
        status = self.client.workflows.get_task_run(run_id).status
        return str(getattr(status, "value", status))


def workflow_app(execute_claimed, workflows_class=None, retry_class=None):
    """SDK task definition; execute_claimed is injected infrastructure, not the SDK domain.

    Remote execution requires shared JobStore/ArtifactStore implementations and
    confirmed runtime equivalence. The SQLite/local directory pair is NOT remote.
    """
    if workflows_class is None or retry_class is None:
        from render import Workflows, Retry
        workflows_class, retry_class = Workflows, Retry
    app = workflows_class()

    @app.task(name="vectorize_private", plan="flex", timeout_seconds=600,
              retry=retry_class(max_retries=0, wait_duration_ms=1000))
    def vectorize_private(ctx, job_id, attempt_token):
        # Return metadata only; SVG stays in the temporary artifact store.
        execute_claimed(job_id, attempt_token)
        return {"job_id": job_id}

    return app
