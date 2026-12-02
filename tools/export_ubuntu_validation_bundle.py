"""Export an allowlisted current snapshot; no Git mutation or gate recalculation."""
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "outputs/backend-investigation"
OUT = BASE / "ubuntu-vm"
REFS = BASE / "linux-pilot-preflight/references"


def collect():
    files = {}
    def add(path, name=None):
        name = name or path.relative_to(ROOT).as_posix()
        if name in files:
            raise ValueError(f"Duplicate exported path: {name}")
        files[name] = path.read_bytes()
    def tree(relative):
        for path in sorted((ROOT / relative).rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                add(path)
    for relative in ("src", "api", "tools/ubuntu_vm", "tools/fit_terms_probe/src"):
        tree(relative)
    for name in ("tools/fit_terms_probe/Cargo.toml", "tools/fit_terms_probe/Cargo.lock",
                 "tools/async_job_audit.py", "tools/linux_pilot_preflight.py",
                 "tools/pilot_serial_dispatch.py", "deploy/__init__.py",
                 "deploy/render_workflow.py", "deploy/requirements-linux.lock",
                 "deploy/ubuntu-vm-setup.sh", "docs/ubuntu-vm-validation.md",
                 "tests/test_async_jobs.py", "tests/test_linux_pilot.py",
                 "tests/test_preprocess.py", "tests/test_svg_analysis.py",
                 "tests/test_svg_postprocess.py", "requirements.txt", "README.md"):
        add(ROOT / name)
    add(ROOT / "tests/test_ubuntu_vm.py")
    for relative in ("outputs/backend-investigation/circular-splice-source-verified/visioncortex-0.8.10",
                     "outputs/backend-investigation/junction-representation-source-final/visioncortex-0.8.10",
                     "outputs/backend-investigation/cargo-home/registry/src/index.crates.io-1949cf8c6b5b557f/flo_curves-0.3.1"):
        for path in sorted((ROOT / relative).rglob("*")):
            if path.is_file() and not {"target", ".git", "__pycache__"}.intersection(path.parts):
                add(path)
    for name in ("backend.wasm", "package.json", "package-lock.json",
                 "LICENSE-VTRACER", "LICENSE-VISIONCORTEX-MIT"):
        add(ROOT / "runtime/frozen-oracle" / name, "validation-assets/" + name)
    for path in sorted(REFS.iterdir()):
        if path.is_file():
            add(path, "validation-references/" + path.name)
    # Attach the exact speckle value used by historical core references, not a new setting.
    from tools.oracle_integration_audit import cases
    rows = dict(((family, row["id"]), row) for family, row in cases())
    manifest = json.loads(files["validation-references/manifest.json"])
    selection = {"frozen-simple": ("gate", "thin-neck-192-phase0.5"),
                 "frozen-medium": ("development", "openmoji-parrot"),
                 "frozen-heavy": ("gate", "Cubo mágico")}
    for entry in manifest["cases"]:
        if entry["id"] in selection:
            entry["filter_speckle"] = rows[selection[entry["id"]]]["preprocessing"]["filter_speckle"]
    files["validation-references/manifest.json"] = json.dumps(manifest, indent=2).encode()
    flow = BASE / "async-jobs/frozen-oracle-complete-flow.json"
    add(flow, "validation-references/frozen-simple-http-windows.json")
    assert json.loads(flow.read_text())["input_sha256"] == next(
        row["input_sha256"] for row in manifest["cases"] if row["id"] == "frozen-simple")
    return files


def export():
    OUT.mkdir(parents=True, exist_ok=True)
    files = collect()
    status = subprocess.check_output(["git", "status", "--short"], cwd=ROOT, text=True)
    manifest = dict(files={name: hashlib.sha256(data).hexdigest() for name, data in files.items()},
                    current_uncommitted_snapshot=True, git_status_at_export=status,
                    linux_executed=False, production_approved=False, no_exe_or_node_modules=True)
    files["ubuntu-bundle-manifest.json"] = json.dumps(manifest, indent=2).encode()
    dest = OUT / "ChromaPath-ubuntu-validation.zip"
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            archive.writestr("ChromaPath-validation/" + name, data)
    report = dict(archive=str(dest), bytes=dest.stat().st_size, files=len(files),
                  sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
                  linux_executed=False, production_approved=False)
    dest.with_suffix(".zip.sha256").write_bytes((report["sha256"] + "  " + dest.name + "\n").encode("ascii"))
    (OUT / "bundle.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)
    return report


if __name__ == "__main__":
    export()
