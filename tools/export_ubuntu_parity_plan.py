"""New supplemental kit; preserve the original Ubuntu ZIP/snapshot and all gates."""
import hashlib
import json
from pathlib import Path
import zipfile

import numpy as np
from PIL import Image
from src.oracle import core, pipeline
from tools.oracle_integration_audit import cases
from tools.ubuntu_vm.parity_compare import condition_key


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "outputs/backend-investigation"
OUT = BASE / "ubuntu-vm/parity-plan-20261014-final"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def observations():
    rows = {(family, row["id"]): row for family, row in cases()}
    with zipfile.ZipFile(BASE / "ubuntu-vm/ChromaPath-ubuntu-validation.zip") as original:
        manifest = json.loads(original.read("ChromaPath-validation/validation-references/manifest.json"))
    entries = {entry["id"]: entry for entry in manifest["cases"]}
    selection = {"frozen-simple": ("gate", "thin-neck-192-phase0.5"),
                 "frozen-medium": ("development", "openmoji-parrot"),
                 "frozen-heavy": ("gate", "Cubo mágico")}
    result = {"candidate_sha256": json.loads((ROOT / "src/oracle/provenance.json").read_text())["candidate_sha256"],
              "fresh_windows_renders_or_fits": 0, "cases": {}}
    for name, (family, case_id) in selection.items():
        entry = entries[name]
        source = Path(rows[family, case_id]["directory"])
        production = BASE / "oracle-production-integration/parity" / family / case_id
        expected = json.loads((BASE / "linux-pilot-preflight/references" / entry["decisions"]).read_text())
        report = json.loads((production / "production-report.json").read_text())
        if any(report[key] != value for key, value in expected.items()):
            raise ValueError("Existing Windows decisions changed")
        candidates = {candidate: (production / (candidate + ".svg")).read_text(encoding="utf-8")
                      for candidate in report["fit"]["candidates"]}
        pixels = {}
        for scale, phase, padding in pipeline.conditions():
            for candidate, svg in candidates.items():
                tag = f"{candidate}-grid-{scale}-{phase[0]}-{phase[1]}-{padding}"
                wrapper = (source / (tag + ".svg")).read_text(encoding="utf-8")
                if wrapper != core.sampling_svg(svg, scale, phase, padding):
                    raise ValueError("Historical wrapper differs")
                array = source / (tag + "-native.npy")
                if array.exists():
                    metadata = json.loads((source / (tag + "-render.json")).read_text())
                    if sha(array.read_bytes()) != metadata["native_sha256"]:
                        raise ValueError("Saved native array changed")
                    native = np.load(array, allow_pickle=False)
                    raw_sha = metadata["raw_rgb_sha256"]
                    raw_bytes = metadata["raw_bytes"]
                else:
                    # Read an existing lossless render, never rasterize again.
                    with Image.open(source / (tag + ".png")) as image:
                        raw = np.asarray(image.convert("RGB"))
                    raw_sha, raw_bytes = sha(raw.tobytes()), raw.nbytes
                    size = tuple(rows[family, case_id].get("size", ()))
                    if not size:
                        with Image.open(BASE / "linux-pilot-preflight/references" / entry["input"]) as image:
                            size = image.size
                    native = core.integrate_cells(raw, scale, *size, phase, padding)
                key = condition_key(candidate, scale, phase, padding)
                pixels[key] = {"wrapper_text_sha256": sha(wrapper.encode()),
                    "raw_rgb_sha256": raw_sha, "raw_bytes": int(raw_bytes),
                    "native_rgb_float64le_sha256": sha(np.ascontiguousarray(native, dtype="<f8").tobytes())}
        svg_bytes = (BASE / "linux-pilot-preflight/references" / entry["svg"]).read_bytes()
        if sha(svg_bytes) != entry["svg_sha256"]:
            raise ValueError("Historical selected SVG changed")
        result["cases"][name] = {"input": entry["input"], "input_sha256": entry["input_sha256"],
            "filter_speckle": entry["filter_speckle"], "decisions": expected,
            "candidate_text_sha256": {key: sha(value.encode()) for key, value in candidates.items()},
            "pixels": pixels, "selected_lf_sha256": sha(svg_bytes.replace(b"\r\n", b"\n"))}
    return result


def export():
    OUT.mkdir(parents=True, exist_ok=True)
    previous = BASE / "ubuntu-vm/parity-plan-20261014/ChromaPath-ubuntu-parity-plan.zip"
    if previous.exists():
        # Reuse the valid hash export from this round; no repeated array pass.
        with zipfile.ZipFile(previous) as archive:
            data = archive.read("parity-observations.json")
            manifest = json.loads(archive.read("kit-manifest.json"))
        if sha(data) != manifest["files"]["parity-observations.json"]:
            raise ValueError("Previous observation export changed")
        payload = json.loads(data)
        frozen = json.loads((ROOT / "src/oracle/provenance.json").read_text())
        if payload["candidate_sha256"] != frozen["candidate_sha256"]:
            raise ValueError("Previous observation export belongs to another candidate")
        for name, entry in payload["cases"].items():
            reference = BASE / "linux-pilot-preflight/references"
            if sha((reference / entry["input"]).read_bytes()) != entry["input_sha256"]:
                raise ValueError("Prepared reference input changed")
            if json.loads((reference / (name + "-decisions.json")).read_text()) != entry["decisions"]:
                raise ValueError("Reference decisions changed")
            if sha((reference / (name + ".svg")).read_bytes().replace(b"\r\n", b"\n")) != entry["selected_lf_sha256"]:
                raise ValueError("Reference selected SVG changed")
    else:
        payload = observations()
    files = {name: (ROOT / name).read_bytes() for name in (
        "tools/ubuntu_vm/parity_plan.py", "tools/ubuntu_vm/parity_compare.py",
        "deploy/ubuntu-parity-sources.lock.json", "docs/ubuntu-parity-blockers.md")}
    files["parity-observations.json"] = (json.dumps(payload, indent=2) + "\n").encode()
    files["run-preflight.sh"] = (ROOT / "deploy/ubuntu-parity-preflight.sh").read_bytes().replace(b"\r\n", b"\n")
    files["kit-manifest.json"] = (json.dumps({"files": {name: sha(data) for name, data in files.items()},
        "not_a_renderer_build": True, "oracle_linux_executed": False,
        "production_approved": False}, indent=2) + "\n").encode()
    destination = OUT / "ChromaPath-ubuntu-parity-plan.zip"
    with zipfile.ZipFile(destination, "x", zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            archive.writestr(name, data)
    checksum = sha(destination.read_bytes())
    destination.with_suffix(".zip.sha256").write_bytes((checksum + "  " + destination.name + "\n").encode())
    print(json.dumps({"archive": str(destination), "bytes": destination.stat().st_size,
        "sha256": checksum, "files": len(files), "fresh_windows_renders_or_fits": 0,
        "render_observations": {name: len(row["pixels"]) for name, row in payload["cases"].items()}}, indent=2))


if __name__ == "__main__":
    export()
