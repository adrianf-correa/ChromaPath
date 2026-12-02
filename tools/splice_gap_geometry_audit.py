"""Measure physical gaps left by initial events; diagnostic only.

No candidate rule, threshold, backend change, or SVG gate is performed here.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_event_budget_audit import describe_events, select_records, trace_catalog
from tools.splice_joint_event_audit import selected_indices
from tools.splice_resampling_audit import length_data, turn_at


def gap_geometry(points, arc, start, end):
    sub = points[start:end+1]
    segment_arc = float(arc[end]-arc[start])
    chord_vector = sub[-1]-sub[0]
    chord = float(np.linalg.norm(chord_vector))
    edge = np.diff(sub, axis=0)
    headings = np.unwrap(np.arctan2(edge[:, 1], edge[:, 0]))
    turns = np.asarray([turn_at(points, i) for i in range(start+1, end)])
    offsets = sub[1:-1]-sub[0]
    signed_sagitta = ((chord_vector[0]*offsets[:, 1] -
                        chord_vector[1]*offsets[:, 0]) / chord
                       if chord else np.zeros(max(0, len(sub)-2)))
    max_sagitta_local = int(np.argmax(np.abs(signed_sagitta))) if len(signed_sagitta) else None
    interior_indices = list(range(start+1, end))
    lengths = np.linalg.norm(np.diff(points, axis=0), axis=1)
    curvature = [float(turn_at(points, i) / max((lengths[i-1]+lengths[i])/2, 1e-30))
                 for i in interior_indices]
    signs = [int(np.sign(t)) for t in turns if abs(t) > 1e-10]
    largest_turn_local = int(np.argmax(np.abs(turns))) if len(turns) else None
    return {
        "start_index": start, "end_index": end,
        "interior_count": len(interior_indices),
        "arc_length": segment_arc, "chord_length": chord,
        "arc_over_chord": float(segment_arc/chord) if chord else None,
        "normalized_start": float(arc[start]/arc[-1]) if arc[-1] else 0,
        "normalized_end": float(arc[end]/arc[-1]) if arc[-1] else 0,
        "signed_turn": float(turns.sum()), "total_abs_turn": float(np.abs(turns).sum()),
        "max_local_turn": float(np.max(np.abs(turns))) if len(turns) else 0,
        "tangent_change": float(headings[-1]-headings[0]) if len(headings) else 0,
        "turn_distribution": [{"index": i, "s_within_gap": float((arc[i]-arc[start])/segment_arc),
                               "turn": float(t), "curvature_per_px": float(k)}
                              for i, t, k in zip(interior_indices, turns, curvature)],
        "curvature_min": min(curvature, default=0),
        "curvature_max": max(curvature, default=0),
        "inflection": any(a != b for a, b in zip(signs, signs[1:])),
        "max_chord_deviation": float(np.max(np.abs(signed_sagitta))) if len(signed_sagitta) else 0,
        "max_chord_deviation_index": (interior_indices[max_sagitta_local]
                                      if max_sagitta_local is not None else None),
        "max_chord_deviation_s": (float((arc[interior_indices[max_sagitta_local]]-arc[start])
                                        / segment_arc) if max_sagitta_local is not None else None),
        "max_turn_index": (interior_indices[largest_turn_local]
                           if largest_turn_local is not None else None),
        "max_turn_s": (float((arc[interior_indices[largest_turn_local]]-arc[start])
                             / segment_arc) if largest_turn_local is not None else None),
        "turn_to_sagitta_arc_distance": (float(abs(arc[interior_indices[largest_turn_local]]
                                                -arc[interior_indices[max_sagitta_local]]))
                                          if largest_turn_local is not None and
                                          max_sagitta_local is not None else None),
        "edge_lengths": [float(x) for x in lengths[start:end]],
        "interior_points": points[start+1:end].tolist(),
    }


def run(root):
    catalog, contours, _ = trace_catalog(root)
    records = select_records(root, catalog)
    screen = {row["id"]: row for row in json.loads(
        (root/"splice-initial-event-screen-v3/report.json").read_text())["rows"]}
    rows = []
    for record in records:
        points = geometric_vertices(np.asarray(record["points"], dtype=float))
        own = record["contour"] if record["family"] != "seam-resegmented" else -1
        events = describe_events(points, contours.get(record["case"], []), own)
        selected = sorted(set([0, len(points)-1,
                               *selected_indices(events, "peaks_contact")]))
        arc, _ = length_data(points)
        gaps = [gap_geometry(points, arc, a, b) for a, b in zip(selected, selected[1:])]
        maximum = max(gaps, key=lambda g: g["arc_length"])
        most_turn = max(gaps, key=lambda g: g["total_abs_turn"])
        screened = screen.get(record["id"])
        rows.append({"id": record["id"], "family": record["family"],
                     "case": record["case"], "contour": record["contour"],
                     "segment": record["segment"], "physical_count": len(points),
                     "selected_count": len(selected), "selected_indices": selected,
                     "physical_length": float(arc[-1]),
                     "mean_selected_spacing": float(np.diff(arc[selected]).mean()),
                     "max_selected_spacing": maximum["arc_length"],
                     "max_gap_indices": [maximum["start_index"], maximum["end_index"]],
                     "max_turn_gap_indices": [most_turn["start_index"], most_turn["end_index"]],
                     "gaps": gaps,
                     "screen_reference_l1_delta": (screened["reference_error_l1_delta"]
                                                   if screened else None),
                     "screen_visible_rgb_area": (screened["visible_rgb_changed_px2"]
                                                 if screened else None)})
    return {"records": len(rows), "rows": rows,
            "method": "Physical noncollinear vertices, union of local-turn peaks and exact contacts, original intervals between retained points. No selection rule or threshold is proposed; the 15 saved composite screens are annotations, not a 54+12 gate."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"records": report["records"], "output": str(args.output)}, indent=2))
