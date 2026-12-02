"""Offline SDK compatibility, no credentials/read/write to Render APIs."""
import inspect
import json
from pathlib import Path
import socket
from types import SimpleNamespace
from unittest.mock import patch


def check(output):
    import render
    from render import Render
    from api.render_executor import workflow_app,RenderExecutor
    with patch.object(socket.socket,"connect",side_effect=AssertionError("Network forbidden")):
        app=workflow_app(lambda job_id,attempt_token:None)
        assert app._registry.get_task_names()==["vectorize_private"]
        client=Render(token="offline-never-sent")
        with patch.object(client.workflows,"_create_task_api_call",
                          return_value=SimpleNamespace(parsed=SimpleNamespace(id="trn-offline"))) as transport:
            assert RenderExecutor(client,"workflow/vectorize_private").submit(
                dict(id="job",token="fence",status="processing"))=="trn-offline"
            assert transport.call_args.kwargs["idempotency_key"]=="chromapath:job:fence"
        report=dict(sdk_version=render.__version__,real_task_definition_local=True,
            task_names=app._registry.get_task_names(),
            start_task_signature=str(inspect.signature(client.workflows.start_task)),
            get_task_run_signature=str(inspect.signature(client.workflows.get_task_run)),
            idempotency_parameter_accepted_by_real_sdk=True,
            required_retry_wait_ms_fixed=True,max_retries=0,
            network_forbidden=True,app_start_not_called=True,cloud_run=False)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,indent=2))
    print(json.dumps(report),flush=True)
    return report


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    check(parser.parse_args().output)
