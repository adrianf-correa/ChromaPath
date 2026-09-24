"""Experimental joint event/density audit with held-out raster coverage.

The raw flo_curves fit and the selection metric are the same as prior probes.
Rasterized local stroke area is measured only AFTER selection, never consulted
while accepting a point. This is not a full filled-SVG/topology gate.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_event_budget_audit import (describe_events, event_set, select_records,
                                             trace_catalog)
from tools.splice_resampling_audit import (cubic, length_data, metric, refit_all,
                                           sample_polyline, variants)
from tools.splice_direction_audit import curve_locus_distance


EVENT_CLASSES = ("all", "turn_peaks", "contact_exact", "peaks_contact",
                 "regime_peak", "none")
CEILING = 80  # Experimental 20-point headroom, not a production limit.


def selected_indices(events, category):
    if category in ("all", "turn_peaks", "contact_exact", "none"):
        return event_set(events, category)
    if category == "peaks_contact":
        return sorted(set(event_set(events, "turn_peaks") +
                          event_set(events, "contact_exact")))
    if category == "regime_peak":
        if not events:
            return []
        scores = [item["abs_turn"] - (abs(item["prior_turn"]) +
                  abs(item["next_turn"])) / 2 for item in events]
        return [item["index"] for item, score in zip(events, scores)
                if score == max(scores)]
    raise ValueError(category)


def points_at_arc(physical, positions):
    arc, _ = length_data(physical)
    return np.column_stack((np.interp(positions, arc, physical[:, 0]),
                            np.interp(positions, arc, physical[:, 1])))


def longest_gap_midpoint(physical, positions):
    """Use physical coordinates to break equal-length gaps, not list order."""
    gaps = np.diff(positions)
    if not len(gaps) or gaps.max() <= 1e-12:
        return None
    maximum = float(gaps.max())
    numerical_tolerance = 64*np.finfo(float).eps*max(1.0, maximum)
    tied = np.flatnonzero(np.abs(gaps-maximum) <= numerical_tolerance)
    def key(index):
        midpoint = (positions[index]+positions[index+1])/2
        return tuple(points_at_arc(physical, [midpoint])[0])
    index = min(map(int, tied), key=key)
    return index, (positions[index]+positions[index+1])/2


def stroke_raster(controls, physical, scale=4):
    """Held-out 1px-wide local stroke: lost/added area against physical line."""
    reference = sample_polyline(physical, 2048)
    curve = cubic(np.asarray(controls), np.linspace(0, 1, 2049))
    both = np.vstack((reference, curve))
    low = both.min(axis=0) - 2
    high = both.max(axis=0) + 2
    size = np.ceil((high-low)*scale).astype(int) + 1
    if np.prod(size) > 20_000_000:
        return None
    def draw(points):
        image = Image.new("1", tuple(size))
        canvas = ImageDraw.Draw(image)
        canvas.line([tuple((point-low)*scale) for point in points],
                    fill=1, width=scale)
        return np.asarray(image, dtype=bool)
    a, b = draw(reference), draw(curve)
    lost, added = int((a & ~b).sum()), int((b & ~a).sum())
    return {"lost": lost, "added": added, "symmetric_area": lost+added,
            "reference_area": int(a.sum()), "scale": scale}


def run(root, probe):
    catalog, contours, _ = trace_catalog(root)
    records = select_records(root, catalog)
    states, descriptions, baseline = {}, {}, {}
    for record in records:
        physical = geometric_vertices(np.asarray(record["points"], dtype=float))
        own = record.get("contour", -1) if record["family"] != "seam-resegmented" else -1
        events = describe_events(physical, contours.get(record["case"], []), own)
        descriptions[record["id"]] = events
        initial_controls = np.asarray(record["raw_controls"], dtype=float)
        baseline[record["id"]] = {
            "input_count": len(physical),
            "selection_error": metric(initial_controls, physical)["bidirectional_max"],
            "raster": stroke_raster(initial_controls, physical)}
        arc, _ = length_data(physical)
        for category in EVENT_CLASSES:
            indices = selected_indices(events, category)
            mandatory = sorted(set([0, len(physical)-1, *indices]))
            name = f'{record["id"]}::{category}'
            positions = [float(arc[index]) for index in mandatory]
            states[name] = {"id": record["id"], "case": record["case"],
                            "family": record["family"], "category": category,
                            "physical": physical, "positions": positions,
                            "mandatory": len(mandatory),
                            "selected_event_indices": indices,
                            "contact_preserved": all(item["index"] in indices
                                                     for item in events if item["contact_exact"]),
                            "attempts": []}

    feasible = {name: state for name, state in states.items()
                if state["mandatory"] <= CEILING}
    jobs = {name: points_at_arc(state["physical"], state["positions"])
            for name, state in feasible.items()}
    initial_fits = refit_all(probe, jobs)
    for name, state in feasible.items():
        controls = initial_fits[name]["controls"]
        state["controls"] = controls
        state["selection_error"] = metric(controls, state["physical"])["bidirectional_max"]
        state["start_error"] = state["selection_error"]

    active = set(feasible)
    while active:
        proposals, proposal_positions = {}, {}
        for name in active:
            state = states[name]
            current = state["positions"]
            if len(current) >= CEILING:
                continue
            chosen_gap = longest_gap_midpoint(state["physical"], current)
            if chosen_gap is None:
                continue
            # Physical-arc gap, not the chord over a removed bend.
            index, midpoint = chosen_gap
            positions = current[:index+1] + [midpoint] + current[index+1:]
            proposals[name] = points_at_arc(state["physical"], positions)
            proposal_positions[name] = (positions, midpoint, index)
        if not proposals:
            break
        fitted = refit_all(probe, proposals)
        next_active = set()
        for name, points in proposals.items():
            state = states[name]
            candidate = fitted[name]["controls"]
            error = metric(candidate, state["physical"])["bidirectional_max"]
            positions, midpoint, interval = proposal_positions[name]
            prior = state["selection_error"]
            accepted = error < prior - 1e-9
            arc, _ = length_data(state["physical"])
            trial = {"physical_s": midpoint/arc[-1] if arc[-1] else 0,
                     "physical_point": points[interval+1].tolist(),
                     "interval_s": [state["positions"][interval]/arc[-1],
                                    state["positions"][interval+1]/arc[-1]] if arc[-1] else [0, 0],
                     "count": len(points), "error_before": prior, "error_after": error,
                     "accepted": accepted,
                     "controls_before": state["controls"].tolist(),
                     "controls_after": candidate.tolist()}
            state["attempts"].append(trial)
            if accepted:
                state["positions"] = positions
                state["controls"] = candidate
                state["selection_error"] = error
                next_active.add(name)
        active = next_active

    rows = []
    reverse_jobs = {}
    for name, state in feasible.items():
        reverse_jobs[name] = points_at_arc(state["physical"], state["positions"])[::-1].copy()
    reverse_fits = refit_all(probe, reverse_jobs)
    for name, state in states.items():
        row = {key: state[key] for key in ("id", "case", "family", "category",
                                          "mandatory", "selected_event_indices",
                                          "contact_preserved", "attempts")}
        row["feasible"] = name in feasible
        if name in feasible:
            controls = state["controls"]
            reverse_controls = reverse_fits[name]["controls"][::-1]
            physical = state["physical"]
            reverse_error = metric(reverse_fits[name]["controls"],
                                   physical[::-1])["bidirectional_max"]
            row.update({"count": len(state["positions"]),
                        "adaptive_added": len(state["positions"])-state["mandatory"],
                        "selection_error_start": state["start_error"],
                        "selection_error_final": state["selection_error"],
                        "controls_final": controls.tolist(),
                        "raster": stroke_raster(controls, physical),
                        "reverse_error_delta": abs(reverse_error-state["selection_error"]),
                        "reverse_control_delta": float(np.linalg.norm(
                            controls-reverse_controls, axis=1).max()),
                        "reverse_locus_delta": curve_locus_distance(controls, reverse_controls)})
            # Held-out score for the FIRST rejected point; never used by the selector.
            rejected = next((trial for trial in state["attempts"] if not trial["accepted"]), None)
            if rejected:
                row["first_rejected_raster"] = stroke_raster(
                    rejected["controls_after"], physical)
        rows.append(row)

    # Exact resampling invariance checks the physical skeleton, selected events,
    # and deterministic initial positions, not just counts.
    insertion_mismatch = []
    for record in records:
        original = np.asarray(record["points"], dtype=float)
        skeleton = geometric_vertices(original)
        for label, (variant, exact) in variants(original).items():
            if not exact:
                continue
            other = geometric_vertices(variant)
            if len(other) != len(skeleton) or not np.allclose(other, skeleton, atol=1e-8, rtol=0):
                insertion_mismatch.append([record["id"], label])

    counts = Counter(row["category"] for row in rows if row["feasible"])
    return {"records": len(records), "cases": len(catalog), "ceiling": CEILING,
            "classes": EVENT_CLASSES, "feasible_by_class": dict(counts),
            "exact_insertions_mismatch": insertion_mismatch,
            "baseline": baseline, "events": descriptions, "rows": rows,
            "method": "Events selected from physical skeleton; additional points proposed at midpoint of longest physical arc interval and accepted only if bidirectional max curve/polyline error decreases >1e-9 px. Held-out raster is a 1px local stroke at 4x, computed after all choices. No production hook."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--probe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.root, args.probe)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items()
                      if key not in ("baseline", "events", "rows")}, indent=2))
