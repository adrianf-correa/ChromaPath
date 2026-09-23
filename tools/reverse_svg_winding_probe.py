"""Reverse closed SVG cubic subpaths without changing their geometric locus."""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

from tools.geometry_experiment import render
from tools.splice_direction_audit import CASES


TOKEN = re.compile(r"[MCZ]|[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?")


def reverse_closed_cubics(data):
    tokens = TOKEN.findall(data)
    result = []
    position = 0
    cycles = 0
    while position < len(tokens):
        assert tokens[position] == "M", tokens[position]
        start = tokens[position + 1:position + 3]
        here = start
        position += 3
        segments = []
        while tokens[position] != "Z":
            assert tokens[position] == "C", tokens[position]
            c1 = tokens[position + 1:position + 3]
            c2 = tokens[position + 3:position + 5]
            end = tokens[position + 5:position + 7]
            segments.append((here, c1, c2, end))
            here = end
            position += 7
        assert tuple(map(float, here)) == tuple(map(float, start)), (here, start)
        position += 1
        output = ["M", *start]
        for original_start, c1, c2, end in reversed(segments):
            output.extend(("C", *c2, *c1, *original_start))
        output.append("Z")
        result.extend(output)
        cycles += 1
    return " ".join(result), cycles


def run(root, output, node):
    output.mkdir(parents=True, exist_ok=False)
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    jobs = []
    rows = []
    for family, case in CASES:
        source = root / "circular-splice-direct-forward-zero" / family / case / "curvature-back.svg"
        tree = ET.parse(source)
        count = 0
        for element in tree.getroot().iter():
            if not element.tag.endswith("path"):
                continue
            data, cycles = reverse_closed_cubics(element.attrib["d"])
            element.attrib["d"] = data
            count += cycles
        folder = output / case
        folder.mkdir()
        modified = folder / "winding-reversed.svg"
        tree.write(modified, encoding="utf-8", xml_declaration=True)
        png = folder / "winding-reversed.png"
        jobs.append({"input": str(modified.resolve()), "output": str(png.resolve()), "scale": 4})
        rows.append({"family": family, "case": case, "closed_subpaths_reversed": count,
                     "source_png": str(source.with_suffix(".png")), "png": str(png)})
    render(node, output, "winding-only", jobs)
    for row in rows:
        a = np.asarray(Image.open(row["source_png"]).convert("RGB"), dtype=np.int16)
        b = np.asarray(Image.open(row["png"]).convert("RGB"), dtype=np.int16)
        delta = np.abs(a - b).max(axis=2)
        row["render_exact"] = bool(np.array_equal(a, b))
        row["changed_pixels_rgb_gt8"] = int(np.count_nonzero(delta > 8))
        print(row["case"], row["closed_subpaths_reversed"], row["changed_pixels_rgb_gt8"], flush=True)
    (output / "report.json").write_text(json.dumps({"rows": rows}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    args = parser.parse_args()
    run(args.root, args.output, args.node)
