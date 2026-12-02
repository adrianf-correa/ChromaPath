"""Ablate physical events in one saved fit, in its unchanged SVG context.

This is a diagnostic probe. It neither selects a production rule nor changes
the backend; every variant replaces only one traced cubic command.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from tools.geometry_experiment import render
from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_composite_context_audit import (backend_retract, binary, components_holes,
                                                  crop_svg, max_boundary_distance, only_path,
                                                  path_translation, replace_command,
                                                  svg_parts, trace_groups, values)
from tools.splice_event_budget_audit import describe_events, select_records, trace_catalog
from tools.splice_joint_event_audit import selected_indices
from tools.splice_resampling_audit import metric, refit_all


TARGET = "thin-neck-192-phase0.5:c1:s16"


def run(root, output, probe, node, target, scale):
    catalog, contours, _ = trace_catalog(root)
    records = {row["id"]: row for row in select_records(root, catalog)}
    record = records[target]
    points = geometric_vertices(np.asarray(record["points"], dtype=float))
    events = describe_events(points, contours[record["case"]], record["contour"])
    selected = sorted(set([0, len(points)-1, *selected_indices(events, "peaks_contact")]))
    interior = selected[1:-1]
    omitted = sorted(set(range(1, len(points)-1)) - set(interior))
    sets = {"original": list(range(len(points))), "initial": selected}
    for index in interior:
        sets[f"remove-{index}"] = [i for i in selected if i != index]
    for index in omitted:
        sets[f"add-{index}"] = sorted([*selected, index])
    fits = refit_all(probe, {name: points[indices] for name, indices in sets.items()})
    stem = root/"junction-representation-decisions-forward-zero"/record["family"]/record["case"]/"curvature-back"
    source = stem.with_suffix(".svg").read_text(encoding="utf-8")
    paths, parts = svg_parts(source)
    groups = trace_groups(stem.with_suffix(".jsonl"))
    assert len(groups) == len(parts)
    part = parts[record["contour"]]
    assert len(groups[record["contour"]]["fits"]) == len(part[2])
    trace = groups[record["contour"]]["fits"][record["segment"]]
    old_raw = np.asarray(trace["raw_controls"])
    assert np.max(np.abs(fits["original"]["controls"]-old_raw)) < 1e-6
    emitted = values(part[2][record["segment"]].group())[:6].reshape(3, 2)
    old_emitted = np.asarray(trace["controls"])
    offset = emitted[0]-old_emitted[1]
    assert np.max(np.abs(emitted-(old_emitted[1:]+offset))) < 1e-6
    assert np.max(np.abs(backend_retract(old_raw)-old_emitted)) < 1e-6
    translation = path_translation(paths[part[0]])
    output.mkdir(parents=True, exist_ok=False)
    # Preserve enough context to expose neighboring fill and painter order.
    screen = json.loads((root/"splice-initial-event-screen-v3/report.json").read_text())
    box = next(row["box"] for row in screen["rows"] if row["id"] == target)
    jobs = []
    for name, fit in fits.items():
        controls = backend_retract(fit["controls"])
        full_svg = replace_command(source, paths, part, record["segment"],
                                   controls, offset)
        svg = crop_svg(full_svg, box)
        path = output/f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        jobs.extend([{"input": str(path.resolve()),
                      "output": str((output/f"{name}.png").resolve()), "scale": scale},
                     {"input": str((output/f"{name}-path.svg").resolve()),
                      "output": str((output/f"{name}-path.png").resolve()), "scale": scale}])
        (output/f"{name}-path.svg").write_text(only_path(svg, part[0]), encoding="utf-8")
        if name in ("original", "initial", "add-14", "add-15"):
            full_path = output/f"{name}-full.svg"
            full_path.write_text(full_svg, encoding="utf-8")
            full_only = output/f"{name}-full-path.svg"
            full_only.write_text(only_path(full_svg, part[0]), encoding="utf-8")
            for input_path, output_path in ((full_path, output/f"{name}-full.png"),
                                            (full_only, output/f"{name}-full-path.png")):
                jobs.append({"input": str(input_path.resolve()),
                             "output": str(output_path.resolve()), "scale": scale})
    reference = root/record["family"]/record["case"]/"reference.svg"
    jobs.append({"input": str(reference.resolve()),
                 "output": str((output/"reference-full.png").resolve()), "scale": scale})
    render(node, output, "event-ablation", jobs)
    x, y, w, h = box
    ref = np.asarray(Image.open(output/"reference-full.png").convert("RGB"), dtype=np.int16)
    ref = ref[y*scale:(y+h)*scale, x*scale:(x+w)*scale]
    original_rgb = np.asarray(Image.open(output/"original.png").convert("RGB"), dtype=np.int16)
    original_mask = binary(output/"original-path.png")
    rows = []
    for name, indices in sets.items():
        fit = fits[name]
        raw = fit["controls"]
        final = backend_retract(raw)
        rgb = np.asarray(Image.open(output/f"{name}.png").convert("RGB"), dtype=np.int16)
        mask = binary(output/f"{name}-path.png")
        assert rgb.shape == ref.shape
        before = np.abs(original_rgb-ref).sum(axis=2)
        after = np.abs(rgb-ref).sum(axis=2)
        delta = after-before
        full_topology = None
        if (output/f"{name}-full-path.png").exists():
            full_topology = components_holes(binary(output/f"{name}-full-path.png"))
        rows.append({"name": name, "indices": indices,
                     "physical_points": points[indices].tolist(),
                     "returned_curves": fit["returned_curves"],
                     "raw_controls": raw.tolist(), "emitted_controls": final.tolist(),
                     "retract_shift": float(np.max(np.abs(raw-final))),
                     "physical_fit_error_max": metric(raw, points)["bidirectional_max"],
                     "rgb_changed_from_original_px2": float(np.any(rgb != original_rgb, axis=2).sum()/scale**2),
                     "reference_l1": float(after.sum()/scale**2),
                     "reference_l1_delta_from_original": float(delta.sum()/scale**2),
                     "reference_pixels_worsened_px2": float((delta > 0).sum()/scale**2),
                     "reference_pixels_improved_px2": float((delta < 0).sum()/scale**2),
                     "target_path_lost_px2": float((original_mask & ~mask).sum()/scale**2),
                     "target_path_added_px2": float((mask & ~original_mask).sum()/scale**2),
                     "target_path_max_boundary_px": max_boundary_distance(original_mask, mask, scale),
                     "target_path_crop_topology": components_holes(mask),
                     "target_path_full_topology": full_topology})
    report = {"target": target, "scale": scale, "crop": box,
              "contour": record["contour"], "segment": record["segment"],
              "svg_path_index": part[0], "offset": offset.tolist(),
              "path_translation": translation.tolist(),
              "physical_vertices": points.tolist(), "event_descriptions": events,
              "initial_event_indices": interior, "omitted_physical_indices": omitted,
              "original_addition": "Not a distinct valid intervention: the original fit already uses every physical vertex; duplicating one would change sample weight, not add an event.",
              "rows": rows,
              "method": "Single physical-vertex deletion from initial event set and single omitted-vertex add-back, exact Rust fit probe and retract_handles, one SVG cubic replaced in original painter context, 4x/8x rendered comparison to fixture reference."}
    (output/"report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--probe", type=Path, required=True)
    parser.add_argument("--node", default="node")
    parser.add_argument("--target", default=TARGET)
    parser.add_argument("--scale", type=int, default=4)
    args = parser.parse_args()
    report = run(args.root, args.output, args.probe, args.node, args.target, args.scale)
    print(json.dumps({"target": report["target"], "rows": len(report["rows"]),
                      "output": str(args.output/"report.json")}, indent=2))
