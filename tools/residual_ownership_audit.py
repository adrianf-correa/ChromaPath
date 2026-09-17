"""Read-only ownership snapshots for causally isolated remaining split sources."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from tools.backend_probe.inspect import probe


FAMILIES = {
    "arcs-192-phase0": "junction-tip-geometry",
    "thin-neck-192-phase0.5": "junction-tip-counterexamples",
    "curved-stroke-384-phase0": "junction-tip-stress",
}


def bbox(points, width):
    if not points:
        return None
    return [min(p % width for p in points), min(p // width for p in points),
            max(p % width for p in points), max(p // width for p in points)]


def run(root, ablation, output, node, wasm):
    output.mkdir(parents=True, exist_ok=False)
    previous = json.loads(ablation.read_text(encoding="utf-8"))["rows"]
    rows = []
    for case, family in FAMILIES.items():
        old = root / family / case
        checks = [row for row in previous if row["case"] == case]
        control = next(row for row in checks if row["variant"] == "control")
        causal = [row for row in checks if row["skipped_source"] is not None and
                  row["svg_sha256"] == control["svg_sha256"] and
                  row["rgba_sha256"] == control["rgba_sha256"]]
        assert len(causal) == 1, (case, causal)
        source_id = causal[0]["skipped_source"]  # diagnostic ID, never a rule
        size = int(next(row for row in checks if row["variant"] == "contact-tip")["size"])
        filter_speckle = next(row for row in json.loads((root / family / "report.json").read_text())["rows"]
                              if row["case"] == case)["preprocessing"]["filter_speckle"]
        directory = output / case
        directory.mkdir()
        stem = directory / "contact-tip-context"
        probe(node, wasm, old / "input.rgba", (size, size), filter_speckle,
              stem, "local-guard-contact-tip", watch=0, context=True,
              trace_source=source_id)
        for suffix in (".svg", ".rgba"):
            assert stem.with_suffix(suffix).read_bytes() == (old / f"contact-tip{suffix}").read_bytes()
        events = [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]
        context = [e for e in events if e["event"] == "context" and e["source"] == source_id]
        assert context and all(e["source_complete"] for e in context), case
        masks = {name: np.frombuffer((old / f"{name}.rgba").read_bytes(), dtype=np.uint8)
                 .reshape(size * size, 4) for name in ("control", "contact-tip")}
        source_points = [p for p,_ in context[0]["source_points"]]
        source_view = {}
        for stage in context:
            points = stage["source_points"]
            source_view[stage["stage"]] = dict(
                whole_target=stage["whole_target"], deepen=stage["deepen"],
                source_count=len(points), source_bbox=bbox([p for p,_ in points], size),
                assignments=dict(sorted(Counter(to for _,to in points).items())),
                regions=stage["regions"], source_points=points)
        diff = np.any(masks["control"] != masks["contact-tip"], axis=1)
        changed = np.nonzero(diff)[0].tolist()
        row = dict(case=case, family=family, causal_source=source_id,
                   context=source_view, source_bbox=bbox(source_points, size),
                   changed_pixels_total=len(changed), changed_bbox=bbox(changed, size),
                   changed_source_pixels=sum(bool(diff[p]) for p in source_points),
                   source_pixel_values=[dict(pixel=p,
                                             before=masks["control"][p].tolist(),
                                             after=masks["contact-tip"][p].tolist())
                                        for p in source_points])
        rows.append(row)
        print(case, "source", source_id, "ownership", {k:v["assignments"] for k,v in source_view.items()},
              "changed", len(changed), flush=True)
    result = dict(rows=rows, source_probe_exact=True)
    (output / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--ablation", type=Path, default=Path("outputs/backend-investigation/residual-split-ablation/report.json"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--wasm", type=Path, required=True)
    args = parser.parse_args()
    run(args.root, args.ablation, args.output, args.node, args.wasm)
