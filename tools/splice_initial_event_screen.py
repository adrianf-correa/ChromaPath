"""Small saved-case screen for visible initial-event losses; no rule or backend edits."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

from tools.geometry_experiment import render
from tools.splice_composite_context_audit import (backend_retract, crop_svg,
                                                  path_translation, replace_command,
                                                  svg_parts, trace_groups, values)
from tools.splice_event_budget_audit import select_records, trace_catalog
from tools.splice_resampling_audit import cubic


def screen(root, output, node, limit=16, scale=4):
    if scale != 4:
        raise ValueError("saved reference.png controls use 4x")
    catalog, _, _ = trace_catalog(root)
    records = {record["id"]: record for record in select_records(root, catalog)}
    metrics = json.loads((root/"splice-metric-divergence-audit/report.json").read_text())
    ranked = sorted((row for row in metrics["rows"]
                     if row["original_to_initial_raster_delta"] > 0
                     and row["family"] not in ("junction-tip-regressions", "seam-resegmented")),
                    key=lambda row: -row["original_to_initial_raster_delta"])
    output.mkdir(parents=True, exist_ok=False)
    cases, jobs, skipped = [], [], []
    for summary in ranked[:limit]:
        record = records[summary["id"]]
        stem = root/"junction-representation-decisions-forward-zero"/record["family"]/record["case"]/"curvature-back"
        source = stem.with_suffix(".svg").read_text(encoding="utf-8")
        groups = trace_groups(stem.with_suffix(".jsonl"))
        paths, parts = svg_parts(source)
        if len(groups) != len(parts) or not all(len(g["fits"]) == len(p[2])
                                                   for g, p in zip(groups, parts)):
            skipped.append({"id": record["id"], "reason": "trace group/subpath mapping not exact",
                            "groups": len(groups), "subpaths": len(parts)})
            continue
        part = parts[record["contour"]]
        path_index = part[0]
        fit = groups[record["contour"]]["fits"][record["segment"]]
        actual = values(part[2][record["segment"]].group())[:6].reshape(3, 2)
        traced = np.asarray(fit["controls"])
        offset = actual[0]-traced[1]
        assert np.max(np.abs(actual-(traced[1:]+offset))) < 1e-6
        initial_raw = np.asarray(summary["controls"]["initial"])
        original = backend_retract(fit["raw_controls"])
        initial = backend_retract(initial_raw)
        assert np.max(np.abs(original-traced)) < 1e-6
        translation = path_translation(paths[path_index])
        envelope = np.vstack([cubic(curve, np.linspace(0, 1, 1025))
                              for curve in (original, initial)])+offset+translation
        minimum = np.maximum(np.floor(envelope.min(axis=0)-12).astype(int), 0)
        size = np.asarray([int(ET.fromstring(source).attrib["width"]),
                           int(ET.fromstring(source).attrib["height"])])
        maximum = np.minimum(np.ceil(envelope.max(axis=0)+12).astype(int), size)
        box = [int(minimum[0]), int(minimum[1]),
               int(maximum[0]-minimum[0]), int(maximum[1]-minimum[1])]
        if box[2] <= 0 or box[3] <= 0:
            continue
        directory = output/record["id"].replace(":", "_")
        directory.mkdir()
        for state, controls in (("original", original), ("initial", initial)):
            svg = crop_svg(replace_command(source, paths, part, record["segment"],
                                           controls, offset), box)
            svg_path = directory/f"{state}.svg"
            svg_path.write_text(svg, encoding="utf-8")
            jobs.append({"input": str(svg_path.resolve()),
                         "output": str((directory/f"{state}.png").resolve()),
                         "scale": scale})
        cases.append({"id": record["id"], "family": record["family"],
                      "case": record["case"], "path_index": path_index,
                      "group": record["contour"], "segment": record["segment"],
                      "box": box, "source": str(stem), "directory": str(directory),
                      "initial_raster_delta": summary["original_to_initial_raster_delta"],
                      "initial_points": summary["sample_count_initial"],
                      "physical_points": summary["physical_count"],
                      "retract_original_shift": float(np.max(np.abs(
                          np.asarray(fit["raw_controls"])-original))),
                      "retract_initial_shift": float(np.max(np.abs(initial_raw-initial))),
                      "emitted_control_delta": float(np.max(np.abs(original-initial)))})
    render(node, output, "initial-screen", jobs)
    for row in cases:
        directory = Path(row["directory"])
        original = np.asarray(Image.open(directory/"original.png").convert("RGB"), dtype=np.int16)
        initial = np.asarray(Image.open(directory/"initial.png").convert("RGB"), dtype=np.int16)
        x, y, w, h = row["box"]
        reference_file = root/row["family"]/row["case"]/"reference.png"
        reference = np.asarray(Image.open(reference_file).convert("RGB"), dtype=np.int16)
        reference = reference[y*scale:(y+h)*scale, x*scale:(x+w)*scale]
        assert reference.shape == original.shape == initial.shape
        before_error = np.abs(original-reference).sum(axis=2)
        after_error = np.abs(initial-reference).sum(axis=2)
        delta = after_error-before_error
        row.update({"visible_rgb_changed_px2": float(np.any(original != initial, axis=2).sum()/scale**2),
                    "reference_error_l1_original": float(before_error.sum()/scale**2),
                    "reference_error_l1_initial": float(after_error.sum()/scale**2),
                    "reference_error_l1_delta": float(delta.sum()/scale**2),
                    "pixels_worsened_px2": float((delta > 0).sum()/scale**2),
                    "pixels_improved_px2": float((delta < 0).sum()/scale**2)})
    report = {"rows": cases, "skipped": skipped, "method": "Saved controlled examples, one command changed from raw fit to initial-event fit after exact retract_handles, unchanged neighbor paths/painter order, 4x crop against known fixture reference. Ranking before screen uses earlier isolated raster loss only; no new selection rule."}
    (output/"report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", default="node")
    parser.add_argument("--limit", type=int, default=16)
    args = parser.parse_args()
    report = screen(args.root, args.output, args.node, args.limit)
    print(json.dumps({"rows": len(report["rows"]), "report": str(args.output/"report.json")}, indent=2))
