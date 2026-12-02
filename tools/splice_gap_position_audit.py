"""Single-sample placement ablations in saved subarcs and their SVG painter context.

Explicit case/gap list is a diagnostic cohort, not a selector or production rule.
No adaptive-sample loop is used; every fit has initial events plus at most one
physical sample from the chosen gap.
"""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

from tools.geometry_experiment import render
from tools.geometry_fixtures import PALETTE
from tools.geometry_metrics import palette_labels
from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_composite_context_audit import (backend_retract, binary, crop_svg,
                                                  max_boundary_distance, only_path,
                                                  path_translation, replace_command,
                                                  svg_parts, trace_groups, values)
from tools.splice_event_budget_audit import select_records, trace_catalog
from tools.splice_joint_event_audit import stroke_raster
from tools.splice_resampling_audit import cubic, length_data, metric, refit_all


# Purposefully paired examples and scale siblings from the existing 130-record
# audit. These coordinates are diagnostic arc-index windows, never conditions.
PAIRS = (
    ("thin-neck-96-phase0:c1:s16", (4, 7)),
    ("thin-neck-96-phase0.5:c1:s17", (3, 5)),
    ("thin-neck-192-phase0.5:c1:s16", (11, 16)),
    ("thin-neck-384-phase0:c1:s20", (12, 19)),
    ("thin-neck-384-phase0.5:c1:s28", (1, 9)),
    ("seam-384-phase0:c3:s9", (13, 18)),
    ("arcs-384-phase0.5:c4:s10", (9, 13)),
    ("arcs-192-phase0.5:c1:s13", (14, 18)),
    ("curved-stroke-192-phase0.5:c3:s6", (15, 23)),
    ("curved-stroke-96-phase0:c1:s6", (2, 7)),
    ("triple-junction-384-phase0:c3:s10", None),
    ("triple-junction-96-phase0:c3:s8", None),
    ("Mickey_Mouse:c4:s8", None),
    ("Mickey_Mouse:c8:s63", (3, 9)),
    ("Mickey_Mouse:c0:s91", (1, 11)),
    ("Logo Perflex:c1:s11", (7, 11)),
)


def at_arc(points, arc, distance):
    return np.asarray([np.interp(distance, arc, points[:, coordinate])
                       for coordinate in (0, 1)], dtype=float)


def placements(points, selected, interval):
    arc, _ = length_data(points)
    variants = {"original": points,
                "initial": points[selected]}
    if interval is None:
        return variants, {}
    a, b = interval
    if a not in selected or b not in selected or b-a < 2:
        raise ValueError((interval, selected))
    inner = [i for i in range(a+1, b)]
    start, end = arc[a], arc[b]
    choices = {f"arc-{int(100*fraction)}": at_arc(points, arc,
               start+fraction*(end-start)) for fraction in (0.25, 0.5, 0.75)}
    chord = points[b]-points[a]
    offset = points[inner]-points[a]
    deviation = np.abs(chord[0]*offset[:, 1]-chord[1]*offset[:, 0])
    choices["max-chord-deviation"] = points[inner[int(np.argmax(deviation))]]
    lengths = np.linalg.norm(np.diff(points, axis=0), axis=1)
    turns = []
    for index in inner:
        prior, following = points[index]-points[index-1], points[index+1]-points[index]
        turns.append(abs(float(np.arctan2(prior[0]*following[1]-prior[1]*following[0],
                                             np.dot(prior, following)))))
    choices["max-local-turn"] = points[inner[int(np.argmax(turns))]]
    choices["first-neighbor"] = points[a+1]
    choices["last-neighbor"] = points[b-1]
    for index in inner:
        choices[f"physical-{index}"] = points[index]
    normalized = {}
    for name, point in choices.items():
        # Insert in physical arc order, including genuinely interpolated points.
        distances = np.linalg.norm(points[a:b+1]-point, axis=1)
        exact = np.flatnonzero(distances < 1e-10)
        if len(exact):
            physical_s = float(arc[a+int(exact[0])])
        else:
            edge = points[a+1:b+1]-points[a:b]
            shift = point-points[a:b]
            fraction = np.clip(np.einsum("ij,ij->i", shift, edge)/
                               np.maximum(np.einsum("ij,ij->i", edge, edge), 1e-30), 0, 1)
            residual = np.linalg.norm(shift-fraction[:, None]*edge, axis=1)
            nearest = int(np.argmin(residual))
            assert residual[nearest] < 1e-8
            physical_s = float(arc[a+nearest]+fraction[nearest]*lengths[a+nearest])
        position = int(np.searchsorted(arc[selected], physical_s))
        variants[name] = np.insert(points[selected], position, point, axis=0)
        normalized[name] = {"point": point.tolist(),
                            "s_within_gap": float((physical_s-start)/(end-start)),
                            "s_whole_subarc": float(physical_s/arc[-1])}
    return variants, normalized


