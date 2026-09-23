"""Survey three-sample cubic fits across the saved 54+12 canonical traces."""
import argparse
import json
import math
from pathlib import Path

from tools.seam_splice_quality import segment_metrics


FAMILIES = ("junction-tip-geometry", "junction-tip-counterexamples",
            "junction-tip-stress", "junction-tip-regressions")


def run(root, output):
    source = root / "junction-representation-decisions-forward-zero"
    rows = json.loads((source / "report.json").read_text(encoding="utf-8"))["rows"]
    result = []
    totals = {"segments": 0, "three_sample_segments": 0}
    for row in rows:
        family, case = row["family"], row["case"]
        if family not in FAMILIES:
            continue
        trace = source / family / case / "curvature-back.jsonl"
        contour = -1
        with trace.open(encoding="utf-8") as file:
            for line in file:
                if line.startswith('{"event":"fit_polygon"'):
                    contour += 1
                elif line.startswith('{"event":"fit_segment"'):
                    totals["segments"] += 1
                    event = json.loads(line)
                    if len(event["points"]) != 3:
                        continue
                    totals["three_sample_segments"] += 1
                    size = row.get("size") or 192
                    measured = segment_metrics(event, size, curve_samples=128)
                    points = event["points"]
                    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
                    result.append({"family": family, "case": case, "contour": contour,
                                   "edge_lengths": lengths,
                                   "edge_imbalance": max(lengths) / min(lengths) if min(lengths) else None,
                                   "arc_chord_ratio": measured["arc_chord_ratio"],
                                   "absolute_turn": measured["absolute_turn"],
                                   "fit_to_input_max": measured["fit_to_input_max"],
                                   "input_to_fit_max": measured["input_to_fit_max"],
                                   "raw_handle_change": measured["raw_handle_change"],
                                   "controls": measured["controls"]})
    counterexamples = []
    seam_report = root / "seam-splice-quality-core" / "report.json"
    if seam_report.exists():
        for case in json.loads(seam_report.read_text(encoding="utf-8"))["rows"]:
            if case["mode"] != "max-turn":
                continue
            for index in case["segments_spanning_removed_cuts"]:
                segment = case["segments"][index]
                fit = {"points": segment["sample_points"],
                       "raw_controls": segment["raw_controls"],
                       "controls": segment["controls"],
                       "returned_curves": segment["returned_curves"]}
                measured = segment_metrics(fit, case["size"], curve_samples=128)
                lengths = [math.dist(a, b) for a, b in zip(fit["points"], fit["points"][1:])]
                counterexamples.append({"case": case["case"], "segment": index,
                                        "edge_lengths": lengths,
                                        "edge_imbalance": max(lengths) / min(lengths),
                                        "arc_chord_ratio": measured["arc_chord_ratio"],
                                        "absolute_turn": measured["absolute_turn"],
                                        "fit_to_input_max": measured["fit_to_input_max"],
                                        "input_to_fit_max": measured["input_to_fit_max"],
                                        "raw_handle_change": measured["raw_handle_change"]})
    report = {"cases": len(rows), **totals, "rows": result,
              "candidate_segments_spanning_removed_cuts": counterexamples}
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("segments", totals["segments"], "triplets", totals["three_sample_segments"])
    print("triplets fit-to-input > 2 px", sum(row["fit_to_input_max"] > 2 for row in result))
    print("triplets imbalance > 50", sum((row["edge_imbalance"] or 0) > 50 for row in result))
    print("candidate triplets spanning removed cuts", len(counterexamples))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.root, args.output)
