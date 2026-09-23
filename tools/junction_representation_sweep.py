"""Trace curvature-back decisions across all saved controlled and real cases."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

from tools.backend_probe.inspect import probe
from tools.junction_stability_probe import groups


FAMILIES = ("junction-tip-geometry", "junction-tip-counterexamples",
            "junction-tip-stress", "junction-tip-regressions")


def point_at(group, index):
    return [round(float(value), 9) for value in group["smooth"]["points"][index]]


def run(root, output, node, wasm, representation, splice_mode=None, only=()):
    output.mkdir(parents=True, exist_ok=False)
    rows = []
    for family in FAMILIES:
        source = root/family
        prior_rows = json.loads((source/"report.json").read_text(encoding="utf-8"))["rows"]
        for prior in prior_rows:
            case = prior["case"]
            if only and case not in only:
                continue
            old = source/case
            if "size" in prior:
                size = (int(prior["size"]), int(prior["size"]))
            else:
                with Image.open(old/"prepared.png") as image:
                    size = image.size
            target = output/family/case
            target.mkdir(parents=True)
            stem = target/"curvature-back"
            probe(node, wasm, old/"input.rgba", size,
                  int(prior["preprocessing"]["filter_speckle"]), stem,
                  patch="local-guard-contact-tip", watch=0, fit_trace=True,
                  contour_guard="hole-run-relative", curve_anchor=not splice_mode,
                  fit_variant="curvature-back" if not splice_mode else None,
                  fit_representation=representation, splice_mode=splice_mode)
            events = [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]
            parsed = groups(events)
            decisions = []
            for group_index, group in enumerate(parsed):
                for event in group["edits"]:
                    decisions.append({
                        "group": group_index,
                        "output": group.get("output"),
                        "removed": point_at(group, event["removed"]),
                        "replacement": point_at(group, event["replacement"]),
                        "end": point_at(group, event["end"]),
                    })
            cuts = [[list(event["point"]) for event in group["turns"] if event["cut"]]
                    for group in parsed]
            rows.append({"family": family, "case": case, "decisions": decisions,
                         "raw_cut_points_by_contour": cuts})
            if decisions:
                print(representation, family, case, len(decisions), flush=True)
    result = {"wasm_sha256": hashlib.sha256(wasm.read_bytes()).hexdigest(),
              "representation": representation, "splice_mode": splice_mode,
              "cases": len(rows), "rows": rows}
    (output/"report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--wasm", type=Path, required=True)
    parser.add_argument("--representation", required=True)
    parser.add_argument("--splice-mode", choices=("lex", "max-turn"))
    parser.add_argument("--only", nargs="*", default=())
    args = parser.parse_args()
    run(args.root, args.output, args.node, args.wasm, args.representation,
        args.splice_mode, args.only)
