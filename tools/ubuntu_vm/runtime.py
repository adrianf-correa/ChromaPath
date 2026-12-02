"""Experimental platform adapter, fenced by the exported snapshot and build hashes.

This is not an approved Linux provenance update. Production remains unchanged.
The renderer version gate in src/oracle/transport.py is deliberately untouched.
"""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch

from src.oracle.pipeline import Runtime

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "ubuntu-bundle-manifest.json"
RUNTIME = ROOT / "runtime/linux-validation"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_snapshot(root=ROOT):
    manifest = json.loads((root / MANIFEST.name).read_text(encoding="utf-8"))
    for name, expected in manifest["files"].items():
        if sha(root / name) != expected:
            raise RuntimeError(f"Snapshot differs: {name}")
    return manifest


class ValidationRuntime(Runtime):
    def verify(self):
        if sys.platform != "linux":
            raise RuntimeError("Ubuntu experimental runtime requires real Linux.")
        verify_snapshot()
        frozen = json.loads((ROOT / "src/oracle/provenance.json").read_text())
        built = json.loads((self.directory / "linux-build.json").read_text())
        if built["approved_for_production"] or built["candidate_sha256"] != frozen["candidate_sha256"]:
            raise RuntimeError("Unexpected Linux validation manifest.")
        for name in ("backend.wasm", "fitter.exe"):
            if sha(self.directory / name) != built["artifacts"][name]:
                raise RuntimeError(f"Linux artifact changed: {name}")
        if built["artifacts"]["backend.wasm"] != frozen["artifacts"]["backend.wasm"]:
            raise RuntimeError("The frozen WASM must not change.")
        if (self.directory / "fitter.exe").read_bytes()[:4] != b"\x7fELF":
            raise RuntimeError("Linux fitter must be native ELF, not Windows PE.")
        if sha(self.node) != built["node_sha256"]:
            raise RuntimeError("Linux Node changed since the recorded build.")
        return frozen


@contextmanager
def platform_context():
    built = json.loads((RUNTIME / "linux-build.json").read_text())
    runtime = ValidationRuntime(RUNTIME, str(ROOT / built["node_relative"]))
    runtime.verify()
    with patch.object(Runtime, "configured", return_value=runtime):
        yield runtime
