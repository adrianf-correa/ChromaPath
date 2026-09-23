"""Measure whether fit decisions survive cyclic and reversed contour encodings."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from src.svg_postprocess import simplify_svg_colors
from tools.geometry_experiment import render, read_labels
from tools.geometry_metrics import geometry_metrics
from tools.local_split_metrics import topology


CASES = {
    "target": ("thin-neck-192-phase0.5", "junction-tip-counterexamples", (114, 68, 145, 97)),
    "other_size": ("thin-neck-384-phase0.5", "junction-tip-counterexamples", (118, 92, 171, 154)),
    "real_detail": ("Mickey_Mouse", "junction-tip-regressions", (125, 307, 163, 381)),
}


def point_at(group, index):
    point = group["smooth"]["points"][index]
    return [round(float(value), 9) for value in point]


def decisions(directory, label):
    result = []
    groups = json.loads((directory/label/"curvature-back-groups.json").read_text())
    for group_index, group in enumerate(groups):
        for event in group["edits"]:
            result.append({
                "group": group_index,
                "output": group.get("output"),
                "removed": point_at(group, event["removed"]),
                "replacement": point_at(group, event["replacement"]),
                "end": point_at(group, event["end"]),
            })
    return result


def run(root, output, node, inputs):
    output.mkdir(parents=True, exist_ok=False)
    runs = []
    jobs = []
    for item in inputs:
        mode, directory = item.split("=", 1)
        directory = Path(directory)
        for label, (case, _, _) in CASES.items():
            for variant in ("previous", "curvature-back"):
                raw = directory/label/f"{variant}.svg"
                final = output/f"{mode}-{label}-{variant}.svg"
                final.write_text(simplify_svg_colors(raw.read_text(encoding="utf-8"))[0], encoding="utf-8")
                png = final.with_suffix(".png")
                jobs.append({"input": str(final.resolve()), "output": str(png.resolve()), "scale": 4})
            runs.append({"mode": mode, "directory": str(directory), "label": label,
                         "case": case, "decisions": decisions(directory, label)})
    renderer = render(node, output, "representation", jobs)
    baseline = {label: output/f"forward-zero-{label}-curvature-back.png" for label in CASES}
    for row in runs:
        label = row["label"]
        case, family, box = CASES[label]
        previous_png = output/f'{row["mode"]}-{label}-previous.png'
        candidate_png = output/f'{row["mode"]}-{label}-curvature-back.png'
        previous_rgb = np.asarray(Image.open(previous_png).convert("RGB"))
        candidate_rgb = np.asarray(Image.open(candidate_png).convert("RGB"))
        canonical_rgb = np.asarray(Image.open(baseline[label]).convert("RGB"))
        delta = np.max(np.abs(candidate_rgb.astype(np.int16)-canonical_rgb.astype(np.int16)), axis=2)
        l,t,r,b = [value*4 for value in box]
        outside = delta.copy(); outside[t:b,l:r] = 0
        row["render"] = {
            "candidate_equals_canonical": bool(np.array_equal(candidate_rgb, canonical_rgb)),
            "candidate_changed_pixels": int(np.count_nonzero(delta)),
            "candidate_changed_rgb_gt8": int(np.count_nonzero(delta > 8)),
            "changed_rgb_gt8_outside_roi": int(np.count_nonzero(outside > 8)),
            "candidate_equals_previous_same_representation": bool(np.array_equal(candidate_rgb, previous_rgb)),
        }
        row["raw_svg"] = {
            variant: (output/f'{row["mode"]}-{label}-{variant}.svg').read_bytes() ==
                     (output/f'forward-zero-{label}-{variant}.svg').read_bytes()
            for variant in ("previous", "curvature-back")
        }
        if family == "junction-tip-counterexamples":
            reference = read_labels(root/family/case/"reference.png")
            actual = read_labels(candidate_png)
            row["geometry"] = geometry_metrics(reference, actual, 4)
            row["topology"] = topology(actual)
    result = {"renderer": renderer, "rows": runs}
    (output/"report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("inputs", nargs="+")
    args = parser.parse_args()
    run(args.root, args.output, args.node, args.inputs)
