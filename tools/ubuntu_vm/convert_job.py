"""Disposable Linux conversion shim. Same HTTP, queue, conversion and quality."""
from pathlib import Path
import sys
from api.job_convert import convert
from .runtime import platform_context

if __name__ == "__main__":
    print("READY", flush=True)
    if sys.stdin.readline().strip() != "go":
        raise SystemExit(1)
    profile = sys.argv[3]
    if profile == "legacy":
        convert(Path(sys.argv[1]), Path(sys.argv[2]), profile)
    else:
        with platform_context():
            convert(Path(sys.argv[1]), Path(sys.argv[2]), profile)
