"""Offline, experimental audit of closed-contour splice selection.

Consumes saved fit_path traces. No production code or thresholds are changed.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

MODES = tuple(f"{direction}:{position}" for direction in ("forward", "reverse")
              for position in ("zero", "one", "quarter", "half", "last"))
FAMILIES = ("junction-tip-geometry", "junction-tip-counterexamples",
            "junction-tip-stress", "junction-tip-regressions")


def turns(points):
    result = []
    for i, (x, y) in enumerate(points):
        px, py = points[i - 1]
        nx, ny = points[(i + 1) % len(points)]
        def angle(dx, dy):
            length = math.sqrt(dx * dx + dy * dy)
            if length == 0:
                return math.nan
            value = math.acos(max(-1.0, min(1.0, dx / length)))
            return -value if math.copysign(1.0, dy / length) < 0 else value
        a = angle(x - px, y - py)
        b = angle(nx - x, ny - y)
        if a > b:
            b += 2 * math.pi
        difference = b - a
        result.append(difference - 2 * math.pi if difference > math.pi else difference)
    return result


def splice_linear(points, threshold):
    delta = turns(points)
    cuts = [False] * len(points)
    sign = None
    accumulated = 0.0
    for i, value in enumerate(delta):
        positive = math.copysign(1.0, value) > 0
        if sign is not None and sign != positive:
            cuts[i] = True
        sign = positive
        accumulated += value
        if abs(accumulated) >= threshold:
            cuts[i] = True
        if cuts[i]:
            accumulated = 0.0
    return cuts


def canonical_cycle(points, anchor):
    """Return canonical points and indexes into the source cycle."""
    n = len(points)
    indexes = list(range(n))
    area2 = sum(points[i][0] * points[(i + 1) % n][1] -
                points[(i + 1) % n][0] * points[i][1] for i in range(n))
    if area2 < 0:
        indexes.reverse()
    ordered = [points[i] for i in indexes]
    if anchor == "lex":
        start = min(range(n), key=lambda i: (ordered[i][0], ordered[i][1]))
    elif anchor == "max-turn":
        delta = turns(ordered)
        start = min(range(n), key=lambda i: (-abs(delta[i]) if math.isfinite(delta[i])
                                              else math.inf, ordered[i][0], ordered[i][1]))
    else:
        raise ValueError(anchor)
    indexes = indexes[start:] + indexes[:start]
    return [points[i] for i in indexes], indexes


def candidate(points, threshold, anchor):
    ordered, indexes = canonical_cycle(points, "max-turn" if anchor == "sign-pair" else anchor)
    if anchor == "sign-pair":
        delta = turns(ordered)
        signs = [math.copysign(1.0, value) > 0 for value in delta]
        selected = [False] * len(ordered)
        for i in range(len(ordered)):
            nxt = (i + 1) % len(ordered)
            if signs[i] != signs[nxt]:
                selected[i] = selected[nxt] = True
        accumulated = 0.0
        for i, value in enumerate(delta):
            accumulated += value
            if abs(accumulated) >= threshold:
                selected[i] = True
            if selected[i]:
                accumulated = 0.0
    else:
        selected = splice_linear(ordered, threshold)
    output = [False] * len(points)
    for j, i in enumerate(indexes):
        output[i] = selected[j]
    return output


def cut_coordinates(points, selected):
    return Counter(tuple(point) for point, flag in zip(points, selected) if flag)


def load_cases(root, mode):
    folder = root / f"junction-representation-decisions-{mode.replace(':', '-')}"
    records = {}
    for family in FAMILIES:
        rows = json.loads((folder / "report.json").read_text(encoding="utf-8"))["rows"]
        for row in rows:
            if row["family"] != family:
                continue
            trace = folder / family / row["case"] / "curvature-back.jsonl"
            contours = []
            with trace.open(encoding="utf-8") as source:
                for line in source:
                    if line.startswith('{"event":"fit_polygon"'):
                        contours.append({"raw_cuts": []})
                    elif line.startswith('{"event":"fit_turn"'):
                        event = json.loads(line)
                        if event["cut"]:
                            contours[-1]["raw_cuts"].append(tuple(event["point"]))
                    elif line.startswith('{"event":"fit_path"'):
                        contours[-1]["smooth"] = json.loads(line)
            records[(family, row["case"])] = contours
    return records


def run(root, output, threshold):
    # The saved traces are the same contours reindexed after smoothing.
    data = {mode: load_cases(root, mode) for mode in MODES}
    reference = data[MODES[0]]
    results = {name: defaultdict(list) for name in ("existing", "lex", "max-turn", "sign-pair")}
    non_equivalent_cycles = []
    simulator_disagreement = []
    for case, original_groups in reference.items():
        for group_index, original in enumerate(original_groups):
            points = original["smooth"]["points"]
            physical = Counter(map(tuple, points))
            for mode in MODES:
                observed = data[mode][case][group_index]["smooth"]
                current = observed["points"]
                if Counter(map(tuple, current)) != physical:
                    non_equivalent_cycles.append([*case, group_index, mode])
                    continue
                simulated = cut_coordinates(current, splice_linear(current, threshold))
                observed_raw = Counter(data[mode][case][group_index]["raw_cuts"])
                if simulated != observed_raw:
                    simulator_disagreement.append([*case, group_index, mode,
                                                   sum(simulated.values()), sum(observed_raw.values())])
                for name in results:
                    if name == "existing":
                        cuts = Counter(data[mode][case][group_index]["raw_cuts"])
                    else:
                        cuts = cut_coordinates(current, candidate(current, threshold, name))
                    results[name][(case, group_index)].append((mode, cuts))
    report = {"threshold": threshold, "cases": len(reference),
              "contours": sum(map(len, reference.values())),
              "non_equivalent_cycles": non_equivalent_cycles,
              "simulator_disagreement": simulator_disagreement, "candidates": {}}
    for name, item in results.items():
        unstable = []
        changed_from_existing = []
        for (case, group_index), modes in item.items():
            if len(modes) != len(MODES):
                continue
            baseline = modes[0][1]
            differing = [mode for mode, cuts in modes[1:] if cuts != baseline]
            if differing:
                unstable.append({"family": case[0], "case": case[1],
                                 "contour": group_index, "modes": differing,
                                 "canonical_cut_count": sum(baseline.values())})
            if name != "existing":
                old = results["existing"][(case, group_index)][0][1]
                if baseline != old:
                    changed_from_existing.append({"family": case[0], "case": case[1],
                                                  "contour": group_index,
                                                  "before": sum(old.values()),
                                                  "after": sum(baseline.values()),
                                                  "removed": sorted([list(p) for p in old - baseline]),
                                                  "added": sorted([list(p) for p in baseline - old])})
        report["candidates"][name] = {
            "evaluated_contours": len(item), "unstable_contours": len(unstable),
            "unstable_cases": sorted(set(row["case"] for row in unstable)),
            "unstable": unstable, "changed_from_existing": changed_from_existing,
        }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({name: {"unstable_contours": row["unstable_contours"],
                             "changed_from_existing": len(row["changed_from_existing"])}
                      for name, row in report["candidates"].items()}, indent=2))
    print("non_equivalent_cycles", len(non_equivalent_cycles))
    print("simulator_disagreement", len(simulator_disagreement))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--threshold", type=float, default=math.pi / 4)
    args = parser.parse_args()
    run(args.root, args.output, args.threshold)
