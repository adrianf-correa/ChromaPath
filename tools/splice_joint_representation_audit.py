"""Check physical event and first fill proposal under ten contour encodings."""
import argparse
import json
from pathlib import Path

import numpy as np

from tools.circular_splice_audit import MODES, load_cases
from tools.splice_canonical_sampling_audit import canonical_cycle, geometric_vertices
from tools.splice_event_budget_audit import describe_events, trace_catalog, select_records
from tools.splice_joint_event_audit import (longest_gap_midpoint, points_at_arc,
                                            selected_indices)
from tools.splice_resampling_audit import length_data


CLASSES = ("all", "turn_peaks", "regime_peak", "none")


def signature(points, category):
    physical = geometric_vertices(canonical_cycle(points))
    if len(physical) < 3:
        return None
    events = describe_events(physical)
    chosen = selected_indices(events, category)
    arc, _ = length_data(physical)
    positions = [float(arc[i]) for i in sorted(set([0, len(physical)-1, *chosen]))]
    proposal = longest_gap_midpoint(physical, positions)
    first = points_at_arc(physical, [proposal[1]])[0] if proposal else None
    return {"events": sorted(tuple(np.round(physical[i], 7)) for i in chosen),
            "first_point": tuple(np.round(first, 7)) if first is not None else None}


def rotate_closed(points, shift, reverse):
    sequence = [tuple(p) for p in points]
    if len(sequence) > 1 and sequence[0] == sequence[-1]:
        sequence.pop()
    if reverse:
        sequence.reverse()
    if not sequence:
        return np.empty((0, 2))
    shift %= len(sequence)
    sequence = sequence[shift:] + sequence[:shift]
    return np.asarray([*sequence, sequence[0]], dtype=float)


def run(root):
    cases = {mode: load_cases(root, mode) for mode in MODES}
    original = cases[MODES[0]]
    mismatches = []
    for case, contours in original.items():
        for index, contour in enumerate(contours):
            reference = {category: signature(contour["smooth"]["points"], category)
                         for category in CLASSES}
            for mode in MODES[1:]:
                points = cases[mode][case][index]["smooth"]["points"]
                for category in CLASSES:
                    observed = signature(points, category)
                    if observed != reference[category]:
                        mismatches.append([*case, index, mode, category])
    # Contact is a relation among contours, not just a point property: test
    # other-contour cyclic shifts/reversal independently on selected subarcs.
    catalog, others, _ = trace_catalog(root)
    contact_mismatches = []
    selected = select_records(root, catalog)
    for record in selected:
        physical = geometric_vertices(np.asarray(record["points"], dtype=float))
        own = record.get("contour", -1) if record["family"] != "seam-resegmented" else -1
        polygons = others.get(record["case"], [])
        baseline = {tuple(item["point"]): item["contact_exact"]
                    for item in describe_events(physical, polygons, own)}
        for reverse in (False, True):
            for fraction in (0, 1, .25, .5, -1):
                changed = [rotate_closed(p, int(len(p)*fraction), reverse)
                           for p in polygons]
                directed = physical[::-1] if reverse else physical
                observed = {tuple(item["point"]): item["contact_exact"]
                            for item in describe_events(directed, changed, own)}
                if observed != baseline:
                    contact_mismatches.append([record["id"], reverse, fraction])
    return {"contours": sum(map(len, original.values())),
            "representations": len(MODES), "event_classes": CLASSES,
            "event_and_first_point_mismatches": mismatches,
            "contact_records": len(selected),
            "selected_contact_mismatches": contact_mismatches,
            "method": "Canonical closed cycle, physical event positions and first longest-gap midpoint compared across five starts/two directions; cross-contour contact separately tested by cyclically reindexing and reversing neighboring polygons."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
