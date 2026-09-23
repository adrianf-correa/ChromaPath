"""Experimental seam arc/Bezier diagnostics, independent of production."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from tools.backend_probe.inspect import probe
from tools.circular_splice_audit import turns
from tools.junction_stability_probe import groups


CASES = tuple(f"seam-{size}-phase0.5" for size in (96, 192, 384))
FAMILY = "junction-tip-geometry"


def norm(vector):
    return math.hypot(*vector)


def cubic(controls, t):
    a, b, c, d = np.asarray(controls, dtype=float)
    return ((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b +
            3 * (1 - t) * t ** 2 * c + t ** 3 * d)


def chord_deviation(point, start, end):
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = math.hypot(dx, dy)
    if length == 0:
        return norm((point[0] - start[0], point[1] - start[1]))
    return abs(dx * (start[1] - point[1]) - (start[0] - point[0]) * dy) / length


def point_segment_distance(point, a, b):
    ab = np.asarray(b) - a
    denominator = float(np.dot(ab, ab))
    if denominator == 0:
        return norm(np.asarray(point) - a)
    t = max(0.0, min(1.0, float(np.dot(np.asarray(point) - a, ab)) / denominator))
    return norm(np.asarray(point) - (a + t * ab))


def segment_metrics(fit, size, curve_samples=2048):
    points = fit["points"]
    raw = fit["raw_controls"]
    controls = fit["controls"]
    length = sum(norm((b[0] - a[0], b[1] - a[1])) for a, b in zip(points, points[1:]))
    chord = norm((points[-1][0] - points[0][0], points[-1][1] - points[0][1]))
    local_turns = []
    for a, b, c in zip(points, points[1:], points[2:]):
        v = (b[0] - a[0], b[1] - a[1])
        w = (c[0] - b[0], c[1] - b[1])
        local_turns.append(math.atan2(v[0] * w[1] - v[1] * w[0], v[0] * w[0] + v[1] * w[1]))
    sign_changes = sum((x > 0) != (y > 0) for x, y in zip(local_turns, local_turns[1:]))
    cubic_samples = [cubic(controls, i / curve_samples) for i in range(curve_samples + 1)]
    input_to_fit = [min(point_segment_distance(p, a, b) for a, b in
                        zip(cubic_samples, cubic_samples[1:])) for p in points]
    # Reverse directed distance catches a fitted curve that bulges away from
    # every input edge, which input-to-fit error alone can miss.
    fit_to_input = [min(point_segment_distance(p, a, b) for a, b in
                        zip(points, points[1:])) for p in cubic_samples]
    input_to_fit = np.asarray(input_to_fit)
    fit_to_input = np.asarray(fit_to_input)
    start_tangent = [controls[1][j] - controls[0][j] for j in (0, 1)]
    end_tangent = [controls[3][j] - controls[2][j] for j in (0, 1)]
    raw_handle_change = [norm(np.asarray(raw[j]) - controls[j]) for j in (1, 2)]
    return {
        "start": points[0], "end": points[-1], "samples": len(points),
        "arc_length": length, "chord_length": chord,
        "arc_chord_ratio": length / chord if chord else None,
        "max_chord_deviation": max(chord_deviation(p, points[0], points[-1]) for p in points),
        "signed_turn": sum(local_turns), "absolute_turn": sum(map(abs, local_turns)),
        "turn_sign_changes": sign_changes, "max_local_turn": max(map(abs, local_turns), default=0),
        "turns": local_turns,
        "input_to_fit_max": float(input_to_fit.max()),
        "input_to_fit_rms": float(np.sqrt(np.mean(input_to_fit ** 2))),
        "fit_to_input_max": float(fit_to_input.max()),
        "fit_to_input_rms": float(np.sqrt(np.mean(fit_to_input ** 2))),
        "start_tangent": start_tangent, "end_tangent": end_tangent,
        "raw_handle_change": raw_handle_change,
        "returned_curves": fit["returned_curves"],
        "raw_controls": raw, "controls": controls,
        "sample_points": points,
        "arc_length_per_size": length / size,
        "fit_to_input_max_per_size": float(fit_to_input.max()) / size,
    }


def evaluate(root, output, node, wasm, core=False):
    output.mkdir(parents=True, exist_ok=False)
    rows = []
    for case in CASES:
        source = root / FAMILY / case
        prior = next(row for row in json.loads((root / FAMILY / "report.json").read_text())["rows"]
                     if row["case"] == case)
        for mode in ("baseline", "max-turn", "lex"):
            directory = output / case / mode
            directory.mkdir(parents=True)
            stem = directory / "trace"
            svg = probe(node, wasm, source / "input.rgba", (prior["size"], prior["size"]),
                        int(prior["preprocessing"]["filter_speckle"]), stem,
                        patch="local-guard-contact-tip", watch=0, fit_trace=True,
                        contour_guard="hole-run-relative", curve_anchor=not core,
                        fit_variant=None if core else "curvature-back",
                        splice_mode=None if mode == "baseline" else mode)
            events = [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]
            contours = groups(events)
            critical = contours[2]
            path = critical["smooth"]
            segments = [segment_metrics(fit, prior["size"]) for fit in critical["fits"]]
            row = {"case": case, "mode": mode, "size": prior["size"],
                   "svg_sha256": hashlib.sha256(svg.encode()).hexdigest(),
                   "contours": len(contours), "critical_contour": 2,
                   "points": path["points"],
                   "cut_points": [point for point, selected in zip(path["points"], path["cuts"])
                                  if selected],
                   "cut_count": sum(path["cuts"]), "segments": segments,
                   "fit_count": len(critical["fits"]),
                   "source_rgba_exact": stem.with_suffix(".rgba").read_bytes() ==
                                        (source / "contact-tip.rgba").read_bytes()}
            rows.append(row)
            print(case, mode, "cuts", row["cut_count"], "segments", row["fit_count"], flush=True)
    for case in CASES:
        baseline = next(row for row in rows if row["case"] == case and row["mode"] == "baseline")
        old = Counter(map(tuple, baseline["cut_points"]))
        for mode in ("max-turn", "lex"):
            row = next(row for row in rows if row["case"] == case and row["mode"] == mode)
            new = Counter(map(tuple, row["cut_points"]))
            row["removed_cuts"] = [list(point) for point in (old - new).elements()]
            row["added_cuts"] = [list(point) for point in (new - old).elements()]
            removed = set(map(tuple, row["removed_cuts"]))
            row["segments_spanning_removed_cuts"] = [i for i, segment in enumerate(row["segments"])
                if any(tuple(point) in removed for point in segment["sample_points"][1:-1])]
    report = {"wasm_sha256": hashlib.sha256(wasm.read_bytes()).hexdigest(),
              "core_without_anchor_or_curvature_back": core, "rows": rows}
    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--wasm", type=Path, required=True)
    parser.add_argument("--core", action="store_true",
                        help="Disable later corner anchor and curvature-back to isolate raw splice selection")
    args = parser.parse_args()
    evaluate(args.root, args.output, args.node, args.wasm, args.core)
