"""Read-only diagnostic of color interventions in the protected seam cases."""
import argparse
from collections import Counter
import json
from pathlib import Path

from tools.backend_probe.inspect import probe


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--wasm", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    families = ("junction-tip-geometry",)
    rows = []
    for family in families:
        prior = json.loads((args.root / family / "report.json").read_text())["rows"]
        for previous in prior:
            if previous["scene"] != "seam" or previous["phase"] != 0.5:
                continue
            case = previous["case"]
            old = args.root / family / case
            size = int(previous["size"])
            stem = args.output / case
            probe(args.node, args.wasm, old / "input.rgba", (size,size),
                  previous["preprocessing"]["filter_speckle"], stem,
                  "local-guard-contact-tip-color", watch=0, context=True,
                  contour_guard="hole-run-relative", curve_anchor=True, color_ratio=2)
            events = [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]
            changes = [e for e in events if e["event"] == "color_reassignment"]
            contacts = {e["from"]:e for e in events if e["event"] == "local_contact"}
            groups = Counter(e["source"] for e in changes)
            contexts = {}
            for source in groups:
                detailed = args.output / f"{case}-source-{source}"
                probe(args.node, args.wasm, old / "input.rgba", (size,size),
                      previous["preprocessing"]["filter_speckle"], detailed,
                      "local-guard-contact-tip-color", watch=0, context=True,
                      contour_guard="hole-run-relative", curve_anchor=True,
                      color_ratio=2, trace_source=source)
                traced = [json.loads(line) for line in detailed.with_suffix(".jsonl").read_text().splitlines()]
                contexts[source] = next(e for e in traced if e.get("event") == "context"
                                        and e.get("stage") == "proposal" and e.get("source") == source)["regions"]
            rows.append(dict(case=case, changed=len(changes), sources=dict(groups),
                             changes=changes, regions=contexts,
                             protected={str(k):v for k,v in contacts.items() if k in groups}))
            print(case, dict(groups), "protected", {k:v["protected_count"] for k,v in contacts.items() if k in groups}, flush=True)
    (args.output / "report.json").write_text(json.dumps(dict(rows=rows), indent=2), encoding="utf-8")
