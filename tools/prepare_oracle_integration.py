"""One-time, auditable extraction/deployment of the approved frozen implementation.

Historical probes and frozen manifests remain untouched. Copies of their exact
function bodies become the shared production/ongoing-instrumentation core.
"""
import ast
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/backend-investigation/oracle-production-integration"
FROZEN = ROOT / "outputs/backend-investigation/development-out-of-sample-scope-v2-evaluation/candidate-frozen.json"
FUNCTIONS = {
    "tools/splice_resampling_audit.py": ("length_data", "turn_at"),
    "tools/splice_canonical_sampling_audit.py": ("geometric_vertices",),
    "tools/splice_event_budget_audit.py": ("distance_to_other_contours", "describe_events"),
    "tools/splice_composite_context_audit.py": ("trace_groups", "svg_parts", "values", "backend_retract", "replace_command"),
    "tools/splice_tangent_oracle_audit.py": ("tangent_choice",),
    "tools/splice_pre_gap_fit_audit.py": ("observe",),
    "tools/splice_raster_sampling_audit.py": ("sampling_svg", "integrate_cells", "distribution", "comparisons"),
    "tools/splice_raster_stability_audit.py": ("mse", "rankings"),
    "tools/gate_strip_infrastructure.py": ("integrate_bands",),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    frozen = json.loads(FROZEN.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    snapshot = OUT / "before.json"
    if not snapshot.exists():
        for name, digest in frozen["critical_implementation_sha256"].items():
            assert sha(ROOT / name) == digest, name
        from tools.development_oos_audit import protected_digest
        from tools.splice_pair_algebra_audit import baseline_hashes
        data = dict(candidate_sha256=sha(FROZEN), protected=protected_digest(),
                    production36=baseline_hashes(ROOT / "outputs/backend-investigation"),
                    authorization="User accepted all five product trade-offs as A and authorized controlled integration; no commit/push.",
                    original_src={str(p.relative_to(ROOT)): sha(p) for p in (ROOT / "src").glob("*.py")})
        snapshot.write_text(json.dumps(data, indent=2), encoding="utf-8")
    header = '''"""Shared frozen oracle primitives. Extracted unchanged; see provenance.json.

Numerical/contact constants below belong to the approved implementation, not
new integration heuristics. Historical probes remain read-only evidence.
"""
import json
import math
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
import numpy as np

ORDER = ("normal", "start", "end", "both")
SCALES = (2, 4, 8)
PHASES = ((0.,0.),(.5,0.),(0.,.5),(.5,.5),(.25,.25),(.75,.75),(.25,.75),(.75,.25))
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)

'''
    text = header
    provenance = {}
    for file, names in FUNCTIONS.items():
        source = (ROOT / file).read_text(encoding="utf-8")
        nodes = {n.name: n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)}
        for name in names:
            body = ast.get_source_segment(source, nodes[name])
            text += body + "\n\n\n"
            provenance[name] = dict(source=file, ast_sha256=hashlib.sha256(ast.dump(nodes[name], include_attributes=False).encode()).hexdigest())
    core = ROOT / "src/oracle/core.py"
    if core.exists():
        assert core.read_text(encoding="utf-8") == text, "Do not overwrite an existing integration"
    else:
        patch = "*** Begin Patch\n*** Add File: " + str(core) + "\n" + "\n".join("+" + line for line in text.splitlines()) + "\n*** End Patch"
        subprocess.run([shutil.which("codex"), "--codex-run-as-apply-patch", patch], check=True, cwd=ROOT)
    # Deployment assets are copied unchanged, never recompiled or tuned.
    runtime = ROOT / "runtime/frozen-oracle"
    runtime.mkdir(parents=True, exist_ok=True)
    artifacts = {
        "backend.wasm": ROOT / "outputs/backend-investigation/target-junction-representation-final/wasm32-wasip1/release/chromapath-backend-probe.wasm",
        "fitter.exe": ROOT / "outputs/backend-investigation/target-fit-terms/debug/chromapath-fit-terms-probe.exe",
    }
    expected = {"backend.wasm": frozen["backend_wasm_sha256"], "fitter.exe": frozen["fitter_observer_sha256"]}
    for name, source in artifacts.items():
        assert sha(source) == expected[name]
        dest = runtime / name
        if not dest.exists():
            shutil.copyfile(source, dest)
        assert sha(dest) == expected[name]
    for name in ("package.json", "package-lock.json"):
        dest = runtime / name
        if not dest.exists():
            shutil.copyfile(ROOT / "tools" / name, dest)
        assert sha(dest) == sha(ROOT / "tools" / name)
    if not (runtime / "node_modules").exists():
        shutil.copytree(ROOT / "tools/node_modules", runtime / "node_modules")
    for name in ("LICENSE-VTRACER", "LICENSE-VISIONCORTEX-MIT"):
        shutil.copyfile(ROOT / "tools/backend_probe" / name, runtime / name)
    manifest = dict(candidate_sha256=sha(FROZEN), artifacts=expected,
                    node_sha256=frozen["node_executable_sha256"], renderer_versions=frozen["renderer_versions"],
                    protocol=frozen["protocol"], functions=provenance,
                    runtime_note="Exact local frozen x64 Windows fitter; this is server/development tooling, not a user-facing .exe.")
    dest = ROOT / "src/oracle/provenance.json"
    content = json.dumps(manifest, indent=2) + "\n"
    if not dest.exists():
        patch = "*** Begin Patch\n*** Add File: " + str(dest) + "\n" + "\n".join("+" + line for line in content.splitlines()) + "\n*** End Patch"
        subprocess.run([shutil.which("codex"), "--codex-run-as-apply-patch", patch], check=True, cwd=ROOT)
    else:
        assert dest.read_text() == content
    print("Snapshot, shared frozen core and exact runtime prepared", flush=True)


if __name__ == "__main__":
    main()
