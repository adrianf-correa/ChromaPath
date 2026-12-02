"""Check a feature-pruned Cargo graph has no newly resolved dependency version."""
from pathlib import Path
import json
import os
import sys

from native_prepare import check_graph, digest

kit = Path(__file__).resolve().parent
work = Path(os.environ["CHROMAPATH_BUILD_ROOT"])
candidate = Path(sys.argv[1])
if digest(candidate) != digest(work / "packaging/Cargo.lock.aligned"):
    raise RuntimeError("Effective lock differs from manually reviewed preparation")
print(json.dumps(check_graph(kit / "Cargo.lock.original", candidate)))
