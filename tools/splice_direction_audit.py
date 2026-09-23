"""Locate the first fit-stage difference after cuts are held physically fixed."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

from tools.junction_stability_probe import groups


CASES = (("junction-tip-geometry", "seam-192-phase0.5"),
         ("junction-tip-counterexamples", "thin-neck-192-phase0.5"),
         ("junction-tip-regressions", "Mickey_Mouse"))


def load(root, mode, family, case):
    path = root / f"circular-splice-direct-{mode}" / family / case / "curvature-back"
    events = [json.loads(line) for line in path.with_suffix(".jsonl").read_text().splitlines()]
    return groups(events), path.with_suffix(".svg")


def key(fit):
    return tuple(sorted(map(tuple, fit["points"])))


def maximum_difference(a, b):
    return max(abs(x - y) for pa, pb in zip(a, b) for x, y in zip(pa, pb))


def curve_points(controls, count=257):
    a, b, c, d = np.asarray(controls, dtype=float)
    t = np.linspace(0.0, 1.0, count)[:, None]
    return ((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b +
            3 * (1 - t) * t ** 2 * c + t ** 3 * d)


def directed_curve_distance(points, polyline):
    a, b = polyline[:-1], polyline[1:]
    vector = b - a
    denominator = np.sum(vector * vector, axis=1)
    denominator[denominator == 0] = 1.0
    displacement = points[:, None, :] - a[None, :, :]
    t = np.clip(np.sum(displacement * vector[None, :, :], axis=2) /
                denominator[None, :], 0.0, 1.0)
    closest = a[None, :, :] + t[:, :, None] * vector[None, :, :]
    return float(np.sqrt(np.sum((points[:, None, :] - closest) ** 2, axis=2).min(axis=1)).max())


def curve_locus_distance(a, b):
    pa, pb = curve_points(a), curve_points(b)
    return max(directed_curve_distance(pa, pb), directed_curve_distance(pb, pa))


def retraction_decision(controls):
    a, b, c, d = controls
    def angle(vector):
        length = math.hypot(*vector)
        if length == 0:
            return math.nan
        value = math.acos(max(-1.0, min(1.0, vector[0] / length)))
        return -value if math.copysign(1.0, vector[1] / length) < 0 else value
    def difference(x, y):
        if x > y:
            y += 2 * math.pi
        value = y - x
        return value - 2 * math.pi if value > math.pi else value
    da = [a[j] - d[j] for j in (0, 1)]
    ab = [b[j] - a[j] for j in (0, 1)]
    bc = [c[j] - b[j] for j in (0, 1)]
    dab = difference(angle(da), angle(ab))
    abc = difference(angle(ab), angle(bc))
    return {"dab_rad": dab, "abc_rad": abc,
            "opposite_signs": (math.copysign(1.0, dab) > 0) !=
                              (math.copysign(1.0, abc) > 0)}


def winding(points):
    return sum(p[0] * q[1] - q[0] * p[1]
               for p, q in zip(points, points[1:] + points[:1]))


def svg_meta(path):
    root = ET.parse(path).getroot()
    paths = [element for element in root.iter() if element.tag.endswith("path")]
    return {"path_count": len(paths),
            "fill_rules": sorted({element.get("fill-rule", "nonzero(default)") for element in paths})}


def compare(root, output):
    rows = []
    for family, case in CASES:
        forward, forward_svg = load(root, "forward-zero", family, case)
        reverse, reverse_svg = load(root, "reverse-zero", family, case)
        assert len(forward) == len(reverse)
        case_rows = []
        for index, (f, r) in enumerate(zip(forward, reverse)):
            fpoints, rpoints = f["smooth"]["points"], r["smooth"]["points"]
            fcuts = sorted(tuple(point) for point, flag in zip(fpoints, f["smooth"]["cuts"]) if flag)
            rcuts = sorted(tuple(point) for point, flag in zip(rpoints, r["smooth"]["cuts"]) if flag)
            matches = defaultdict(list)
            for item in r["fits"]:
                matches[key(item)].append(item)
            segments = []
            for segment_index, fit in enumerate(f["fits"]):
                candidates = matches[key(fit)]
                if not candidates:
                    segments.append({"segment": segment_index, "stage": "segment_samples_not_equivalent"})
                    continue
                other = candidates.pop()
                samples_reverse_exact = fit["points"] == list(reversed(other["points"]))
                raw_delta = maximum_difference(fit["raw_controls"], list(reversed(other["raw_controls"])))
                final_delta = maximum_difference(fit["controls"], list(reversed(other["controls"])))
                raw_locus_delta = (curve_locus_distance(fit["raw_controls"], other["raw_controls"])
                                   if raw_delta > 1e-8 else 0.0)
                final_locus_delta = (curve_locus_distance(fit["controls"], other["controls"])
                                     if final_delta > 1e-8 else 0.0)
                stage = ("segment_sample_order" if not samples_reverse_exact else
                         "raw_bezier_controls" if raw_delta > 1e-8 else
                         "control_retraction" if final_delta > 1e-8 else "equivalent_geometry")
                segments.append({"segment": segment_index, "stage": stage,
                                 "samples": len(fit["points"]),
                                 "samples_reverse_exact": samples_reverse_exact,
                                 "raw_control_max_delta": raw_delta,
                                 "final_control_max_delta": final_delta,
                                 "raw_curve_locus_delta": raw_locus_delta,
                                 "final_curve_locus_delta": final_locus_delta,
                                 "returned_curves_forward": fit["returned_curves"],
                                 "returned_curves_reverse": other["returned_curves"],
                                 "forward_retraction_test": retraction_decision(fit["raw_controls"]),
                                 "reverse_retraction_test": retraction_decision(other["raw_controls"]),
                                 "forward_points": fit["points"],
                                 "forward_raw_controls": fit["raw_controls"],
                                 "reverse_raw_controls_reoriented": list(reversed(other["raw_controls"])),
                                 "forward_controls": fit["controls"],
                                 "reverse_controls_reoriented": list(reversed(other["controls"]))})
            case_rows.append({"contour": index, "output": f.get("output"),
                              "polygon_exact": f["polygon"] == r["polygon"],
                              "same_physical_samples": sorted(map(tuple, fpoints)) == sorted(map(tuple, rpoints)),
                              "same_physical_cuts": fcuts == rcuts,
                              "winding_forward": winding(fpoints),
                              "winding_reverse": winding(rpoints),
                              "segments_forward": len(f["fits"]),
                              "segments_reverse": len(r["fits"]),
                              "segments": segments})
        rows.append({"family": family, "case": case, "contours": case_rows,
                     "forward_svg": svg_meta(forward_svg),
                     "reverse_svg": svg_meta(reverse_svg),
                     "svg_byte_exact": forward_svg.read_bytes() == reverse_svg.read_bytes()})
    report = {"rows": rows}
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    for row in rows:
        counts = defaultdict(int)
        for contour in row["contours"]:
            for segment in contour["segments"]:
                counts[segment["stage"]] += 1
        print(row["case"], dict(counts), flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    compare(args.root, args.output)
