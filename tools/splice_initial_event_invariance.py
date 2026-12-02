"""Track one physical diagnostic vertex across saved contour representations."""
import argparse
import json
from pathlib import Path

import numpy as np

from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_composite_context_audit import (path_translation, svg_parts,
                                                  trace_groups, values)
from tools.splice_event_budget_audit import describe_events
from tools.splice_joint_event_audit import selected_indices


REPRESENTATIONS = [f"{direction}-{start}" for direction in ("forward", "reverse")
                   for start in ("zero", "one", "quarter", "half", "last")]


def run(root, physical_global, target_case):
    rows = []
    for name in REPRESENTATIONS:
        stem = root/f"junction-representation-decisions-{name}"/"junction-tip-counterexamples"/target_case/"curvature-back"
        paths, parts = svg_parts(stem.with_suffix(".svg").read_text(encoding="utf-8"))
        groups = trace_groups(stem.with_suffix(".jsonl"))
        assert len(groups) == len(parts)
        polygons = [np.asarray(group["polygon"]["points"], dtype=float)
                    for group in groups]
        matches = []
        for group_index, (group, part) in enumerate(zip(groups, parts)):
            assert len(group["fits"]) == len(part[2])
            for segment_index, (fit, command) in enumerate(zip(group["fits"], part[2])):
                sampled = geometric_vertices(np.asarray(fit["points"], dtype=float))
                emitted = values(command.group())[:6].reshape(3, 2)
                traced = np.asarray(fit["controls"])
                offset = emitted[0]-traced[1]
                assert np.max(np.abs(emitted-(traced[1:]+offset))) < 1e-5
                world = sampled+offset+path_translation(paths[part[0]])
                distance = np.linalg.norm(world-physical_global, axis=1)
                hit = np.flatnonzero(distance < 1e-6)
                if len(hit):
                    events = describe_events(sampled, polygons, group_index)
                    selected = set(selected_indices(events, "peaks_contact"))
                    event = next((item for item in events if item["index"] == int(hit[0])), None)
                    matches.append({"group": group_index, "segment": segment_index,
                                    "path": part[0], "index": int(hit[0]),
                                    "count": len(sampled), "selected_initial": int(hit[0]) in selected,
                                    "turn_peak": event["turn_peak"] if event else False,
                                    "contact_exact": event["contact_exact"] if event else False,
                                    "physical_point": world[int(hit[0])].tolist(),
                                    "distance": float(distance[int(hit[0])])})
        rows.append({"representation": name, "matches": matches})
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--case", default="thin-neck-192-phase0.5")
    parser.add_argument("--point", type=float, nargs=2, default=(61, 48))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    rows = run(args.root, np.asarray(args.point), args.case)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(json.dumps(rows, indent=2))