def run(root, output, probe, node, scale, only_ids=None):
    catalog, _, _ = trace_catalog(root)
    records = {record["id"]: record for record in select_records(root, catalog)}
    geometry = {row["id"]: row for row in json.loads(
        (root/"splice-gap-geometry/report.json").read_text())["rows"]}
    output.mkdir(parents=True, exist_ok=False)
    cases, jobs = [], {}
    for identifier, interval in PAIRS:
        if only_ids is not None and identifier not in only_ids:
            continue
        record = records[identifier]
        points = geometric_vertices(np.asarray(record["points"], dtype=float))
        selected = geometry[identifier]["selected_indices"]
        variants, positions = placements(points, selected, interval)
        case = {"id": identifier, "family": record["family"],
                "case": record["case"], "contour": record["contour"],
                "segment": record["segment"], "gap": list(interval) if interval else None,
                "physical": points, "selected_indices": selected,
                "variants": variants, "positions": positions}
        cases.append(case)
        for name, fit_points in variants.items():
            jobs[f"{identifier}::{name}"] = fit_points
    fitted = refit_all(probe, jobs)
    for case in cases:
        identifier = case["id"]
        stem = root/"junction-representation-decisions-forward-zero"/case["family"]/case["case"]/"curvature-back"
        source = stem.with_suffix(".svg").read_text(encoding="utf-8")
        paths, parts = svg_parts(source)
        groups = trace_groups(stem.with_suffix(".jsonl"))
        if len(parts) != len(groups) or any(len(p[2]) != len(g["fits"])
                                            for p, g in zip(parts, groups)):
            case["skip"] = "trace/subpath mapping not exact"
            continue
        part = parts[case["contour"]]
        fit = groups[case["contour"]]["fits"][case["segment"]]
        original = fitted[f"{identifier}::original"]["controls"]
        assert np.max(np.abs(original-np.asarray(fit["raw_controls"]))) < 1e-5
        emitted = values(part[2][case["segment"]].group())[:6].reshape(3, 2)
        offset = emitted[0]-np.asarray(fit["controls"])[1]
        assert np.max(np.abs(emitted-(np.asarray(fit["controls"])[1:]+offset))) < 1e-5
        translation = path_translation(paths[part[0]])
        frame = np.vstack([cubic(backend_retract(fitted[f"{identifier}::{name}"]["controls"]),
                                np.linspace(0, 1, 513)) for name in case["variants"]])
        frame += offset+translation
        size = np.asarray([int(ET.fromstring(source).attrib["width"]),
                           int(ET.fromstring(source).attrib["height"])])
        low = np.maximum(np.floor(frame.min(axis=0)-8).astype(int), 0)
        high = np.minimum(np.ceil(frame.max(axis=0)+8).astype(int), size)
        box = [int(low[0]), int(low[1]), int(high[0]-low[0]), int(high[1]-low[1])]
        directory = output/identifier.replace(":", "_").replace(" ", "_")
        directory.mkdir()
        case.update({"path_index": part[0], "box": box, "directory": str(directory),
                     "offset": offset.tolist(), "translation": translation.tolist()})
        fill = paths[part[0]].attrib["fill"].lstrip("#")
        fill_rgb = np.asarray([int(fill[i:i+2], 16) for i in (0, 2, 4)], dtype=float)
        case["target_palette_index"] = int(np.argmin(np.sum(
            (np.asarray(PALETTE, dtype=float)-fill_rgb)**2, axis=1)))
        case["rows"] = []
        render_jobs = []
        for name in case["variants"]:
            fitted_state = fitted[f"{identifier}::{name}"]
            raw = fitted_state["controls"]
            final = backend_retract(raw)
            svg = crop_svg(replace_command(source, paths, part, case["segment"], final, offset), box)
            svg_file = directory/f"{name}.svg"
            path_file = directory/f"{name}-path.svg"
            svg_file.write_text(svg, encoding="utf-8")
            path_file.write_text(only_path(svg, part[0]), encoding="utf-8")
            for input_file, output_file in ((svg_file, directory/f"{name}.png"),
                                            (path_file, directory/f"{name}-path.png")):
                render_jobs.append({"input": str(input_file.resolve()),
                                    "output": str(output_file.resolve()), "scale": scale})
            row = {"state": name, "sample_count": len(case["variants"][name]),
                   "position": case["positions"].get(name),
                   "returned_curves": fitted_state["returned_curves"],
                   "raw_controls": raw.tolist(), "emitted_controls": final.tolist(),
                   "retract_shift": float(np.max(np.abs(raw-final))),
                   "fit_error_bidirectional_max": metric(raw, case["physical"])["bidirectional_max"],
                   "stroke_raster": stroke_raster(raw, case["physical"])}
            case["rows"].append(row)
        reference_svg = root/case["family"]/case["case"]/"reference.svg"
        reference_png = root/case["family"]/case["case"]/"reference.png"
        if reference_svg.exists() and scale != 4:
            # Preserve the original viewBox. Some 384px fixtures draw in a
            # 192px viewBox, so cropping the SVG directly changes its scale.
            render_jobs.append({"input": str(reference_svg.resolve()),
                                "output": str((directory/"reference-full.png").resolve()),
                                "scale": scale})
        render(node, directory, "gap-placements", render_jobs)
        original_rgb = np.asarray(Image.open(directory/"original.png").convert("RGB"),
                                  dtype=np.int16)
        original_mask = binary(directory/"original-path.png")
        reference = None
        if reference_png.exists() and scale == 4:
            reference = np.asarray(Image.open(reference_png).convert("RGB"), dtype=np.int16)
        elif reference_svg.exists() and scale != 4:
            reference = np.asarray(Image.open(directory/"reference-full.png").convert("RGB"),
                                   dtype=np.int16)
        if reference is not None:
            x, y, w, h = box
            reference = reference[y*scale:(y+h)*scale, x*scale:(x+w)*scale]
            reference_labels = palette_labels(reference.astype(np.uint8), PALETTE)
        for row in case["rows"]:
            name = row["state"]
            rgb = np.asarray(Image.open(directory/f"{name}.png").convert("RGB"), dtype=np.int16)
            mask = binary(directory/f"{name}-path.png")
            visible = np.any(rgb != original_rgb, axis=2)
            path_difference = mask ^ original_mask
            row.update({"visible_rgb_changed_px2": float(visible.sum()/scale**2),
                        "target_path_lost_px2": float((original_mask & ~mask).sum()/scale**2),
                        "target_path_added_px2": float((mask & ~original_mask).sum()/scale**2),
                        "target_path_max_boundary_px": max_boundary_distance(original_mask, mask, scale),
                        "path_difference_hidden_px2": float((path_difference & ~visible).sum()/scale**2),
                        "path_difference_exposed_px2": float((path_difference & visible).sum()/scale**2)})
            if reference is not None:
                error = np.abs(rgb-reference).sum(axis=2)
                row["reference_l1"] = float(error.sum()/scale**2)
                labels = palette_labels(rgb.astype(np.uint8), PALETTE)
                target = case["target_palette_index"]
                row["reference_wrong_color_px2"] = float((labels != reference_labels).sum()/scale**2)
                row["reference_target_missing_px2"] = float(((reference_labels == target) &
                                                               (labels != target)).sum()/scale**2)
                row["reference_target_extra_px2"] = float(((reference_labels != target) &
                                                             (labels == target)).sum()/scale**2)
        if reference is not None:
            base_error = case["rows"][0]["reference_l1"]
            for row in case["rows"]:
                row["reference_l1_delta_from_original"] = row["reference_l1"]-base_error
        for key in ("physical", "variants"):
            del case[key]
    report = {"scale": scale, "cases": cases,
              "method": "Saved physical subarcs, original vs initial peak/contact sample set, at most one inserted sample at explicit physical arc positions, exact Rust fit probe and retract_handles, one SVG cubic replaced with all neighbors/fills/painter order unchanged. 4x/8x local render; controlled reference SVG when present. Diagnostic pairs only, not 54+12 candidate gate."}
    (output/"report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--probe", type=Path, required=True)
    parser.add_argument("--node", default="node")
    parser.add_argument("--scale", type=int, default=4)
    parser.add_argument("--ids", nargs="*", help="Optional exact diagnostic IDs")
    args = parser.parse_args()
    report = run(args.root, args.output, args.probe, args.node, args.scale,
                 set(args.ids) if args.ids else None)
    print(json.dumps({"cases": len(report["cases"]), "output": str(args.output/"report.json")}, indent=2))
