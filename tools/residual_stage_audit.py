"""Stage audit for the three remaining geometric gates, using saved references.

Fixture names only select audit inputs. No fixture identity enters Rust decisions.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from tools.backend_probe.inspect import probe
from tools.geometry_experiment import read_labels, render
from tools.geometry_metrics import geometry_metrics, palette_labels
from tools.geometry_fixtures import PALETTE, SCENES as GEOMETRY_SCENES
from tools.local_split_fixtures import SCENES as COUNTER_SCENES, GUARD_SCENES
from tools.local_split_metrics import topology


CASES = (
    ("junction-tip-geometry", "arcs-192-phase0", GEOMETRY_SCENES),
    ("junction-tip-counterexamples", "thin-neck-192-phase0.5", COUNTER_SCENES),
    ("junction-tip-stress", "curved-stroke-384-phase0", GUARD_SCENES),
)
MODES = ("pixel", "staircase", "polygon", "smooth", "spline")


def changed_pixels(first, second):
    changed = np.any(first != second, axis=2)
    y, x = np.nonzero(changed)
    return dict(count=int(len(x)), bbox=None if not len(x) else
                [int(x.min()), int(y.min()), int(x.max()), int(y.max())])


def run(root, output, node, wasm):
    output.mkdir(parents=True, exist_ok=False)
    jobs, rows = [], []
    for family, case, scenes in CASES:
        old = root / family / case
        directory = output / case
        directory.mkdir()
        saved = json.loads((root / family / "report.json").read_text(encoding="utf-8"))
        prior = next(row for row in saved["rows"] if row["case"] == case)
        size, phase, scene = int(prior["size"]), float(prior["phase"]), prior["scene"]
        input_rgba = np.frombuffer((old / "input.rgba").read_bytes(), dtype=np.uint8).reshape(size, size, 4)
        masks = {}
        for variant, patch in (("control", ""), ("contact-tip", "local-guard-contact-tip")):
            paths = {}
            for mode in MODES:
                stem = directory / f"{variant}-{mode}"
                raw = probe(node, wasm, old / "input.rgba", (size, size),
                            prior["preprocessing"]["filter_speckle"], stem, patch,
                            trace_mode=None if mode == "spline" else mode)
                if mode == "spline":
                    assert stem.with_suffix(".svg").read_bytes() == (old / f"{variant}.svg").read_bytes()
                rgba = np.frombuffer(stem.with_suffix(".rgba").read_bytes(), dtype=np.uint8).reshape(size, size, 4)
                assert np.array_equal(rgba, np.frombuffer((old / f"{variant}.rgba").read_bytes(),
                                                  dtype=np.uint8).reshape(size, size, 4))
                if mode == "pixel":
                    masks[variant] = rgba
                paths[mode] = raw
                jobs.append(dict(input=str(stem.with_suffix(".svg").resolve()),
                                 output=str((directory / f"{variant}-{mode}.png").resolve()), scale=4))
            print("Traced stages", case, variant, flush=True)
        reference = read_labels(old / "reference.png")
        rows.append(dict(case=case, family=family, scene=scene, size=size, phase=phase,
                         directory=directory, prior=prior, scenes=scenes,
                         input_sha256=hashlib.sha256(input_rgba.tobytes()).hexdigest(),
                         segmentation_delta=changed_pixels(masks["control"], masks["contact-tip"]),
                         source_alpha_exact=bool(np.array_equal(masks["control"][:,:,3], masks["contact-tip"][:,:,3])),
                         labels={name: palette_labels(mask[:,:,:3], PALETTE)
                                 for name, mask in masks.items()}, reference=reference))
    renderer = render(node, output, "stages", jobs)
    report_rows = []
    for row in rows:
        reference, directory = row["reference"], row["directory"]
        variants = {}
        for variant in ("control", "contact-tip"):
            mask_labels = row["labels"][variant]
            stages = {"segmentation": dict(topology=topology(mask_labels),
                                            **geometry_metrics(reference, np.repeat(np.repeat(mask_labels, 4, 0), 4, 1), 4))}
            for mode in MODES:
                actual = read_labels(directory / f"{variant}-{mode}.png")
                stats = dict(**geometry_metrics(reference, actual, 4), topology=topology(actual))
                stats["local"] = {}
                for name, box in row["scenes"][row["scene"]]["regions"].items():
                    left, top, right, bottom = [round((v * row["size"] / 192 + row["phase"]) * 4)
                                                for v in box]
                    ref_roi, act_roi = reference[top:bottom, left:right], actual[top:bottom, left:right]
                    stats["local"][name] = dict(
                        uncovered_area_px=float(np.count_nonzero((ref_roi != 0) & (act_roi == 0)) / 16),
                        mismatch_area_px=float(np.count_nonzero(ref_roi != act_roi) / 16))
                stages[mode] = stats
            variants[variant] = stages
        report_rows.append(dict(case=row["case"], family=row["family"],
                                input_sha256=row["input_sha256"],
                                segmentation_delta=row["segmentation_delta"],
                                source_alpha_exact=row["source_alpha_exact"], variants=variants))
    result = dict(wasm_sha256=hashlib.sha256(wasm.read_bytes()).hexdigest(),
                  renderer=renderer, rows=report_rows)
    (output / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--wasm", type=Path, required=True)
    args = parser.parse_args()
    run(args.root, args.output, args.node, args.wasm)
