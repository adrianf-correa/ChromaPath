"""Isolated arc-length fit-input audit; never used by the production pipeline."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from tools.circular_splice_audit import MODES, load_cases
from tools.splice_resampling_audit import (cubic, length_data, load_records, metric,
                                           metric_path, refit_all, sample_polyline,
                                           variants)


def geometric_vertices(points):
    """Remove only numerically collinear inserted samples, not actual bends."""
    kept = [np.asarray(points[0], dtype=float)]
    for i in range(1, len(points) - 1):
        p, q = np.asarray(points[i], dtype=float), np.asarray(points[i + 1], dtype=float)
        a = kept[-1]
        edge = q - a
        fraction = float(np.dot(p - a, edge) / max(np.dot(edge, edge), 1e-30))
        residual = np.linalg.norm(p - (a + np.clip(fraction, 0, 1) * edge))
        if residual > 1e-9:
            kept.append(p)
    kept.append(np.asarray(points[-1], dtype=float))
    return np.asarray(kept)


def canonical_samples(points, density, preserve_events=True):
    skeleton = geometric_vertices(points)
    arc, _ = length_data(skeleton)
    if arc[-1] == 0:
        return skeleton.copy(), skeleton.copy()
    samples = np.linspace(0, arc[-1], density)
    if preserve_events:
        samples = np.sort(np.r_[samples, arc[1:-1]])
        unique = [samples[0]]
        for value in samples[1:]:
            if value - unique[-1] > 1e-10:
                unique.append(value)
        samples = np.asarray(unique)
    return np.column_stack((np.interp(samples, arc, skeleton[:, 0]),
                            np.interp(samples, arc, skeleton[:, 1]))), skeleton


def raster_error(curves, points, scale=4):
    """Local centerline coverage proxy, not a filled-SVG/topology assertion."""
    physical = sample_polyline(points, 2048)
    fitted = np.vstack([cubic(curve, np.linspace(0, 1, 1025))[:-1]
                        for curve in curves] + [curves[-1][3:4]])
    both = np.vstack((physical, fitted))
    low = both.min(axis=0) - 2
    high = both.max(axis=0) + 2
    size = tuple(np.ceil((high - low) * scale).astype(int) + 1)
    if size[0] * size[1] > 20_000_000:
        return None
    def mask(coords):
        image = Image.new("1", size)
        draw = ImageDraw.Draw(image)
        draw.line([tuple((point - low) * scale) for point in coords], fill=1, width=1)
        return np.asarray(image, dtype=bool)
    a, b = mask(physical), mask(fitted)
    return {"lost": int((a & ~b).sum()), "added": int((b & ~a).sum()),
            "overlap": int((a & b).sum()), "scale": scale}


def canonical_cycle(points):
    """Choose the same closed traversal under cyclic shifts and reversal."""
    tuples = [tuple(point) for point in points]
    if len(tuples) > 1 and tuples[0] == tuples[-1]:
        tuples.pop()
    if not tuples:
        return np.empty((0, 2))
    options = []
    for direction in (tuples, list(reversed(tuples))):
        start = min(range(len(direction)), key=lambda i: (
            direction[i], direction[(i + 1) % len(direction)],
            direction[(i + 2) % len(direction)]))
        options.append(tuple(direction[start:] + direction[:start]))
    cycle = min(options)
    return np.asarray([*cycle, cycle[0]], dtype=float)


def audit_cycles(root):
    cases = {mode: load_cases(root, mode) for mode in MODES}
    original = cases[MODES[0]]
    mismatches, above_block = [], 0
    for case, contours in original.items():
        for index, contour in enumerate(contours):
            expected = canonical_cycle(contour["smooth"]["points"])
            if len(expected) < 2:
                continue
            reference, _ = canonical_samples(expected, 24)
            above_block += len(reference) > 100
            for mode in MODES[1:]:
                observed = canonical_cycle(cases[mode][case][index]["smooth"]["points"])
                sample, _ = canonical_samples(observed, 24)
                if len(sample) != len(reference) or not np.allclose(sample, reference, atol=1e-7, rtol=0):
                    mismatches.append([*case, index, mode, len(reference), len(sample)])
    return {"contours": sum(map(len, original.values())), "representations": len(MODES),
            "mismatches": mismatches, "inputs_above_100_at_density_24": above_block}


def run(root, probe):
    records = load_records(root)
    jobs, metadata = {}, {}
    input_mismatch = []
    for record in records:
        base = np.asarray(record["points"], dtype=float)
        choices = variants(base)
        for density in (8, 24, 64):
            for variant in ("original", "all_edges_midpoint", "nonuniform_insert",
                            "bend_neighbours_dense"):
                if variant not in choices:
                    continue
                points, exact = choices[variant]
                if not exact:
                    continue
                for direction in ("forward", "reverse"):
                    directed = points if direction == "forward" else points[::-1]
                    canonical, events = canonical_samples(directed, density)
                    name = f'{record["id"]}::{variant}::{density}::{direction}'
                    jobs[name] = canonical
                    metadata[name] = (record, variant, density, direction, directed, events)
            base_name = f'{record["id"]}::original::{density}::forward'
            for variant in ("all_edges_midpoint", "nonuniform_insert", "bend_neighbours_dense"):
                other = f'{record["id"]}::{variant}::{density}::forward'
                if other in jobs:
                    a, b = jobs[base_name], jobs[other]
                    difference = float(np.max(np.linalg.norm(a - b, axis=1))) if len(a) == len(b) else None
                    if difference is None or difference > 1e-7:
                        input_mismatch.append({"id": record["id"], "variant": variant,
                                               "density": density, "difference": difference,
                                               "counts": [len(a), len(b)]})
    # No mandatory bend event: diagnostic counterexample, not a proposed rule.
    for record in records:
        if record["family"] != "seam-resegmented":
            continue
        for density in (8, 24, 64):
            points = np.asarray(record["points"], dtype=float)
            canonical, events = canonical_samples(points, density, False)
            name = f'{record["id"]}::no-event::{density}::forward'
            jobs[name] = canonical
            metadata[name] = (record, "no-event", density, "forward", points, events)

    # Isolate the flo_curves block boundary using one fixed physical polyline.
    block_source = next(r for r in records if r["id"] == "seam-192-phase0.5:candidate:s0")
    block_points = np.asarray(block_source["points"], dtype=float)
    for count in (98, 99, 100, 101, 102):
        for direction in ("forward", "reverse"):
            points = block_points if direction == "forward" else block_points[::-1]
            resampled, _ = canonical_samples(points, count, False)
            name = f'block::{count}::{direction}'
            jobs[name] = resampled

    fitted = refit_all(probe, jobs)
    rows = []
    for name, (record, variant, density, direction, physical, events) in metadata.items():
        fit = fitted[name]
        # Measure against the same physical polyline, never against the added samples.
        consumed = metric(fit["controls"], physical, 256)
        complete = metric_path(fit["curves"], physical, 256)
        row = {"id": record["id"], "case": record["case"], "family": record["family"],
               "variant": variant, "density": density, "direction": direction,
               "input_count": len(jobs[name]), "event_count": len(events),
               "returned_curves": fit["returned_curves"],
               "consumed_max": consumed["bidirectional_max"],
               "complete_max": complete["bidirectional_max"],
               "first_handle": consumed["start_handle_length"],
               "controls": fit["controls"].tolist()}
        if ((record["family"] == "seam-resegmented" and density == 8) or
                (record["case"].startswith("triple-junction") and density == 24)):
            row["raster_centerline"] = raster_error([fit["controls"]], physical)
            row["baseline_raster_centerline"] = raster_error(
                [np.asarray(record["raw_controls"], dtype=float)], physical)
        rows.append(row)
    by_key = {(r["id"], r["density"], r["direction"], r["variant"]): r for r in rows}
    exact_deltas, reverse_deltas = [], []
    for row in rows:
        if row["variant"] in ("all_edges_midpoint", "nonuniform_insert", "bend_neighbours_dense"):
            base = by_key[row["id"], row["density"], row["direction"], "original"]
            exact_deltas.append(abs(row["consumed_max"] - base["consumed_max"]))
        if row["variant"] == "original" and row["direction"] == "forward":
            other = by_key[row["id"], row["density"], "reverse", "original"]
            reverse_deltas.append(abs(row["consumed_max"] - other["consumed_max"]))
    block = []
    for count in (98, 99, 100, 101, 102):
        for direction in ("forward", "reverse"):
            name = f'block::{count}::{direction}'
            fit = fitted[name]
            physical = block_points if direction == "forward" else block_points[::-1]
            block.append({"count": count, "direction": direction,
                          "returned_curves": fit["returned_curves"],
                          "last_returned_endpoint_gap": float(np.linalg.norm(
                              fit["curves"][-1][-1] - physical[-1])),
                          "consumed_max": metric(fit["controls"], physical)["bidirectional_max"],
                          "complete_max": metric_path(fit["curves"], physical)["bidirectional_max"],
                          "controls": fit["controls"].tolist(),
                          "raster_centerline": raster_error([fit["controls"]], physical)})
    by_case = defaultdict(list)
    for row in rows:
        by_case[row["case"]].append(row)
    return {"records": len(records), "jobs": len(jobs), "input_mismatches": input_mismatch,
            "closed_contour_audit": audit_cycles(root),
            "max_exact_refit_delta": max(exact_deltas),
            "exact_refit_deltas_over_0_01": sum(d > .01 for d in exact_deltas),
            "max_reverse_error_delta": max(reverse_deltas),
            "canonical_rows": rows, "block_boundary": block,
            "cases": {key: len(value) for key, value in by_case.items()},
            "method": "Arc-length grid with every non-collinear physical vertex kept; exact collinear inserts removed at 1e-9 px. Raw flo_curves tolerance 10, no retract_handles. Centerline raster is local proxy, not filled SVG."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--probe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.root, args.probe)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items()
                      if key not in ("canonical_rows", "block_boundary", "cases")}, indent=2))
