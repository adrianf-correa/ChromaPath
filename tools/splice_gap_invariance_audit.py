"""Match one physical contour interval across saved starts and directions."""
import argparse
import json
from pathlib import Path

import numpy as np

from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_composite_context_audit import (path_translation, svg_parts,
                                                  trace_groups, values)
from tools.splice_gap_geometry_audit import gap_geometry
from tools.splice_initial_event_invariance import REPRESENTATIONS
from tools.splice_event_budget_audit import select_records, trace_catalog
from tools.splice_resampling_audit import length_data


def matches(points, target):
    return np.flatnonzero(np.linalg.norm(points-target, axis=1) < 1e-6)


def run(root, identifier, gap_indices):
    catalog, _, _ = trace_catalog(root)
    record = next(row for row in select_records(root, catalog) if row["id"] == identifier)
    physical = geometric_vertices(np.asarray(record["points"], dtype=float))
    a_index, b_index = gap_indices
    physical_arc, _ = length_data(physical)
    gap = gap_geometry(physical, physical_arc, a_index, b_index)
    marker_index = gap["max_chord_deviation_index"]
    if marker_index is None:
        raise ValueError("gap has no internal physical marker")
    original = root/"junction-representation-decisions-forward-zero"/record["family"]/record["case"]/"curvature-back"
    original_paths, original_parts = svg_parts(original.with_suffix(".svg").read_text(encoding="utf-8"))
    original_groups = trace_groups(original.with_suffix(".jsonl"))
    part = original_parts[record["contour"]]
    fit = original_groups[record["contour"]]["fits"][record["segment"]]
    command = values(part[2][record["segment"]].group())[:6].reshape(3, 2)
    offset = command[0]-np.asarray(fit["controls"])[1]
    displacement = offset+path_translation(original_paths[part[0]])
    anchor_a, anchor_b, marker = (physical[index]+displacement
                                  for index in (a_index, b_index, marker_index))
    rows = []
    for name in REPRESENTATIONS:
        stem = root/f"junction-representation-decisions-{name}"/record["family"]/record["case"]/"curvature-back"
        paths, parts = svg_parts(stem.with_suffix(".svg").read_text(encoding="utf-8"))
        groups = trace_groups(stem.with_suffix(".jsonl"))
        assert len(groups) == len(parts)
        group_index = record["contour"]
        group, part = groups[group_index], parts[group_index]
        assert len(group["fits"]) == len(part[2])
        pieces = []
        for fit, command in zip(group["fits"], part[2]):
            actual = values(command.group())[:6].reshape(3, 2)
            traced = np.asarray(fit["controls"])
            offset = actual[0]-traced[1]
            assert np.max(np.abs(actual-(traced[1:]+offset))) < 1e-5
            points = np.asarray(fit["points"], dtype=float)+offset+path_translation(paths[part[0]])
            if pieces and np.linalg.norm(pieces[-1][-1]-points[0]) < 1e-6:
                points = points[1:]
            pieces.append(points)
        cycle = np.concatenate(pieces)
        if np.linalg.norm(cycle[0]-cycle[-1]) < 1e-6:
            cycle = cycle[:-1]
        locations = [matches(cycle, position) for position in (anchor_a, anchor_b, marker)]
        row = {"representation": name, "vertices": len(cycle),
               "anchor_a": anchor_a.tolist(), "anchor_b": anchor_b.tolist(),
               "marker": marker.tolist(),
               "matches": [locations_i.tolist() for locations_i in locations]}
        if not all(len(location) for location in locations):
            row["result"] = "anchor absent in traced contour"
            rows.append(row)
            continue
        a, b, m = (int(location[0]) for location in locations)
        forward = [cycle[i % len(cycle)] for i in range(a, a+len(cycle)+1)]
        forward_index_b = (b-a) % len(cycle)
        forward_index_m = (m-a) % len(cycle)
        if 0 < forward_index_m < forward_index_b:
            interval = np.asarray(forward[:forward_index_b+1])
            row["traversal"] = "forward"
        else:
            backward = [cycle[i % len(cycle)] for i in range(a, a-len(cycle)-1, -1)]
            backward_index_b = (a-b) % len(cycle)
            backward_index_m = (a-m) % len(cycle)
            assert 0 < backward_index_m < backward_index_b
            interval = np.asarray(backward[:backward_index_b+1])
            row["traversal"] = "backward"
        interval = geometric_vertices(interval)
        arc, _ = length_data(interval)
        measure = gap_geometry(interval, arc, 0, len(interval)-1)
        row.update({"result": "matched", "physical_interval_vertices": interval.tolist(),
                    "arc_length": measure["arc_length"],
                    "chord_length": measure["chord_length"],
                    "arc_over_chord": measure["arc_over_chord"],
                    "signed_turn": measure["signed_turn"],
                    "abs_turn": measure["total_abs_turn"],
                    "max_chord_deviation": measure["max_chord_deviation"],
                    "marker_s_within_gap": float(arc[int(matches(interval, marker)[0])]/arc[-1])})
        rows.append(row)
    return {"id": identifier, "gap_indices": list(gap_indices), "marker_index": marker_index,
            "rows": rows, "method": "Reconstruct world-space physical vertices from saved fit traces and SVG command translation; match the same three coordinates in each complete contour, take the arc containing the marker, remove exact collinear insertions, then measure that physical interval. This does not assert identical SVG fit/output."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--id", default="thin-neck-192-phase0.5:c1:s16")
    parser.add_argument("--gap", type=int, nargs=2, default=(11, 16))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.root, args.id, args.gap)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps([{key: row.get(key) for key in ("representation", "result", "arc_length",
                                                      "abs_turn", "max_chord_deviation")}
                      for row in report["rows"]], indent=2))
