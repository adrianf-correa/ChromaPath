"""Trace a clean seam mask through contour modes and SVG paint order.

Diagnostic fixture coordinates are used only for measurement, never for a
backend decision. The production VTracer package is not replaced.
"""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

from tools.backend_probe.inspect import probe
from tools.fringe_experiment import fringe_metrics
from tools.geometry_experiment import read_labels, render
from tools.geometry_fixtures import PALETTE
from tools.local_split_metrics import topology

ET.register_namespace("", "http://www.w3.org/2000/svg")


def prefix_svg(root, elements, count):
    target = ET.Element(root.tag, root.attrib)
    target.extend(elements[:count])
    return ET.tostring(target, encoding="unicode")


def run(root, output, node, wasm):
    output.mkdir(parents=True, exist_ok=False)
    jobs, rows = [], []
    for size in (96, 192, 384):
        for phase in (0., .5):
            case = f"seam-{size}-phase{phase:g}"
            prior = root / "junction-tip-geometry" / case
            directory = output / case
            directory.mkdir()
            paths = {}
            for mode in ("pixel", "staircase", "polygon", "smooth", "spline", "guard-run", "guard-hole-run", "guard-hole-run-relative", "anchor", "guard-relative-anchor"):
                stem = directory / mode
                raw = probe(node, wasm, prior / "input.rgba", (size, size), 4,
                            stem, "local-guard-contact-tip", 0,
                            trace_mode=mode if mode in ("pixel", "staircase", "polygon", "smooth") else None,
                            contour_guard=("hole-run-relative" if mode == "guard-relative-anchor"
                                           else mode.removeprefix("guard-") if mode.startswith("guard-") else False),
                            curve_anchor=mode in ("anchor", "guard-relative-anchor"))
                assert stem.with_suffix(".rgba").read_bytes() == (prior / "contact-tip.rgba").read_bytes()
                if mode == "spline":
                    assert stem.with_suffix(".svg").read_bytes() == (prior / "contact-tip.svg").read_bytes()
                svg_root = ET.fromstring(raw)
                elements = list(svg_root)
                paths[mode] = elements
                for count in range(1, len(elements) + 1):
                    prefix = directory / f"{mode}-prefix-{count}.svg"
                    prefix.write_text(prefix_svg(svg_root, elements, count), encoding="utf-8")
                    jobs.append(dict(input=str(prefix.resolve()),
                                     output=str((directory / f"{mode}-prefix-{count}.png").resolve()), scale=4))
            rows.append(dict(case=case, size=size, phase=phase,
                             paths={mode: len(elements) for mode, elements in paths.items()},
                             input_sha256=hashlib.sha256((prior / "input.rgba").read_bytes()).hexdigest()))
    renderer = render(node, output, "prefixes", jobs)
    for row in rows:
        directory = output / row["case"]
        row["stages"] = {}
        for mode, length in row["paths"].items():
            prefix_metrics = []
            for count in range(1, length + 1):
                labels = read_labels(directory / f"{mode}-prefix-{count}.png")
                prefix_metrics.append(dict(count=count,
                                           fringe=fringe_metrics(labels, row["size"], row["phase"], 4),
                                           topology=topology(labels)))
            row["stages"][mode] = prefix_metrics
            final = prefix_metrics[-1]
            print(row["case"], mode, len(prefix_metrics), final["fringe"], flush=True)
    report = dict(wasm_sha256=hashlib.sha256(wasm.read_bytes()).hexdigest(),
                  source_mask_exact=True, spline_svg_exact=True,
                  renderer=renderer, rows=rows)
    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--wasm", type=Path, required=True)
    args = parser.parse_args()
    run(args.root, args.output, args.node, args.wasm)
