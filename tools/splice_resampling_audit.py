"""Experimental fit audit on physically matched, differently sampled subarcs.

No cut selector or production path is modified. Exact variants only insert or
remove collinear points; approximate thinning is reported separately.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import subprocess

import numpy as np

from tools.splice_local_event_audit import fit_to_polyline_ratio
from tools.circular_splice_audit import MODES, load_cases


def length_data(points):
    edges = np.diff(points, axis=0)
    lengths = np.linalg.norm(edges, axis=1)
    return np.r_[0.0, np.cumsum(lengths)], lengths


def sample_polyline(points, count):
    arc, _ = length_data(points)
    if arc[-1] == 0:
        return np.repeat(points[:1], count + 1, axis=0)
    s = np.linspace(0, arc[-1], count + 1)
    return np.column_stack((np.interp(s, arc, points[:, 0]),
                            np.interp(s, arc, points[:, 1])))


def cubic(controls, t):
    t = t[:, None]
    return ((1 - t) ** 3 * controls[0] + 3 * (1 - t) ** 2 * t * controls[1] +
            3 * (1 - t) * t ** 2 * controls[2] + t ** 3 * controls[3])


def sample_curve(controls, count):
    dense = cubic(controls, np.linspace(0, 1, max(1024, 4 * count) + 1))
    return sample_polyline(dense, count)


def distances_to_polyline(samples, polyline):
    """Distance and physical normalized arc position of nearest projection."""
    arc, lengths = length_data(polyline)
    edges = np.diff(polyline, axis=0)
    if not len(edges) or arc[-1] == 0:
        return np.linalg.norm(samples - polyline[0], axis=1), np.zeros(len(samples))
    distances, positions = [], []
    for block in np.array_split(samples, max(1, math.ceil(len(samples) / 128))):
        offset = block[:, None, :] - polyline[None, :-1, :]
        denom = np.maximum(lengths ** 2, np.finfo(float).tiny)
        fraction = np.clip(np.einsum("ijk,jk->ij", offset, edges) / denom, 0, 1)
        residual = offset - fraction[:, :, None] * edges[None, :, :]
        squared = np.einsum("ijk,ijk->ij", residual, residual)
        nearest = squared.argmin(axis=1)
        rows = np.arange(len(block))
        distances.extend(np.sqrt(squared[rows, nearest]).tolist())
        positions.extend(((arc[nearest] + fraction[rows, nearest] * lengths[nearest]) /
                          arc[-1]).tolist())
    return np.asarray(distances), np.asarray(positions)


def metric(controls, points, count=256):
    return metric_path([controls], points, count)


def metric_path(curves, points, count=256):
    dense = np.vstack([sample_curve(curve, max(256, count))[:-1]
                       for curve in curves] + [sample_curve(curves[-1], max(256, count))[-1:]])
    curve = sample_polyline(dense, count)
    input_samples = sample_polyline(points, count)
    forward, physical_s = distances_to_polyline(curve, points)
    backward, _ = distances_to_polyline(input_samples, curve)
    max_index = int(forward.argmax())
    arc, lengths = length_data(points)
    start_handle = curves[0][1] - curves[0][0]
    end_handle = curves[-1][3] - curves[-1][2]
    start_edge = points[1] - points[0]
    end_edge = points[-1] - points[-2]
    def tangent_error(left, right):
        return math.atan2(float(np.linalg.det(np.stack((left, right)))),
                          float(np.dot(left, right)))
    return {"curve_to_input_max": float(forward.max()),
            "curve_to_input_rms": float(np.sqrt(np.mean(forward ** 2))),
            "input_to_curve_max": float(backward.max()),
            "input_to_curve_rms": float(np.sqrt(np.mean(backward ** 2))),
            "bidirectional_max": float(max(forward.max(), backward.max())),
            "max_error_physical_s": float(physical_s[max_index]),
            "arc_length": float(arc[-1]),
            "min_edge": float(lengths.min()),
            "max_over_min_edge": float(forward.max() / lengths.min()),
            "max_over_arc": float(forward.max() / arc[-1]),
            "start_handle_length": float(np.linalg.norm(start_handle)),
            "end_handle_length": float(np.linalg.norm(end_handle)),
            "start_tangent_error_rad": tangent_error(start_handle, start_edge),
            "end_tangent_error_rad": tangent_error(end_handle, end_edge),
            "total_input_turn_rad": float(sum(turn_at(points, i)
                                               for i in range(1, len(points) - 1)))}


def physical_gap(a, b, count=512):
    left = sample_polyline(a, count)
    right = sample_polyline(b, count)
    ab, _ = distances_to_polyline(left, b)
    ba, _ = distances_to_polyline(right, a)
    return float(max(ab.max(), ba.max()))


def subdivide(points, fractions):
    output = [points[0]]
    for i, (a, b) in enumerate(zip(points, points[1:])):
        output.extend(a + t * (b - a) for t in fractions.get(i, ()))
        output.append(b)
    return np.asarray(output)


def turn_at(points, i):
    a, b = points[i] - points[i - 1], points[i + 1] - points[i]
    return math.atan2(float(np.linalg.det(np.stack((a, b)))), float(np.dot(a, b)))


def event(points):
    if len(points) < 3:
        return None
    turns = [turn_at(points, i) for i in range(1, len(points) - 1)]
    index = 1 + int(np.argmax(np.abs(turns)))
    arc, _ = length_data(points)
    return {"point": points[index].tolist(), "physical_s": float(arc[index] / arc[-1]),
            "turn": turns[index - 1], "total_turn": float(sum(turns))}


def circular_arc_signature(points):
    """Physical coordinate and s on a geometry-canonical closed cycle."""
    tuples = [tuple(p) for p in points]
    if len(tuples) < 2:
        return Counter((point, None) for point in tuples)
    candidates = []
    for oriented in (tuples, list(reversed(tuples))):
        n = len(oriented)
        start = min(range(n), key=lambda i: (oriented[i], oriented[(i + 1) % n],
                                             oriented[(i + 2) % n]))
        candidates.append(tuple(oriented[start:] + oriented[:start]))
    cycle = min(candidates)
    closed = np.asarray([*cycle, cycle[0]], dtype=float)
    arc, _ = length_data(closed)
    if arc[-1] == 0:
        return Counter((point, None) for point in cycle)
    return Counter((point, round(float(arc[i] / arc[-1]), 8))
                   for i, point in enumerate(cycle))


def audit_circular_arc(root):
    data = {mode: load_cases(root, mode) for mode in MODES}
    original = data[MODES[0]]
    mismatches = []
    for case, contours in original.items():
        for index, contour in enumerate(contours):
            reference = circular_arc_signature(contour["smooth"]["points"])
            for mode in MODES[1:]:
                observed = circular_arc_signature(
                    data[mode][case][index]["smooth"]["points"])
                if observed != reference:
                    mismatches.append([*case, index, mode])
    return {"contours": sum(map(len, original.values())),
            "representations": len(MODES), "mismatches": mismatches}


def variants(points):
    n = len(points)
    _, lengths = length_data(points)
    choices = {"original": (points, True),
               "all_edges_midpoint": (subdivide(points, {i: (.5,) for i in range(n-1)}), True),
               "nonuniform_insert": (subdivide(points, {i: (.2, .55) for i in range(0, n-1, 2)}), True),
               "longest_edge_dense": (subdivide(points, {int(lengths.argmax()): (.2, .4, .6, .8)}), True)}
    if n >= 3:
        peak = 1 + int(np.argmax([abs(turn_at(points, i)) for i in range(1, n - 1)]))
        choices["bend_neighbours_dense"] = (subdivide(points, {peak - 1: (.25, .5, .75),
                                                                 peak: (.25, .5, .75)}), True)
    sparse = [points[0]]
    for i in range(1, n - 1):
        a, b = sparse[-1], points[i + 1]
        candidate = points[i]
        edge = b - a
        along = float(np.dot(candidate - a, edge) / max(np.dot(edge, edge), 1e-30))
        distance = float(np.linalg.norm(candidate - (a + np.clip(along, 0, 1) * edge)))
        if distance > 1e-9:
            sparse.append(candidate)
    sparse.append(points[-1])
    if len(sparse) < n:
        choices["collinear_removed"] = (np.asarray(sparse), True)
    if n >= 5:
        choices["alternating_removed_approx"] = (np.asarray([points[0], *points[2:-1:2], points[-1]]), False)
    return choices


def load_records(root):
    source = root / "junction-representation-decisions-forward-zero"
    cases = json.loads((source / "report.json").read_text(encoding="utf-8"))["rows"]
    by_case = defaultdict(list)
    for case in cases:
        trace = source / case["family"] / case["case"] / "curvature-back.jsonl"
        contour = -1
        segment = 0
        with trace.open(encoding="utf-8") as lines:
            for line in lines:
                if line.startswith('{"event":"fit_polygon"'):
                    contour += 1
                    segment = 0
                elif line.startswith('{"event":"fit_segment"'):
                    entry = json.loads(line)
                    points = entry["points"]
                    if len(points) >= 3:
                        measured = fit_to_polyline_ratio(entry)
                        if measured is not None:
                            by_case[case["case"]].append({
                                "id": f'{case["case"]}:c{contour}:s{segment}',
                                "case": case["case"], "family": case["family"],
                                "contour": contour, "segment": segment,
                                "points": points, "raw_controls": entry["raw_controls"],
                                "prior_ratio": measured[0]})
                    segment += 1
    selected = []
    desired = ("thin-neck", "triple-junction", "Mickey_Mouse", "arcs-192-phase0.5",
               "curved-stroke-192-phase0.5", "vaca", "Cubo mágico",
               "Logo Perflex", "small-regions-clean")
    for case, items in by_case.items():
        if not any(case == name or (name in ("thin-neck", "triple-junction") and
                                    case.startswith(name)) for name in desired):
            continue
        ranked = sorted(items, key=lambda row: row["prior_ratio"], reverse=True)
        selected.extend(ranked[:1])
        long_curves = [row for row in ranked if len(row["points"]) >= 8]
        if case in ("Mickey_Mouse", "vaca", "Cubo mágico", "Logo Perflex") and long_curves:
            selected.append(long_curves[len(long_curves) // 2])
    seam_report = json.loads((root / "seam-splice-quality-core" / "report.json").read_text(encoding="utf-8"))
    for row in seam_report["rows"]:
        if row["mode"] != "max-turn":
            continue
        for index in row["segments_spanning_removed_cuts"]:
            segment = row["segments"][index]
            selected.append({"id": f'{row["case"]}:candidate:s{index}',
                             "case": row["case"], "family": "seam-resegmented",
                             "contour": row["critical_contour"], "segment": index,
                             "points": segment["sample_points"],
                             "raw_controls": segment["raw_controls"],
                             "prior_ratio": segment["fit_to_input_max"] /
                                            min(math.dist(a, b) for a, b in zip(
                                                segment["sample_points"], segment["sample_points"][1:]))})
    return list({row["id"]: row for row in selected}.values())


def canonical_quality_survey(root):
    """Compare raw fit/physical arc without cherry-picking control cases."""
    source = root / "junction-representation-decisions-forward-zero"
    cases = json.loads((source / "report.json").read_text(encoding="utf-8"))["rows"]
    ratios = []
    for case in cases:
        trace = source / case["family"] / case["case"] / "curvature-back.jsonl"
        with trace.open(encoding="utf-8") as lines:
            for line in lines:
                if not line.startswith('{"event":"fit_segment"'):
                    continue
                entry = json.loads(line)
                measured = fit_to_polyline_ratio(
                    {"points": entry["points"], "controls": entry["raw_controls"]})
                if measured is None:
                    continue
                arc = float(np.linalg.norm(np.diff(np.asarray(entry["points"], dtype=float),
                                                   axis=0), axis=1).sum())
                if arc:
                    ratios.append((measured[1] / arc, case["case"], len(entry["points"])))
    return {"segments": len(ratios),
            "max_raw_curve_to_input_over_arc": max(ratio for ratio, _, _ in ratios),
            "largest": [{"ratio": ratio, "case": case, "samples": count}
                        for ratio, case, count in sorted(ratios, reverse=True)[:10]]}


def refit_all(probe, jobs):
    lines = []
    for name, points in jobs.items():
        numbers = ";".join(f"{x:.17g},{y:.17g}" for x, y in points)
        lines.append(f"{name}|{numbers}")
    result = subprocess.run([str(probe)], input="\n".join(lines) + "\n",
                            text=True, encoding="utf-8", capture_output=True, check=True)
    fitted = {}
    for line in result.stdout.splitlines():
        name, count, values = line.split("|")
        curves = [np.asarray([[float(value) for value in pair.split(",")]
                              for pair in item.split(";")]) for item in values.split("/")]
        if len(curves) != int(count):
            raise RuntimeError((name, count, len(curves)))
        # visioncortex consumes only the first returned curve's handles but
        # keeps the *whole* input subarc's endpoints when more than one curve
        # is returned. Preserve that behavior as a separate diagnostic.
        whole = jobs[name]
        consumed = np.asarray([whole[0], curves[0][1], curves[0][2], whole[-1]])
        fitted[name] = {"returned_curves": int(count), "curves": curves,
                        "controls": consumed}
    if set(fitted) != set(jobs):
        raise RuntimeError("fit probe did not return every requested segment")
    return fitted


def run(root, probe):
    records = load_records(root)
    arc_audit = audit_circular_arc(root)
    canonical_quality = canonical_quality_survey(root)
    jobs, metadata = {}, {}
    for record in records:
        base = np.asarray(record["points"], dtype=float)
        for label, (points, exact) in variants(base).items():
            for direction, ordered in (("forward", points), ("reverse", points[::-1].copy())):
                name = f'{record["id"]}::{label}::{direction}'
                jobs[name] = ordered
                metadata[name] = (record, label, direction, exact)
    fitted = refit_all(probe, jobs)
    results = []
    for name, points in jobs.items():
        record, label, direction, exact = metadata[name]
        base = np.asarray(record["points"], dtype=float)
        original_controls = np.asarray(record["raw_controls"], dtype=float)
        if direction == "reverse":
            original_controls = original_controls[::-1]
        controls = fitted[name]["controls"]
        measured = metric(controls, points)
        full_fit = metric_path(fitted[name]["curves"], points)
        fixed = metric(original_controls, points)
        geometry_change = physical_gap(base, points)
        if exact and geometry_change > 1e-8:
            raise AssertionError((name, geometry_change))
        relative_event = event(points)
        if relative_event and direction == "reverse":
            relative_event["physical_s"] = 1 - relative_event["physical_s"]
        results.append({"id": record["id"], "case": record["case"],
                        "family": record["family"], "variant": label,
                        "direction": direction, "exact_polyline": exact,
                        "samples": len(points), "geometry_change": geometry_change,
                        "physical_start": base[0].tolist(), "physical_end": base[-1].tolist(),
                        "event": relative_event, "raw_fit": measured,
                        "complete_fit": full_fit,
                        "fixed_curve": fixed,
                        "returned_curves": fitted[name]["returned_curves"],
                        "controls": controls.tolist(),
                        "all_curves": [curve.tolist() for curve in fitted[name]["curves"]]})
    baseline = {(r["id"], r["direction"]): r for r in results if r["variant"] == "original"}
    for row in results:
        reference = baseline[(row["id"], row["direction"])]
        row["change_raw_max"] = row["raw_fit"]["bidirectional_max"] - reference["raw_fit"]["bidirectional_max"]
        row["change_fixed_max"] = row["fixed_curve"]["bidirectional_max"] - reference["fixed_curve"]["bidirectional_max"]
        row["change_min_edge_ratio"] = row["raw_fit"]["max_over_min_edge"] - reference["raw_fit"]["max_over_min_edge"]
    convergence = []
    for record in records:
        points = np.asarray(record["points"], dtype=float)
        controls = fitted[f'{record["id"]}::original::forward']["controls"]
        levels = {count: metric(controls, points, count) for count in (128, 256, 512, 1024)}
        convergence.append({"id": record["id"], "max_by_resolution": {
            str(n): levels[n]["bidirectional_max"] for n in levels},
            "rms_by_resolution": {str(n): levels[n]["curve_to_input_rms"] for n in levels}})
    raw_match = []
    for record in records:
        actual = fitted[f'{record["id"]}::original::forward']["controls"]
        expected = np.asarray(record["raw_controls"])
        raw_match.append(float(np.linalg.norm(actual - expected, axis=1).max()))
    exact_rows = [r for r in results if r["exact_polyline"]]
    baseline = {(r["id"], r["direction"]): r for r in results if r["variant"] == "original"}
    perturbed = [r for r in exact_rows if r["variant"] != "original"]
    fixed_deltas = [abs(r["change_fixed_max"]) for r in perturbed]
    raw_deltas = [abs(r["change_raw_max"]) for r in perturbed]
    event_moves = [r for r in perturbed if r["event"]["point"] !=
                   baseline[(r["id"], r["direction"])]["event"]["point"]]
    event_s_delta = [abs(r["event"]["physical_s"] -
                         baseline[(r["id"], r["direction"])]["event"]["physical_s"])
                     for r in perturbed]
    multi = [r for r in perturbed if r["returned_curves"] > 1]
    max_convergence = max(abs(row["max_by_resolution"]["1024"] -
                              row["max_by_resolution"]["512"]) for row in convergence)
    rms_convergence = max(abs(row["rms_by_resolution"]["1024"] -
                              row["rms_by_resolution"]["512"]) for row in convergence)
    report = {"records": len(records), "variants": len(results),
              "exact_variants": len(exact_rows),
              "max_raw_baseline_control_disagreement": max(raw_match),
              "max_exact_physical_polyline_change": max(r["geometry_change"] for r in exact_rows),
              "circular_arc_audit": arc_audit,
              "canonical_quality_survey": canonical_quality,
              "exact_perturbations": len(perturbed),
              "fixed_curve_max_delta": max(fixed_deltas),
              "refit_max_delta": max(raw_deltas),
              "refit_delta_gt_1px": sum(delta > 1 for delta in raw_deltas),
              "multi_curve_perturbations": len(multi),
              "multi_curve_cases": sorted({r["case"] for r in multi}),
              "event_point_moves": len(event_moves),
              "event_s_max_delta": max(event_s_delta),
              "convergence_max_delta_512_1024": max_convergence,
              "convergence_rms_delta_512_1024": rms_convergence,
              "rows": results, "convergence": convergence,
              "method": "Raw flo_curves fit at tolerance 10.0, no retract_handles; cubic and polyline sampled by physical arc length. Exact variants insert/remove only collinear points. Approximate thinning analyzed separately."}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--probe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.root, args.probe)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "rows" and key != "convergence"}, indent=2))
