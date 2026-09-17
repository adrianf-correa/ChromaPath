"""Target-only audit of the isolated pixel-color ownership hypothesis."""
import argparse
import json
from pathlib import Path

import numpy as np

from src.svg_postprocess import simplify_svg_colors
from tools.backend_probe.inspect import probe
from tools.geometry_experiment import read_labels, render
from tools.geometry_metrics import geometry_metrics
from tools.residual_stage_audit import CASES


def run(root, output, node, wasm, ratios):
    output.mkdir(parents=True, exist_ok=False)
    jobs, records = [], []
    for family, case, scenes in CASES:
        old = root / family / case
        prior = next(row for row in json.loads((root / family / "report.json").read_text())["rows"]
                     if row["case"] == case)
        size, phase, scene = int(prior["size"]), float(prior["phase"]), prior["scene"]
        directory = output / case
        directory.mkdir()
        for ratio in ratios:
            name = f"ratio-{ratio:g}"
            stem = directory / name
            raw = probe(node, wasm, old / "input.rgba", (size,size),
                        prior["preprocessing"]["filter_speckle"], stem,
                        "local-guard-contact-tip-color", watch=0, color_ratio=ratio)
            final = simplify_svg_colors(raw)[0]
            path = directory / f"{name}-final.svg"
            path.write_text(final, encoding="utf-8")
            jobs.append(dict(input=str(path.resolve()), output=str((directory / f"{name}-final.png").resolve()), scale=4))
            events = [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]
            ownership = [e for e in events if e.get("event") == "color_reassignment"]
            records.append(dict(case=case, family=family, scene=scene, size=size, phase=phase,
                                ratio=ratio, name=name, changed=len(ownership),
                                changed_sources=sorted(set(e["source"] for e in ownership)),
                                ownership=ownership, raw_equals_tip=raw == (old / "contact-tip.svg").read_text(),
                                final_equals_tip=final == (old / "contact-tip-final.svg").read_text()))
            print("Traced", case, name, "changes", len(ownership), flush=True)
    renderer = render(node, output, "trial", jobs)
    for row in records:
        old = root / row["family"] / row["case"]
        directory = output / row["case"]
        reference = read_labels(old / "reference.png")
        actual = read_labels(directory / f"{row['name']}-final.png")
        row.update(geometry_metrics(reference, actual, 4))
        row["local"] = {}
        scenes = next(s for f,c,s in CASES if c == row["case"])
        for region, box in scenes[row["scene"]]["regions"].items():
            left,top,right,bottom = [round((v * row["size"] / 192 + row["phase"]) * 4) for v in box]
            ref_roi, act_roi = reference[top:bottom,left:right], actual[top:bottom,left:right]
            row["local"][region] = dict(
                uncovered_area_px=float(np.count_nonzero((ref_roi != 0) & (act_roi == 0)) / 16),
                mismatch_area_px=float(np.count_nonzero(ref_roi != act_roi) / 16))
        print("Measured", row["case"], row["name"], row["silhouette"]["boundary_max_px"], row["local"], flush=True)
    result = dict(renderer=renderer, rows=records)
    (output / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--wasm", type=Path, required=True)
    parser.add_argument("--ratios", type=float, nargs="+", default=[1.2, 1.5, 2, 3])
    args = parser.parse_args()
    run(args.root, args.output, args.node, args.wasm, args.ratios)
