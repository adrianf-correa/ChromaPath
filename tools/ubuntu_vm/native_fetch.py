"""Offline replacement for recipe curl. Only hash-locked, locally cached URLs."""
import json
import os
from pathlib import Path
import shutil
import sys

from native_prepare import digest


def main():
    kit = Path(__file__).resolve().parent
    output_to_file = len(sys.argv) == 3 and sys.argv[1] == "-O"
    if not output_to_file and len(sys.argv) != 2:
        raise RuntimeError("Unsupported upstream fetch arguments")
    url = sys.argv[-1]
    lock = json.loads((kit / "native-sources.lock.json").read_text())
    row = next((item for item in lock["sources"] if item["url"] == url), None)
    if row is None:
        raise RuntimeError("Unfrozen URL refused; no network fallback")
    source = kit / "sources" / row["file"]
    if digest(source) != row["sha256"]:
        raise RuntimeError("Cached source changed")
    if output_to_file:
        if url.rsplit("/", 1)[1] != "THIRD-PARTY-NOTICES.md":
            raise RuntimeError("Unexpected file-mode download")
        work = Path(os.environ["CHROMAPATH_BUILD_ROOT"]).resolve(strict=True)
        if Path.cwd().resolve() != work / "target":
            raise RuntimeError("Not inside private target")
        with source.open("rb") as stream, Path("THIRD-PARTY-NOTICES.md").open("xb") as out:
            shutil.copyfileobj(stream, out)
    else:
        with source.open("rb") as stream:
            shutil.copyfileobj(stream, sys.stdout.buffer)


if __name__ == "__main__":
    main()
