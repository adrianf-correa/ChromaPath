"""Test whether omitted physical vertices can be optional fit samples.

Candidates are all omitted vertices plus one physical-arc midpoint of the
longest interval. Raw fit error chooses; held-out raster is evaluated later.
No production or global cut-selector connection exists.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_event_budget_audit import describe_events, select_records, trace_catalog
from tools.splice_joint_event_audit import (CEILING, points_at_arc, selected_indices,
                                            stroke_raster, longest_gap_midpoint)
from tools.splice_resampling_audit import length_data, metric, physical_gap, refit_all


def run(root, probe, reverse_input=False):
    catalog, contours, _ = trace_catalog(root)
    records = select_records(root, catalog)
    states = {}
    for record in records:
        physical = geometric_vertices(np.asarray(record["points"], dtype=float))
        if reverse_input:
            physical = physical[::-1].copy()
        own = record.get("contour", -1) if record["family"] != "seam-resegmented" else -1
        events = describe_events(physical, contours.get(record["case"], []), own)
        chosen = selected_indices(events, "peaks_contact")
        arc, _ = length_data(physical)
        mandatory = sorted(set([0, len(physical)-1, *chosen]))
        positions = [float(arc[i]) for i in mandatory]
        states[record["id"]] = {"case": record["case"], "family": record["family"],
                                "physical": physical, "arc": arc, "positions": positions,
                                "mandatory": len(mandatory),
                                "original_count": len(physical),
                                "original_controls": np.asarray(record["raw_controls"])[::-1].copy()
                                if reverse_input else np.asarray(record["raw_controls"]),
                                "attempts": []}
    feasible = {name: state for name, state in states.items()
                if state["mandatory"] <= CEILING}
    jobs = {name: points_at_arc(state["physical"], state["positions"])
            for name, state in feasible.items()}
    fitted = refit_all(probe, jobs)
    for name, state in feasible.items():
        state["controls"] = fitted[name]["controls"]
        state["returned_curves"] = fitted[name]["returned_curves"]
        state["error"] = metric(state["controls"], state["physical"])["bidirectional_max"]
        state["start_error"] = state["error"]
    active = set(feasible)
    fit_jobs = 0
    while active:
        candidates, metadata = {}, {}
        for name in active:
            state = states[name]
            positions = state["positions"]
            if len(positions) >= CEILING:
                continue
            arc = state["arc"]
            choices = [(float(value), "vertex") for value in arc[1:-1]
                       if all(abs(value-existing) > 1e-9 for existing in positions)]
            chosen_gap = longest_gap_midpoint(state["physical"], positions)
            if chosen_gap is not None:
                _, midpoint = chosen_gap
                if all(abs(midpoint-value) > 1e-9 for value, _ in choices):
                    choices.append((midpoint, "midpoint"))
            for index, (value, source) in enumerate(choices):
                proposed = sorted([*positions, value])
                job = f'{name}::candidate:{index}'
                candidates[job] = points_at_arc(state["physical"], proposed)
                metadata[job] = (name, value, source, proposed)
        if not candidates:
            break
        fit_jobs += len(candidates)
        fits = refit_all(probe, candidates)
        winners = {}
        for job, (name, value, source, positions) in metadata.items():
            controls = fits[job]["controls"]
            error = metric(controls, states[name]["physical"])["bidirectional_max"]
            # The coordinate is a deterministic tie-break, not a fixture ID.
            ranked = (error, tuple(points_at_arc(states[name]["physical"], [value])[0]))
            if name not in winners or ranked < winners[name][0]:
                winners[name] = (ranked, value, source, positions, controls,
                                 fits[job]["returned_curves"])
        next_active = set()
        for name, (ranked, value, source, positions, controls, curve_count) in winners.items():
            state = states[name]
            error = ranked[0]
            accepted = error < state["error"] - 1e-9
            state["attempts"].append({"source": source, "physical_s": value/state["arc"][-1],
                                      "physical_point": points_at_arc(state["physical"], [value])[0].tolist(),
                                      "count": len(positions), "error_before": state["error"],
                                      "error_after": error, "accepted": accepted,
                                      "controls_before": state["controls"].tolist(),
                                      "controls_after": controls.tolist()})
            if accepted:
                state["positions"] = positions
                state["controls"] = controls
                state["returned_curves"] = curve_count
                state["error"] = error
                next_active.add(name)
        active = next_active
    reverse = refit_all(probe, {name: points_at_arc(state["physical"],
                                                       state["positions"])[::-1].copy()
                                for name, state in feasible.items()})
    rows = []
    for name, state in states.items():
        baseline = metric(state["original_controls"], state["physical"])["bidirectional_max"]
        row = {"id": name, "case": state["case"], "family": state["family"],
               "mandatory": state["mandatory"], "original_count": state["original_count"],
               "feasible": name in feasible, "baseline_error": baseline,
               "baseline_raster": stroke_raster(state["original_controls"], state["physical"]),
               "attempts": state["attempts"]}
        if name in feasible:
            other = reverse[name]["controls"][::-1]
            row.update({"count": len(state["positions"]),
                        "accepted_count": len(state["positions"])-state["mandatory"],
                        "final_samples": points_at_arc(state["physical"],
                            state["positions"]).tolist(),
                        "final_controls": state["controls"].tolist(),
                        "returned_curves": state["returned_curves"],
                        "start_error": state["start_error"], "final_error": state["error"],
                        "final_raster": stroke_raster(state["controls"], state["physical"]),
                        "reverse_error_delta": abs(metric(reverse[name]["controls"],
                            state["physical"][::-1])["bidirectional_max"]-state["error"]),
                        "reverse_control_delta": float(np.linalg.norm(
                            state["controls"]-other, axis=1).max())})
            if state["original_count"] == 82:
                row["sampled_polyline_gap"] = physical_gap(
                    state["physical"], np.asarray(row["final_samples"]), 512)
        rows.append(row)
    return {"records": len(records), "cases": len(catalog), "fit_jobs": fit_jobs,
            "direction": "reverse" if reverse_input else "forward",
            "ceiling": CEILING, "rows": rows,
            "method": "Initial events=turn peaks UNION exact cross-contour contact. Candidate fit samples=all omitted physical vertices plus midpoint of longest physical arc interval. Choose greatest decrease of bidirectional max continuous error; held-out 4x stroke raster only afterward. No new thresholds/rules in production."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--probe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--reverse", action="store_true")
    args = parser.parse_args()
    report = run(args.root, args.probe, args.reverse)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "rows"}, indent=2))
