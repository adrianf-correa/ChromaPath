"""Reproduce two observed losses and two controls; dump local merge context.

Case-specific coordinates belong only to this diagnostic, never to the backend.
Uses unchanged prepared inputs from the preceding stroke-guard experiment.
"""
import argparse
import json
from pathlib import Path

from PIL import Image

from tools.backend_probe.inspect import probe


CASES = {
    "thin-lines": ("guard-barrier-counterexamples/thin-lines-384-phase0.5", (164, 138), "control"),
    "vaca": ("guard-barrier-regressions/vaca", (267, 641), "native-probe"),
    "rectangle-corner": ("guard-barrier-counterexamples/thin-lines-384-phase0.5", (303, 272), "control"),
    "seam": ("guard-barrier-geometry/seam-192-phase0.5", (20, 40), "control"),
}


def summary(event):
    regions = {r["id"]: r for r in event["regions"]}
    p, before, after = next(cell for cell in event["cells"] if cell[0] == event["watch"])
    source = regions[event["source"]]
    return dict(stage=event["stage"], source=source, whole_target=regions[event["whole_target"]],
                watch_before=before, watch_after=after, after_region=regions[after],
                deepen=event["deepen"], source_complete=event["source_complete"],
                assigned_counts={str(k): sum(q[1] == k for q in event["source_points"])
                                 for k in sorted({q[1] for q in event["source_points"]})})


def run(root, output, node, wasm, modes=("control", "barrier")):
    output.mkdir(parents=True, exist_ok=False)
    rows = []
    for name, (relative, (x, y), old_control) in CASES.items():
        previous = root / relative
        directory = output / name
        directory.mkdir()
        with Image.open(previous / "prepared.png") as image:
            size = image.size
        watch = y * size[0] + x
        # Both selected cases used speckle=4 in the preceding reports.
        rows.append(dict(case=name, size=size, watch=[x, y], variants={}))
        for mode in modes:
            stem = directory / mode
            raw = probe(node, wasm, previous / "input.rgba", size, 4, stem,
                        "" if mode == "control" else f"local-guard-{mode}", watch, context=True)
            old_stem = previous / (old_control if mode == "control" else mode)
            if old_stem.with_suffix(".svg").exists():
                assert raw == old_stem.with_suffix(".svg").read_text(encoding="utf-8")
            events = [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]
            contexts = [e for e in events if e["event"] == "context"]
            result = dict(contexts=[summary(e) for e in contexts])
            pixel = stem.with_suffix(".rgba").read_bytes()[watch*4:watch*4+4]
            result["final_segmented_pixel"] = list(pixel)
            rows[-1]["variants"][mode] = result
            print(name, mode, "pixel", list(pixel), flush=True)
            for event in result["contexts"]:
                if event["stage"] in ("proposal", "accepted"):
                    print(json.dumps(event), flush=True)
    (output / "report.json").write_text(json.dumps(dict(rows=rows), indent=2), encoding="utf-8")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--wasm", type=Path, required=True)
    parser.add_argument("--modes", nargs="+", default=["control", "barrier"],
                        choices=["control", "barrier", "chain", "ring", "open", "ribbon2", "ribbon"])
    args = parser.parse_args()
    run(args.root, args.output, args.node, args.wasm, args.modes)
