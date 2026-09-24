"""Experimental event ablation and finite fit-input budget; no production hooks."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
import math
from pathlib import Path

import numpy as np

from tools.splice_canonical_sampling_audit import canonical_cycle, geometric_vertices, raster_error
from tools.splice_resampling_audit import (length_data, load_records, metric, metric_path,
                                           refit_all, turn_at, variants)
from tools.circular_splice_audit import MODES, load_cases
from tools.splice_direction_audit import curve_locus_distance


BUDGETS = (0, 8, 24, 48, 80)  # 0 = events only; 80 leaves 20 before the block boundary.
CLASSES = ("all", "none", "turn_peaks", "sign_changes", "peaks_plus_sign",
           "edge_ratio_peak", "contact_exact")


def trace_catalog(root):
    source = root / "junction-representation-decisions-forward-zero"
    cases = json.loads((source / "report.json").read_text(encoding="utf-8"))["rows"]
    catalog, contours, counts = {}, {}, Counter()
    for case in cases:
        path = source / case["family"] / case["case"] / "curvature-back.jsonl"
        contour, segment, candidates, polygons = -1, 0, [], []
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                if line.startswith('{"event":"fit_polygon"'):
                    contour += 1
                    segment = 0
                    polygons.append(np.asarray(json.loads(line)["points"], dtype=float))
                elif line.startswith('{"event":"fit_segment"'):
                    item = json.loads(line)
                    points = np.asarray(item["points"], dtype=float)
                    counts[len(points)] += 1
                    if len(points) >= 3 and len(points) <= 500:
                        arc, _ = length_data(points)
                        turns = sum(abs(turn_at(points, i)) for i in range(1, len(points)-1))
                        candidates.append({"id": f'{case["case"]}:c{contour}:s{segment}',
                                           "case": case["case"], "family": case["family"],
                                           "contour": contour, "segment": segment,
                                           "points": points.tolist(),
                                           "raw_controls": item["raw_controls"],
                                           "arc": float(arc[-1]), "total_abs_turn": turns})
                    segment += 1
        catalog[case["case"]] = candidates
        contours[case["case"]] = polygons
    return catalog, contours, counts


def select_records(root, catalog):
    selected = {record["id"]: record for record in load_records(root)}
    for case, rows in catalog.items():
        if not rows:
            continue
        # Deterministic, not chosen by eventual ablation performance.
        for key in (lambda r: (r["total_abs_turn"], r["arc"]),
                    lambda r: (len(r["points"]), r["arc"])):
            record = max(rows, key=key)
            selected.setdefault(record["id"], record)
    return list(selected.values())


def distance_to_other_contours(point, contours, own):
    best = float("inf")
    for index, contour in enumerate(contours):
        if index == own or len(contour) < 2:
            continue
        start, end = contour[:-1], contour[1:]
        edge = end - start
        denom = np.einsum("ij,ij->i", edge, edge)
        t = np.clip(np.einsum("ij,ij->i", point - start, edge) /
                    np.maximum(denom, 1e-30), 0, 1)
        closest = start + t[:, None] * edge
        best = min(best, float(np.linalg.norm(closest - point, axis=1).min()))
    return best


def describe_events(points, contours=(), own=-1):
    arc, lengths = length_data(points)
    turns = np.asarray([turn_at(points, i) for i in range(1, len(points)-1)])
    descriptions = []
    for i, turn in enumerate(turns, 1):
        prior = turns[i-2] if i >= 2 else 0.0
        following = turns[i] if i < len(turns) else 0.0
        near = distance_to_other_contours(points[i], contours, own) if contours else float("inf")
        descriptions.append({"index": i, "point": points[i].tolist(),
                             "s": float(arc[i] / arc[-1]) if arc[-1] else 0.0,
                             "turn": float(turn), "abs_turn": abs(float(turn)),
                             "prior_turn": float(prior), "next_turn": float(following),
                             "sign_change": bool(prior * turn < 0 or turn * following < 0),
                             "turn_peak": bool(abs(turn) >= max(abs(prior), abs(following))),
                             "edge_before": float(lengths[i-1]),
                             "edge_after": float(lengths[i]),
                             "edge_ratio": float(max(lengths[i-1], lengths[i]) /
                                                 max(min(lengths[i-1], lengths[i]), 1e-30)),
                             "gap_prev_event": float(lengths[i-1]),
                             "gap_next_event": float(lengths[i]),
                             "other_contour_distance": near if math.isfinite(near) else None,
                             "contact_exact": bool(near <= 1e-6)})
    return descriptions


def event_set(descriptions, category):
    if category == "all":
        return [item["index"] for item in descriptions]
    if category == "none":
        return []
    if category == "turn_peaks":
        return [item["index"] for item in descriptions if item["turn_peak"]]
    if category == "sign_changes":
        return [item["index"] for item in descriptions if item["sign_change"]]
    if category == "peaks_plus_sign":
        return [item["index"] for item in descriptions
                if item["turn_peak"] or item["sign_change"]]
    if category == "edge_ratio_peak":
        maximum = max((item["edge_ratio"] for item in descriptions), default=0)
        return [item["index"] for item in descriptions if item["edge_ratio"] == maximum]
    if category == "contact_exact":
        return [item["index"] for item in descriptions if item["contact_exact"]]
    raise ValueError(category)


def budget_samples(points, selected, budget):
    """Mandatory physical events first, then split the longest remaining arc gap."""
    skeleton = geometric_vertices(points)
    # Fix tie-breaking in a physical orientation; native reverse remains a fit test.
    flipped = tuple(skeleton[-1]) < tuple(skeleton[0])
    if flipped:
        skeleton = skeleton[::-1].copy()
        selected = [len(skeleton)-1-i for i in selected]
    arc, _ = length_data(skeleton)
    mandatory = sorted(set([0, len(skeleton)-1, *selected]))
    positions = [float(arc[i]) for i in mandatory]
    if budget == 0:
        budget = len(positions)
    if len(positions) > budget:
        return None, {"mandatory": len(positions), "infeasible": True}
    while len(positions) < budget:
        gaps = np.diff(positions)
        if not len(gaps) or gaps.max() <= 1e-12:
            break
        index = int(np.argmax(gaps))
        positions.insert(index+1, (positions[index] + positions[index+1]) / 2)
    sample = np.column_stack((np.interp(positions, arc, skeleton[:, 0]),
                              np.interp(positions, arc, skeleton[:, 1])))
    if flipped:
        sample = sample[::-1].copy()
    return sample, {"mandatory": len(mandatory), "infeasible": False,
                    "max_gap": float(np.diff(positions).max()) if len(positions) > 1 else 0.0}


def adaptive_pilot(records, probe, ceiling=24):
    """Ablate forced filling: add longest-edge midpoint only if fit improves."""
    active, physical, history, skipped = {}, {}, {}, []
    visual_ids = {record["id"] for record in records
                  if record["family"] == "seam-resegmented" or
                  record["case"].startswith("triple-junction")}
    for record in records:
        points = geometric_vertices(np.asarray(record["points"], dtype=float))
        if len(points) > ceiling:
            skipped.append([record["id"], len(points)])
            continue
        active[record["id"]] = points
        physical[record["id"]] = points
    fitted = refit_all(probe, active)
    for name, points in active.items():
        error = metric(fitted[name]["controls"], physical[name])["bidirectional_max"]
        history[name] = {"start_count": len(points), "start_error": error,
                         "error": error, "start_controls": fitted[name]["controls"].tolist(),
                         "steps": []}
        if name in visual_ids:
            history[name]["start_raster_centerline"] = raster_error(
                [fitted[name]["controls"]], physical[name])
    running = set(active)
    while running:
        proposals = {}
        for name in running:
            points = active[name]
            if len(points) >= ceiling:
                continue
            _, lengths = length_data(points)
            index = int(lengths.argmax())
            middle = (points[index] + points[index+1]) / 2
            proposals[name] = np.insert(points, index+1, middle, axis=0)
        if not proposals:
            break
        candidate_fits = refit_all(probe, proposals)
        next_running = set()
        for name, sample in proposals.items():
            candidate_error = metric(candidate_fits[name]["controls"], physical[name])["bidirectional_max"]
            previous = history[name]["error"]
            accepted = candidate_error < previous - 1e-9
            history[name]["steps"].append({"count": len(sample), "error": candidate_error,
                                             "improvement": previous-candidate_error,
                                             "accepted": accepted,
                                             "controls": candidate_fits[name]["controls"].tolist()})
            if accepted:
                active[name] = sample
                history[name]["error"] = candidate_error
                next_running.add(name)
        running = next_running
    for name, sample in active.items():
        history[name]["final_count"] = len(sample)
        history[name]["final_error"] = history[name]["error"]
        history[name]["final_samples"] = sample.tolist()
    if active:
        forward = refit_all(probe, active)
        reverse = refit_all(probe, {name: sample[::-1].copy()
                                    for name, sample in active.items()})
        for name, sample in active.items():
            a, b = forward[name]["controls"], reverse[name]["controls"][::-1]
            history[name]["final_controls"] = a.tolist()
            if name in visual_ids:
                history[name]["final_raster_centerline"] = raster_error([a], physical[name])
            reverse_error = metric(reverse[name]["controls"], physical[name][::-1])["bidirectional_max"]
            history[name]["reverse_error_delta"] = abs(reverse_error-history[name]["final_error"])
            history[name]["reverse_control_delta"] = float(np.linalg.norm(a-b, axis=1).max())
            if history[name]["reverse_control_delta"] > 1e-8:
                history[name]["reverse_locus_delta"] = curve_locus_distance(a, b)
            else:
                history[name]["reverse_locus_delta"] = 0.0
    return {"ceiling": ceiling, "skipped_above_ceiling": skipped,
            "results": history,
            "method": "Preserve every physical vertex, propose one midpoint on longest current physical edge, accept only strict improvement of bidirectional curve-to-polyline error; stop at first non-improvement. Diagnostic, not a rule."}


def subset_pilot(root, records, probe):
    """Enumerate small local event subsets without a fill grid or selector."""
    _, contours, _ = trace_catalog(root)
    jobs, metadata = {}, {}
    for record in records:
        if record["family"] != "seam-resegmented" and not record["case"].startswith("triple-junction"):
            continue
        points = geometric_vertices(np.asarray(record["points"], dtype=float))
        own = record.get("contour", -1) if record["family"] != "seam-resegmented" else -1
        desc = describe_events(points, contours.get(record["case"], []), own)
        if len(desc) > 8:
            continue
        for count in range(len(desc)+1):
            for chosen in combinations([item["index"] for item in desc], count):
                sample, info = budget_samples(points, chosen, 0)
                name = f'{record["id"]}::{"-".join(map(str, chosen)) or "none"}'
                jobs[name] = sample
                metadata[name] = (record, chosen, desc, points)
    fitted = refit_all(probe, jobs)
    rows = []
    for name, (record, chosen, desc, points) in metadata.items():
        fit = fitted[name]
        measured = metric(fit["controls"], points)
        rows.append({"id": record["id"], "chosen_indices": chosen,
                     "count": len(jobs[name]), "contact_retained": all(
                         item["index"] in chosen for item in desc if item["contact_exact"]),
                     "error_max": measured["bidirectional_max"],
                     "controls": fit["controls"].tolist()})
    return {"jobs": len(jobs), "rows": rows,
            "method": "All subsets of up to eight interior physical vertices for seam and triple-junction subarcs, no fill points. Error and contact-preservation are reported separately; no acceptance threshold."}


def run(root, probe):
    catalog, contours, count_distribution = trace_catalog(root)
    records = select_records(root, catalog)
    jobs, metadata, descriptions_by_id, reference_geometry = {}, {}, {}, {}
    baseline = {}
    family_counts = Counter()
    for record in records:
        base = np.asarray(record["points"], dtype=float)
        skeleton = geometric_vertices(base)
        polygon_set = contours.get(record["case"], [])
        own = record.get("contour", -1) if record["family"] != "seam-resegmented" else -1
        desc = describe_events(skeleton, polygon_set, own)
        descriptions_by_id[record["id"]] = desc
        reference_geometry[record["id"]] = skeleton
        original_fit = metric(np.asarray(record["raw_controls"], dtype=float), skeleton)
        baseline[record["id"]] = {"input_count": len(base),
                                   "event_count": len(desc),
                                   "error_max": original_fit["bidirectional_max"],
                                   "arc_length": original_fit["arc_length"]}
        family_counts[record["family"]] += 1
        categories = list(CLASSES)
        # Remove each event independently only for the causal seam/junction comparison.
        if record["family"] == "seam-resegmented" or record["case"].startswith("triple-junction"):
            categories += [f'omit:{item["index"]}' for item in desc]
        for category in categories:
            selected = (event_set(desc, "all") if category.startswith("omit:")
                        else event_set(desc, category))
            if category.startswith("omit:"):
                selected.remove(int(category.split(":")[1]))
            for budget in BUDGETS:
                sample, details = budget_samples(skeleton, selected, budget)
                for direction in ("forward", "reverse"):
                    name = f'{record["id"]}::{category}::{budget}::{direction}'
                    metadata[name] = (record, category, budget, direction, details,
                                      [desc[i-1]["point"] for i in selected])
                    if sample is not None:
                        jobs[name] = sample if direction == "forward" else sample[::-1].copy()
    # Send one batch to the same isolated flo_curves probe as the previous audit.
    fitted = refit_all(probe, jobs)
    rows = []
    for name, (record, category, budget, direction, details, preserved) in metadata.items():
        row = {"id": record["id"], "case": record["case"], "family": record["family"],
               "category": category, "budget": budget, "direction": direction,
               "mandatory": details["mandatory"], "preserved": preserved,
               "infeasible": details["infeasible"]}
        if name in jobs:
            fit = fitted[name]
            physical = reference_geometry[record["id"]]
            if direction == "reverse":
                physical = physical[::-1].copy()
            measured = metric(fit["controls"], physical)
            row.update({"count": len(jobs[name]), "max_gap": details["max_gap"],
                        "returned_curves": fit["returned_curves"],
                        "error_max": measured["bidirectional_max"],
                        "error_over_arc": measured["bidirectional_max"] / measured["arc_length"],
                        "start_handle": measured["start_handle_length"],
                        "end_handle": measured["end_handle_length"],
                        "controls": fit["controls"].tolist()})
            if fit["returned_curves"] > 1:
                row["complete_error_max"] = metric_path(fit["curves"], physical)["bidirectional_max"]
            if (record["id"] in ("seam-192-phase0.5:candidate:s0",
                                 "triple-junction-384-phase0:c3:s10") and
                    budget in (8, 24) and direction == "forward"):
                row["raster_centerline"] = raster_error([fit["controls"]], physical)
        rows.append(row)
    by_key = {(r["id"], r["category"], r["budget"], r["direction"]): r for r in rows}
    reverse = []
    for row in rows:
        if row["direction"] == "forward" and "error_max" in row:
            other = by_key[row["id"], row["category"], row["budget"], "reverse"]
            forward_controls = np.asarray(row["controls"])
            reverse_controls = np.asarray(other["controls"])[::-1]
            reverse.append({"id": row["id"], "category": row["category"],
                            "budget": row["budget"],
                            "delta": abs(row["error_max"] - other["error_max"]),
                            "control_delta": float(np.linalg.norm(
                                forward_controls - reverse_controls, axis=1).max())})
    # Representation audit: exact insertions must recover the same skeleton,
    # event locations, and budgeted input, not merely the same event count.
    invariant_failures = []
    for record in records:
        base = np.asarray(record["points"], dtype=float)
        skeleton = geometric_vertices(base)
        for variant, (points, exact) in variants(base).items():
            if not exact:
                continue
            candidate = geometric_vertices(points)
            if len(candidate) != len(skeleton) or not np.allclose(candidate, skeleton, atol=1e-8, rtol=0):
                invariant_failures.append([record["id"], variant, "physical vertices"])
                continue
            for category in CLASSES[:-1]:  # contact is supplied by fixed contour context
                indices = event_set(descriptions_by_id[record["id"]], category)
                for budget in BUDGETS:
                    a, _ = budget_samples(skeleton, indices, budget)
                    b, _ = budget_samples(candidate, indices, budget)
                    if (a is None) != (b is None) or (a is not None and
                            (len(a) != len(b) or not np.allclose(a, b, atol=1e-8, rtol=0))):
                        invariant_failures.append([record["id"], variant, category, budget])
    # The already-used ten contour representations are checked for geometric
    # event positions (no fitting), with the same physical cycle anchor.
    case_sets = {mode: load_cases(root, mode) for mode in MODES}
    cycle_mismatch = []
    for case, originals in case_sets[MODES[0]].items():
        for index, original in enumerate(originals):
            reference_cycle = canonical_cycle(original["smooth"]["points"])
            if len(reference_cycle) < 3:
                continue
            reference_cycle = geometric_vertices(reference_cycle)
            expected = describe_events(reference_cycle)
            for mode in MODES[1:]:
                candidate = geometric_vertices(canonical_cycle(
                    case_sets[mode][case][index]["smooth"]["points"]))
                observed = describe_events(candidate)
                if len(expected) != len(observed) or any(
                        math.dist(a["point"], b["point"]) > 1e-7 or
                        abs(a["s"] - b["s"]) > 1e-7 or
                        a["sign_change"] != b["sign_change"] or
                        a["turn_peak"] != b["turn_peak"]
                        for a, b in zip(expected, observed)):
                    cycle_mismatch.append([*case, index, mode])
    return {"records": len(records), "families": dict(family_counts), "cases": len(catalog),
            "jobs": len(jobs), "budgets": BUDGETS, "classes": CLASSES,
            "input_count_distribution": dict(sorted(count_distribution.items())),
            "original_segments_ge_90": sum(v for n, v in count_distribution.items() if n >= 90),
            "original_segments_ge_100": sum(v for n, v in count_distribution.items() if n >= 100),
            "exact_invariance_failures": invariant_failures,
            "cycle_event_mismatches": cycle_mismatch,
            "reverse_max_error_delta": max((r["delta"] for r in reverse), default=None),
            "reverse_max_control_delta": max((r["control_delta"] for r in reverse), default=None),
            "reverse_deltas": reverse,
            "original_baseline": baseline,
            "adaptive_density_pilot": adaptive_pilot(records, probe),
            "events": descriptions_by_id, "rows": rows,
            "method": "Physical skeleton removes collinear inserts at 1e-9 px; mandatory event classes are rank/sign/contact diagnostics, not promoted rules. Budget 0 keeps only selected events; 8/24/48/80 fill longest physical gaps, with 20-sample margin to 100. Raw flo_curves tolerance 10, no retract_handles."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--probe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pilot-only", action="store_true")
    parser.add_argument("--subset-only", action="store_true")
    parser.add_argument("--pilot-ceiling", type=int, default=80)
    args = parser.parse_args()
    if args.pilot_only or args.subset_only:
        catalog, _, _ = trace_catalog(args.root)
        records = select_records(args.root, catalog)
        report = (adaptive_pilot(records, args.probe, args.pilot_ceiling)
                  if args.pilot_only else subset_pilot(args.root, records, args.probe))
    else:
        report = run(args.root, args.probe)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items()
                      if key not in ("rows", "events", "reverse_deltas", "original_baseline",
                                     "adaptive_density_pilot", "results",
                                     "input_count_distribution")}, indent=2))
