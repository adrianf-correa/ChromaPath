"""Verify the transferred snapshot without importing optional Linux dependencies."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def verify(root=ROOT):
    manifest = json.loads((root / "ubuntu-bundle-manifest.json").read_text())
    for name, expected in manifest["files"].items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
            raise RuntimeError(f"Transferred snapshot changed: {name}")
    print(f"Snapshot verified: {len(manifest['files'])} files; not Linux approval.", flush=True)
    return manifest


if __name__ == "__main__":
    verify()
