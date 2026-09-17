"""Strict acceptance gate for local partition geometry/counterexample reports.

Returns 1 for rejected candidates. Green unit tests are not backend acceptance.
"""
import argparse
import json
from pathlib import Path


def failures(reports, variant):
    result = []
    for path in reports:
        for row in json.loads(path.read_text())["rows"]:
            control, candidate = row["variants"]["control"], row["variants"][variant]
            reasons = []
            if candidate["uncovered_raster_pixels"]:
                reasons.append("uncovered raster pixels")
            for stage in ("segmented_topology", "rendered_topology"):
                reference = row["reference_topology"]
                # Removing the erroneous coral ring also removes its false hole:
                # compare against the known reference, not blanket equality.
                if any(abs(candidate[stage][label][measure] - reference[label][measure]) >
                       abs(control[stage][label][measure] - reference[label][measure])
                       for label in ("1", "2") for measure in ("components", "holes")):
                    reasons.append(stage)
            if sum(v["foreign_area_px"] for v in candidate.get("fringe", {}).values()) > 0:
                reasons.append("foreign coral after tracing")
            a, b = control["silhouette"]["boundary_max_px"], candidate["silhouette"]["boundary_max_px"]
            if b is None or (a is not None and b > a + 1e-6):
                reasons.append("silhouette maximum worsened")
            if any(candidate["local"][region]["uncovered_area_px"] > stats["uncovered_area_px"]
                   for region, stats in control["local"].items()):
                reasons.append("local feature coverage worsened")
            if reasons:
                result.append(dict(case=row["case"], reasons=reasons))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", nargs="+", type=Path)
    parser.add_argument("--variant", choices=("geodesic", "contact", "long", "adjacent", "span", "diagonal", "barrier", "chain", "ring", "open", "ribbon", "ribbon2", "support", "union", "anchor", "contact-run", "contact-tip", "contour-guard"), required=True)
    args = parser.parse_args()
    rejected = failures(args.reports, args.variant)
    print(json.dumps(dict(accepted=not rejected, failures=rejected), indent=2))
    raise SystemExit(bool(rejected))
