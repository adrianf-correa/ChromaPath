"""Fail-closed entrypoint. Shared storage factory and explicit authorization required."""
import importlib
import os
from api.render_executor import workflow_app


def configured_workflow():
    if os.environ.get("CHROMAPATH_PRIVATE_PILOT_AUTHORIZED") != "1":
        raise RuntimeError("Private pilot requires explicit authorization; no Render registration started.")
    factory = os.environ.get("CHROMAPATH_PILOT_COMPONENTS_FACTORY", "")
    module, separator, name = factory.partition(":")
    if not separator or not module or not name:
        raise RuntimeError("Configure the validated shared-storage factory before deployment.")
    components = getattr(importlib.import_module(module), name)()
    execute = components["execute_claimed"]
    if not callable(execute):
        raise RuntimeError("Shared-store execution callback is missing.")
    return workflow_app(execute)


if __name__ == "__main__":
    configured_workflow().start()
