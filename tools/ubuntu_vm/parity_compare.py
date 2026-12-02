"""Supplemental, fail-first parity observer. Never changes the frozen renderer.

Run only AFTER an isolated runtime matches every frozen library version.
Saved Windows arrays/renders are represented by verified hashes, not replayed
into the Linux conversion. All Linux geometry, pixels and scores remain fresh.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch


def sha(data):
    return hashlib.sha256(data).hexdigest()


class PixelTap:
    """Forward the pipe unchanged; hash binary readinto calls, never JSON lines."""
    def __init__(self, stream):
        self.stream = stream
        self.reset()

    def reset(self):
        self.digest = hashlib.sha256()
        self.count = 0

    def readinto(self, view):
        count = self.stream.readinto(view)
        if count:
            self.digest.update(memoryview(view)[:count])
            self.count += count
        return count

    def __getattr__(self, key):
        return getattr(self.stream, key)


def condition_key(name, scale, phase, padding):
    return f"{name}|{scale}|{phase[0]}|{phase[1]}|{padding}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("frozen-simple", "frozen-medium", "frozen-heavy"))
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--runtime", type=Path)
    parser.add_argument("--references", type=Path,
        default=Path(__file__).resolve().parents[2] / "parity-observations.json")
    args = parser.parse_args()
    project = args.project.resolve(strict=True)
    if sys.platform != "linux" or os.getuid() == 0:
        raise RuntimeError("Use the existing Python 3.12 venv inside Ubuntu, not sudo.")
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError("Use the existing .venv-linux Python 3.12.")
    sys.path.insert(0, str(project))
    import numpy as np
    from PIL import Image
    from src.oracle import pipeline, transport, core
    from tools.ubuntu_vm.runtime import ValidationRuntime, verify_snapshot
    verify_snapshot(project)
    references = json.loads(args.references.read_text(encoding="utf-8"))
    expected = references["cases"][args.case]
    frozen = json.loads((project / "src/oracle/provenance.json").read_text(encoding="utf-8"))
    if references["candidate_sha256"] != frozen["candidate_sha256"]:
        raise ValueError("Reference candidate changed")
    directory = args.runtime.resolve(strict=True) if args.runtime else project / "runtime/linux-validation"
    node = project / ".linux-tools/node-v24.14.1-linux-x64/bin/node"
    runtime = ValidationRuntime(directory, str(node))
    runtime.verify()
    call = subprocess.run([str(node), "-e",
        "process.stdout.write(JSON.stringify(require('sharp').versions))"],
        env=runtime.environment(), capture_output=True, text=True, check=True)
    if json.loads(call.stdout) != frozen["renderer_versions"]:
        raise RuntimeError("STOP: renderer not aligned. No oracle fit/render/score performed.")
    image_path = project / "validation-references" / expected["input"]
    if sha(image_path.read_bytes()) != expected["input_sha256"]:
        raise ValueError("Prepared input changed")
    output_root = project / "validation-results"
    output_root.mkdir(exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix=args.case + "-parity-", dir=output_root))
    observed = []

    class ObservedSession(transport.Session):
        def __init__(self, *params, **kwargs):
            kwargs.update(mode="band-pipe", strip_native_rows=128, renderer_cache=False)
            super().__init__(*params, **kwargs)
            self.tap = PixelTap(self.proc.stdout)
            self.proc.stdout = self.tap

        def send(self, jobs):
            for job in jobs:
                name = job["name"]
                if sha(job["source"].encode()) != expected["candidate_text_sha256"].get(name):
                    raise ValueError("STOP: candidate geometry/text differs before rendering")
                key = condition_key(name, job["scale"], job["phase"], job["padding"])
                wrapper = core.sampling_svg(job["source"], job["scale"], job["phase"], job["padding"])
                if sha(wrapper.encode()) != expected["pixels"][key]["wrapper_text_sha256"]:
                    raise ValueError("STOP: sampling wrapper differs before rendering")
            return super().send(jobs)

        def next(self):
            job = self.jobs[self.position]
            key = condition_key(job["name"], job["scale"], job["phase"], job["padding"])
            self.tap.reset()
            native, peak = super().next()
            actual = {"raw_rgb_sha256": self.tap.digest.hexdigest(), "raw_bytes": self.tap.count,
                "native_rgb_float64le_sha256": sha(np.ascontiguousarray(native, dtype="<f8").tobytes())}
            wanted = expected["pixels"][key]
            equal = all(actual[field] == wanted[field] for field in actual)
            observed.append({"condition": key, "actual": actual, "expected": wanted, "equal": equal})
            if not equal:
                raise ValueError("STOP: first real render/integrated-pixel difference: " + key)
            return native, peak

    report = {"case": args.case, "production_approved": False, "serialization_changed": False,
              "no_scores_or_saved_pixels_supplied_to_Linux_pipeline": True}
    try:
        with Image.open(image_path) as source, patch.object(transport, "Session", ObservedSession):
            text, actual = pipeline.convert(source.convert("RGBA"), expected["filter_speckle"],
                                            runtime=runtime, directory=output)
        decisions = {key: actual[key] == value for key, value in expected["decisions"].items()}
        if not all(decisions.values()):
            raise ValueError("STOP: controls/scores/rankings/abstention differ; do not correct the candidate")
        if text is None or sha(text.replace("\r\n", "\n").encode()) != expected["selected_lf_sha256"]:
            raise ValueError("STOP: selected SVG differs beyond line endings")
        if len(observed) != len(expected["pixels"]):
            raise ValueError("STOP: missing render observations")
        report.update(status="all_observed_fields_exact", decisions_exact=decisions,
            input_exact=True, candidates_exact=True, all_raw_renders_exact=True,
            integrated_pixels_exact=True, selected_svg_eol_normalized_exact=True,
            library_versions_exact=True, condition_count=len(observed))
    except Exception as error:
        report.update(status="stopped_at_first_difference_or_runtime_error", error=str(error))
        raise
    finally:
        report["pixels"] = observed
        with (output / "parity-observed.json").open("xb") as stream:
            stream.write((json.dumps(report, indent=2) + "\n").encode())
        print(json.dumps({"report": str(output / "parity-observed.json"),
                          "status": report.get("status"), "production_approved": False}), flush=True)


if __name__ == "__main__":
    main()
