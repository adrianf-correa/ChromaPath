"""Fail-closed Linux validation. Never substitutes a Windows hash or renderer."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def validate(output,reference=None):
    output.mkdir(parents=True, exist_ok=True)
    report = dict(platform=platform.platform(),linux_executed=sys.platform=="linux",
                  oracle_approved=False,paid_deploy=False,gate="legacy infrastructure only")
    if sys.platform != "linux":
        report["status"] = "blocked_no_linux_execution"
        (output/"linux-result.json").write_text(json.dumps(report,indent=2))
        return 2
    report["packages"] = {name:importlib.metadata.version(name) for name in
        ("Pillow","numpy","opencv-python-headless","vtracer","fastapi","python-multipart","uvicorn")}
    report["uid"] = os.getuid()
    report["non_root"] = os.getuid()!=0
    with tempfile.TemporaryDirectory(prefix="linux-jobs-") as directory:
        scratch=Path(directory)
        (scratch/"probe").write_bytes(b"temporary permission check")
        report["temporary_write"] = (scratch/"probe").read_bytes()==b"temporary permission check"
        result=subprocess.run([sys.executable,"-B","-m","unittest","discover","-s","tests"],
                              cwd=ROOT,capture_output=True,text=True)
        (output/"private-jobs-tests.log").write_text(result.stdout+"\n"+result.stderr)
        report["private_jobs_exit_code"]=result.returncode
        from PIL import Image
        from tools.async_job_audit import audit
        if reference is None:
            image=scratch/"simple.png"
            Image.new("RGB",(64,48),"#32bdca").save(image)
        else:
            manifest=json.loads((reference/"manifest.json").read_text(encoding="utf-8"))
            entry=next(x for x in manifest["cases"] if x["id"]=="legacy-simple")
            image=reference/entry["input"]
            assert hashlib.sha256(image.read_bytes()).hexdigest()==entry["input_sha256"]
        if result.returncode==0:
            audit(image,"legacy")
            source=ROOT/"outputs/backend-investigation/async-jobs/legacy-complete-flow.json"
            report["legacy_http"]=json.loads(source.read_text())
            report["cross_platform_legacy_parity"]=(reference is not None
                and report["legacy_http"]["result_sha256"]==entry["svg_sha256"])
    report["temporary_directory_removed"]=not scratch.exists()
    # This image deliberately does not import Windows binaries or bless new hashes.
    report["oracle_status"]="blocked_requires_linux_runtime_and_cross_platform_parity"
    passed=(report["private_jobs_exit_code"]==0 and report["non_root"]
            and report["temporary_write"] and report["temporary_directory_removed"]
            and report.get("cross_platform_legacy_parity",False))
    report["status"]="legacy_pass_oracle_blocked" if passed else "legacy_failed"
    (output/"linux-result.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report),flush=True)
    return 2  # partial legacy validation must NEVER be reported as oracle-ready


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--reference",type=Path)
    args=parser.parse_args()
    raise SystemExit(validate(args.output.resolve(),args.reference))
