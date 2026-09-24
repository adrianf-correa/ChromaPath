"""Read-only audit of circular local events and fit scale in saved probe traces.

This does not select cuts or change the experimental/production backend.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path

import numpy as np

from tools.circular_splice_audit import MODES, load_cases, turns


def local_signature(points):
    """Multiset indexed by physical position, independent of path phase/direction.

    Non-finite turns are represented by None: NaN cannot compare equal to itself.
    Rounding is only for comparison of the same saved coordinates, not for cuts.
    """
    n = len(points)
    if not n:
        return Counter()
    angles = turns(points)
    result = Counter()
    for i, point in enumerate(points):
        left = math.dist(points[i - 1], point)
        right = math.dist(point, points[(i + 1) % n])
        angle = abs(angles[i])
        key = (tuple(point), round(angle, 8) if math.isfinite(angle) else None,
               round(min(left, right), 8), round(max(left, right), 8))
        result[key] += 1
    return result


def fit_to_polyline_ratio(event, samples=128):
    """Directed fitted-curve distance divided by shortest input edge."""
    points = np.asarray(event["points"], dtype=float)
    edges = points[1:] - points[:-1]
    lengths = np.linalg.norm(edges, axis=1)
    if len(points) < 3 or not len(lengths) or lengths.min() == 0:
        return None
    controls = np.asarray(event["controls"], dtype=float)
    t = np.linspace(0, 1, samples + 1)[:, None]
    curve = ((1 - t) ** 3 * controls[0] +
             3 * (1 - t) ** 2 * t * controls[1] +
             3 * (1 - t) * t ** 2 * controls[2] + t ** 3 * controls[3])
    offset = curve[:, None, :] - points[None, :-1, :]
    fractions = np.clip((offset * edges[None, :, :]).sum(axis=2) /
                        (lengths[None, :] ** 2), 0, 1)
    distances = np.linalg.norm(offset - fractions[:, :, None] * edges[None, :, :], axis=2)
    maximum = float(distances.min(axis=1).max())
    return maximum / float(lengths.min()), maximum


def run(root):
    representations = {mode: load_cases(root, mode) for mode in MODES}
    reference = representations[MODES[0]]
    mismatches = []
    scores = []
    degenerate = []
    for case, contours in reference.items():
        for index, contour in enumerate(contours):
            points = contour["smooth"]["points"]
            physical = local_signature(points)
            for mode in MODES[1:]:
                alternate = local_signature(
                    representations[mode][case][index]["smooth"]["points"])
                if physical != alternate:
                    mismatches.append([*case, index, mode])
            for (point, angle, shorter, longer), count in physical.items():
                if angle is None or shorter == 0:
                    degenerate.append([*case, index, point, count])
                else:
                    scores.extend([(angle * longer / shorter, case[1])] * count)

    source = root / "junction-representation-decisions-forward-zero"
    rows = json.loads((source / "report.json").read_text(encoding="utf-8"))["rows"]
    ratios = []
    for row in rows:
        trace = source / row["family"] / row["case"] / "curvature-back.jsonl"
        with trace.open(encoding="utf-8") as lines:
            for line in lines:
                if not line.startswith('{"event":"fit_segment"'):
                    continue
                event = json.loads(line)
                measured = fit_to_polyline_ratio(event)
                if measured is not None:
                    ratio, deviation = measured
                    ratios.append((ratio, deviation, len(event["points"]), row["case"]))
    seam = json.loads((root / "splice-triplet-survey-v2.json").read_text(encoding="utf-8"))
    seam_ratios = []
    for row in seam["candidate_segments_spanning_removed_cuts"]:
        seam_ratios.append({"case": row["case"],
                            "ratio": row["fit_to_input_max"] / min(row["edge_lengths"]),
                            "deviation": row["fit_to_input_max"]})
    return {
        "cases": len(reference),
        "contours": sum(map(len, reference.values())),
        "representations": len(MODES),
        "local_signature_mismatches": mismatches,
        "degenerate_vertices": degenerate,
        "finite_vertices": len(scores),
        "score_ge_40_observation_only": sum(score >= 40 for score, _ in scores),
        "cases_with_score_ge_40": sorted({case for score, case in scores if score >= 40}),
        "segments_with_at_least_three_samples": len(ratios),
        "ratio_gt_1": sum(ratio > 1 for ratio, *_ in ratios),
        "ratio_gt_5": sum(ratio > 5 for ratio, *_ in ratios),
        "largest_existing_ratios": [
            {"ratio": ratio, "deviation": deviation, "samples": count, "case": case}
            for ratio, deviation, count, case in sorted(ratios, reverse=True)[:12]],
        "three_sample_max_ratio": max(ratio for ratio, _, n, _ in ratios if n == 3),
        "removed_seam_cut_ratios": seam_ratios,
        "note": "Diagnostics only. Score 40 and ratio 1 are not production thresholds.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = run(args.root)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items()
                      if key not in ("cases_with_score_ge_40", "largest_existing_ratios",
                                     "removed_seam_cut_ratios", "degenerate_vertices")},
                     indent=2, ensure_ascii=False))
