"""Run the existing HTTP audit with only the VM worker launcher substituted."""
import argparse
import json
from unittest.mock import patch
from tools import async_job_audit
from .runtime import ROOT, platform_context, sha, verify_snapshot


def worker_command(command):
    command = list(command)
    if "api.job_worker" in command:
        command[command.index("api.job_worker")] = "tools.ubuntu_vm.worker"
    return command


def run(profile):
    verify_snapshot()
    case = "frozen-simple" if profile == "frozen-oracle" else "legacy-simple"
    refs = ROOT / "validation-references"
    manifest = json.loads((refs / "manifest.json").read_text())
    entry = next(row for row in manifest["cases"] if row["id"] == case)
    original = async_job_audit.subprocess.Popen
    def launch(command, *args, **kwargs):
        return original(worker_command(command), *args, **kwargs)
    if profile == "frozen-oracle":
        runtime_check = json.loads((ROOT / "validation-results/runtime-check.json").read_text())
        if not runtime_check["renderer_exact"]:
            raise RuntimeError("Frozen renderer differs: report before continuing.")
        with platform_context(), patch.object(async_job_audit.subprocess, "Popen", launch):
            async_job_audit.audit(refs / entry["input"], profile)
        expected = json.loads((refs / "frozen-simple-http-windows.json").read_text())
        reference_sha = expected["result_sha256"]
    else:
        with patch.object(async_job_audit.subprocess, "Popen", launch):
            async_job_audit.audit(refs / entry["input"], profile)
        reference_sha = entry["svg_sha256"]
    report = json.loads((async_job_audit.OUT / f"{profile}-complete-flow.json").read_text())
    report.update(linux_executed=True, windows_svg_byte_exact=report["result_sha256"] == reference_sha,
                  production_approved=False)
    out = ROOT / "validation-results"
    out.mkdir(exist_ok=True)
    (out / f"{profile}-http.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)
    return 0 if report["windows_svg_byte_exact"] else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", choices=["legacy", "frozen-oracle"])
    raise SystemExit(run(parser.parse_args().profile))
