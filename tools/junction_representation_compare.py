"""Compare broad representation sweeps with the accepted experimental encoding."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def report_rows(path):
    return {row["case"]: row for row in json.loads((path/"report.json").read_text())["rows"]}


def controlled_path(root, row):
    return root/row["family"]/row["case"]


def run(output, canonical_controlled, canonical_real, inputs):
    output.parent.mkdir(parents=True, exist_ok=True)
    canonical_rows = report_rows(canonical_controlled)
    canonical_real_rows = report_rows(canonical_real)
    result = {"canonical_controlled": str(canonical_controlled),
              "canonical_real": str(canonical_real), "representations": {}}
    for item in inputs:
        mode, controlled, real = item.split("=", 2)
        controlled, real = Path(controlled), Path(real)
        rows = report_rows(controlled)
        real_rows = report_rows(real)
        section = {"controlled": [], "real": []}
        for case, row in rows.items():
            old = canonical_rows[case]
            old_dir = controlled_path(canonical_controlled, old)
            new_dir = controlled_path(controlled, row)
            old_svg = old_dir/"contour-guard-final.svg"
            new_svg = new_dir/"contour-guard-final.svg"
            old_png = np.asarray(Image.open(old_dir/"contour-guard-final.png").convert("RGB"), dtype=np.int16)
            new_png = np.asarray(Image.open(new_dir/"contour-guard-final.png").convert("RGB"), dtype=np.int16)
            delta = np.abs(old_png-new_png).max(axis=2)
            a = old["variants"]["contour-guard"]
            b = row["variants"]["contour-guard"]
            entry = {
                "case": case, "scene": row["scene"],
                "svg_exact": old_svg.read_bytes() == new_svg.read_bytes(),
                "render_exact": bool(np.array_equal(old_png, new_png)),
                "changed_pixels_rgb_gt8": int(np.count_nonzero(delta > 8)),
                "mismatch_area_before": a["mismatch_area_px"],
                "mismatch_area_after": b["mismatch_area_px"],
                "uncovered_area_before": a["uncovered_area_px"],
                "uncovered_area_after": b["uncovered_area_px"],
                "boundary_max_before": a["silhouette"]["boundary_max_px"],
                "boundary_max_after": b["silhouette"]["boundary_max_px"],
                "topology_exact": all(
                    a["rendered_topology"][label][measure] == b["rendered_topology"][label][measure]
                    for label in a["rendered_topology"] for measure in ("components", "holes")),
                "topology_areas_exact": a["rendered_topology"] == b["rendered_topology"],
            }
            if case == "thin-neck-192-phase0.5":
                outside = delta.copy(); outside[68*4:97*4,114*4:145*4] = 0
                entry["changed_rgb_gt8_outside_junction_roi"] = int(np.count_nonzero(outside > 8))
            section["controlled"].append(entry)
        for case, row in real_rows.items():
            old = canonical_real_rows[case]
            old_dir, new_dir = canonical_real/case, real/case
            old_png = np.asarray(Image.open(old_dir/"contour-guard.png").convert("RGB"), dtype=np.int16)
            new_png = np.asarray(Image.open(new_dir/"contour-guard.png").convert("RGB"), dtype=np.int16)
            delta = np.abs(old_png-new_png).max(axis=2)
            section["real"].append({
                "case": case,
                "svg_exact": (old_dir/"contour-guard-final.svg").read_bytes() ==
                             (new_dir/"contour-guard-final.svg").read_bytes(),
                "render_exact": bool(np.array_equal(old_png, new_png)),
                "changed_pixels_rgb_gt8": int(np.count_nonzero(delta > 8)),
            })
        section["summary"] = {
            "controlled_svg_exact": sum(row["svg_exact"] for row in section["controlled"]),
            "controlled_render_exact": sum(row["render_exact"] for row in section["controlled"]),
            "controlled_topology_exact": sum(row["topology_exact"] for row in section["controlled"]),
            "real_svg_exact": sum(row["svg_exact"] for row in section["real"]),
            "real_render_exact": sum(row["render_exact"] for row in section["real"]),
        }
        result["representations"][mode] = section
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--canonical-controlled", type=Path, required=True)
    parser.add_argument("--canonical-real", type=Path, required=True)
    parser.add_argument("inputs", nargs="+")
    args = parser.parse_args()
    run(args.output, args.canonical_controlled, args.canonical_real, args.inputs)
