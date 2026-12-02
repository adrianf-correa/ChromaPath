"""Record Linux/ELF/renderer identity; stop on any frozen-library difference."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

from .runtime import ROOT, RUNTIME, ValidationRuntime, sha, verify_snapshot


def check():
    if sys.platform != "linux" or platform.machine() != "x86_64":
        raise RuntimeError("This validation bundle requires Ubuntu Linux x86_64.")
    if sys.version_info[:2] != (3, 12) or os.getuid() == 0:
        raise RuntimeError("Run with Python 3.12 as a non-root user.")
    verify_snapshot()
    frozen = json.loads((ROOT / "src/oracle/provenance.json").read_text())
    node = ROOT / ".linux-tools/node-v24.14.1-linux-x64/bin/node"
    actual_version = subprocess.check_output([str(node), "--version"], text=True).strip()
    if actual_version != "v24.14.1":
        raise RuntimeError("Unexpected Node version.")
    for path in (node, RUNTIME / "fitter.exe"):
        if path.read_bytes()[:4] != b"\x7fELF" or not os.access(path, os.X_OK):
            raise RuntimeError(f"Native executable/perms invalid: {path.name}")
    env = dict(os.environ, NODE_PATH=str(RUNTIME / "node_modules"))
    versions = json.loads(subprocess.check_output(
        [str(node), "-e", "process.stdout.write(JSON.stringify(require('sharp').versions))"],
        env=env, text=True))
    build = dict(approved_for_production=False, candidate_sha256=frozen["candidate_sha256"],
        artifacts={name: sha(RUNTIME / name) for name in ("backend.wasm", "fitter.exe")},
        node_sha256=sha(node), node_relative=str(node.relative_to(ROOT)),
        node_version=actual_version, renderer_versions=versions,
        platform=platform.platform())
    (RUNTIME / "linux-build.json").write_text(json.dumps(build, indent=2))
    ValidationRuntime(RUNTIME, str(node)).verify()
    expected = frozen["renderer_versions"]
    differences = {key: dict(windows=expected.get(key), linux=versions.get(key))
                   for key in expected.keys() | versions.keys() if expected.get(key) != versions.get(key)}
    report = dict(linux_executed=True, uid=os.getuid(), python=sys.version,
        node_version=actual_version, renderer_differences=differences,
        renderer_exact=not differences, approved_for_production=False,
        oracle_parity_executed=False, source_or_candidate_changed=False)
    out = ROOT / "validation-results"
    out.mkdir(exist_ok=True)
    (out / "runtime-check.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)
    return 2 if differences else 0


if __name__ == "__main__":
    raise SystemExit(check())
