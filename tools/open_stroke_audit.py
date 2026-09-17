"""Audit saved open-stroke reports, including explicitly bounded cow ROIs.

The grayscale selectors below measure loss in diagnostic regions only. They
are not production rules or a general visual-fidelity metric.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from tools.local_split_acceptance import failures


def run(root, output, continuity=False, junctions=False, contact_tip=False):
    if output.exists():
        raise FileExistsError(output)
    prefix, previous = ("continuity", "ribbon") if continuity else ("ribbon", "guard-barrier")
    comparators = ("barrier", "ribbon") if continuity else ("barrier",)
    modes = ("barrier", "ribbon", "support", "union") if continuity else (
        "barrier", "chain", "ring", "open", "ribbon2", "ribbon")
    if junctions:
        prefix, previous = 'junction', 'continuity'
        comparators = ('barrier','ribbon','support','union')
        modes = (*comparators,'anchor','contact-run')
    if contact_tip:
        prefix, previous = 'junction-tip', 'junction'
        comparators = ('barrier','ribbon','support','union','anchor','contact-run')
        modes = (*comparators,'contact-tip')
    paths = [root / f"{prefix}-{name}/report.json" for name in ("geometry", "counterexamples", "stress")]
    rows = [r for p in paths for r in json.loads(p.read_text())["rows"]]
    assert len(rows) == 54 and all(r["native_equals_control"] for r in rows)
    assert all(v["uncovered_raster_pixels"] == 0 for r in rows for v in r["variants"].values())
    for kind in ("geometry", "counterexamples", "stress"):
        for mode in comparators:
            sources = list((root / f"{prefix}-{kind}").glob(f"*/{mode}.svg"))
            assert len(sources) == {"geometry":24,"counterexamples":18,"stress":12}[kind]
            for source in sources:
                assert source.read_bytes() == (root / f"{previous}-{kind}" / source.parent.name / source.name).read_bytes()
    real_path = root / f"{prefix}-regressions/report.json"
    real = json.loads(real_path.read_text())
    assert len(real['rows']) == 12
    assert real["production_stages_identical"] == 36
    assert all(r["variants"]["native-probe"]["render_equals_control"] for r in real["rows"])
    assert all(v["segmented_coverage_identical"] for r in real["rows"]
               for name, v in r["variants"].items() if name != "control")
    if continuity or junctions or contact_tip:
        for row in real['rows']:
            for mode in comparators:
                for suffix in ('.svg','.rgba'):
                    name = mode+suffix
                    assert (root/f'{prefix}-regressions'/row['case']/name).read_bytes() == (
                        root/f'{previous}-regressions'/row['case']/name).read_bytes()
    directory = root / f"{prefix}-regressions/vaca"
    with Image.open(directory / "prepared.png") as image:
        width, height = image.size
    assert (width, height) == (1371, 1147), "ROIs refer to the recorded local cow sample"
    def pixels(name):
        return np.frombuffer((directory / f"{name}.rgba").read_bytes(), np.uint8).reshape(height,width,4)
    reference = pixels("native-probe")
    def gray_mask(array):
        rgb = array[:,:,:3].astype(np.int16)
        return (rgb.min(axis=2)>180) & (rgb.max(axis=2)<245) & (np.ptp(rgb,axis=2)<6)
    rois = {}
    for name, (left,top,right,bottom) in {
        "left_face": (230,500,310,750), "right_face": (990,500,1075,750)
    }.items():
        mask = gray_mask(reference[top:bottom,left:right])
        rois[name] = dict(box=[left,top,right,bottom], control_gray_pixels=int(mask.sum()), variants={})
        for mode in modes:
            actual = gray_mask(pixels(mode)[top:bottom,left:right])
            rois[name]["variants"][mode] = dict(lost_control_gray_pixels=int(np.count_nonzero(mask & ~actual)))
    result = dict(controlled_cases=54, native_controls_exact=True, previous_barrier_exact=True,
                  previous_comparators=list(comparators),
                  production_stages_identical=36, controlled_and_real_coverage_preserved=True,
                  acceptance={mode:failures(paths,mode) for mode in modes}, cow_rois=rois,
                  report_hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [*paths,real_path]},
                  note="ROI retention is not whole-image fidelity or backend acceptance.")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--continuity", action="store_true")
    parser.add_argument("--junctions", action="store_true")
    parser.add_argument("--contact-tip", action="store_true")
    args = parser.parse_args()
    result = run(args.root, args.output, args.continuity, args.junctions, args.contact_tip)
    print(json.dumps(result["cow_rois"], indent=2))
    print("Candidate failures:", {k:len(v) for k,v in result["acceptance"].items()})
