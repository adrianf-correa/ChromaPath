"""Compare saved direct Rust splice probes in physical coordinates and render."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from PIL import Image

from tools.geometry_experiment import render


MODES = tuple(f"{direction}-{position}" for direction in ("forward", "reverse")
              for position in ("zero", "one", "quarter", "half", "last"))


def run(root, output, node):
    reports = {}
    jobs = []
    for mode in MODES:
        folder = root / f"circular-splice-direct-{mode}"
        report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
        reports[mode] = {}
        for row in report["rows"]:
            key = (row["family"], row["case"])
            reports[mode][key] = row
            source = folder / row["family"] / row["case"] / "curvature-back.svg"
            target = folder / row["family"] / row["case"] / "curvature-back.png"
            jobs.append({"input": str(source.resolve()), "output": str(target.resolve()), "scale": 4})
    render(node, output.parent, "circular-splice-direct", jobs)
    baseline_mode = MODES[0]
    rows = []
    for key, baseline in reports[baseline_mode].items():
        folder = root / f"circular-splice-direct-{baseline_mode}" / key[0] / key[1]
        original_svg = (folder / "curvature-back.svg").read_bytes()
        original_png = np.asarray(Image.open(folder / "curvature-back.png").convert("RGB"), dtype=np.int16)
        for mode in MODES:
            row = reports[mode][key]
            path = root / f"circular-splice-direct-{mode}" / key[0] / key[1]
            image = np.asarray(Image.open(path / "curvature-back.png").convert("RGB"), dtype=np.int16)
            different = int(np.count_nonzero(np.abs(image - original_png).max(axis=2) > 8))
            cuts_equivalent = all(
                Counter(map(tuple, left)) == Counter(map(tuple, right))
                for left, right in zip(baseline["raw_cut_points_by_contour"],
                                       row["raw_cut_points_by_contour"]))
            rows.append({"family": key[0], "case": key[1], "mode": mode,
                         "contours": len(row["raw_cut_points_by_contour"]),
                         "cuts_equivalent": cuts_equivalent,
                         "svg_exact": (path / "curvature-back.svg").read_bytes() == original_svg,
                         "render_exact": different == 0,
                         "changed_pixels_rgb_gt8": different})
    result = {"baseline": baseline_mode, "comparisons": rows,
              "cuts_equivalent": sum(row["cuts_equivalent"] for row in rows),
              "render_exact": sum(row["render_exact"] for row in rows)}
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("cuts equivalent", result["cuts_equivalent"], "of", len(rows))
    print("renders exact", result["render_exact"], "of", len(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    args = parser.parse_args()
    run(args.root, args.output, args.node)
