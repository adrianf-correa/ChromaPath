"""Ablation: identical partition, raw pixel contours versus spline fitting.

Pixel contours are only a causal diagnostic, not a proposed production setting.
"""
import argparse
import json
from pathlib import Path

from tools.backend_probe.inspect import probe
from tools.fringe_experiment import fringe_metrics
from tools.geometry_experiment import render, read_labels
from tools.local_split_metrics import topology


def run(source, output, node, wasm):
    output.mkdir(parents=True, exist_ok=False)
    rows, jobs = [], []
    for size in (96, 192, 384):
        for phase in (0., .5):
            case = f"seam-{size}-phase{phase:g}"
            directory = output / case
            directory.mkdir()
            rgba = source / case / "input.rgba"
            for name, mode in (("pixel", "pixel"), ("spline", None)):
                stem = directory / name
                probe(node, wasm, rgba, (size,size), 4, stem, "local-long", trace_mode=mode)
                jobs.append(dict(input=str(stem.with_suffix(".svg").resolve()),
                                 output=str(stem.with_suffix(".png").resolve()), scale=4))
            assert (directory / "pixel.rgba").read_bytes() == (directory / "spline.rgba").read_bytes()
            rows.append(dict(case=case, size=size, phase=phase, identical_segmentation=True))
    renderer = render(node, output, "contours", jobs)
    for row in rows:
        row["variants"] = {}
        for name in ("pixel", "spline"):
            labels = read_labels(output / row["case"] / f"{name}.png")
            row["variants"][name] = dict(fringe=fringe_metrics(labels, row["size"], row["phase"], 4),
                                         topology=topology(labels))
        print(row["case"], {k:sum(v["foreign_area_px"] for v in s["fringe"].values())
                            for k,s in row["variants"].items()}, flush=True)
    (output / "report.json").write_text(json.dumps(dict(rows=rows, renderer=renderer), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--wasm", type=Path, required=True)
    args = parser.parse_args()
    run(args.source, args.output, args.node, args.wasm)
