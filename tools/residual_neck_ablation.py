"""Diagnostic one-pixel ownership ablation at the isolated neck decision."""
import argparse
import json
from pathlib import Path

import numpy as np

from src.svg_postprocess import simplify_svg_colors
from tools.backend_probe.inspect import probe
from tools.geometry_experiment import read_labels, render
from tools.geometry_metrics import geometry_metrics
from tools.local_split_fixtures import SCENES


def run(root, ownership, output, node, wasm):
    output.mkdir(parents=True, exist_ok=False)
    record = next(r for r in json.loads(ownership.read_text())["rows"]
                  if r["case"] == "thin-neck-192-phase0.5")
    old = root / record["family"] / record["case"]
    previous = next(r for r in json.loads((root / record["family"] / "report.json").read_text())["rows"]
                    if r["case"] == record["case"])
    size, phase = int(previous["size"]), float(previous["phase"])
    source = record["causal_source"]
    white = record["context"]["accepted"]["whole_target"]
    changed = [r["pixel"] for r in record["source_pixel_values"] if r["before"] != r["after"]]
    assert len(changed) == 2
    jobs, rows = [], []
    for pixel in changed:
        stem = output / f"reassign-{pixel}"
        raw = probe(node, wasm, old / "input.rgba", (size,size),
                    previous["preprocessing"]["filter_speckle"], stem,
                    "local-guard-contact-tip", watch=0, context=True,
                    reassign_contact=(source,pixel,white))
        events = [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]
        interventions = [e for e in events if e["event"] == "contact_reassignment"]
        assert len(interventions) == 1 and interventions[0]["pixel"] == pixel
        final = simplify_svg_colors(raw)[0]
        final_path = output / f"reassign-{pixel}-final.svg"
        final_path.write_text(final,encoding="utf-8")
        jobs.append(dict(input=str(final_path.resolve()),output=str((output / f"reassign-{pixel}-final.png").resolve()),scale=4))
        rows.append(dict(pixel=pixel,intervention=interventions[0]))
    renderer = render(node,output,"neck",jobs)
    reference = read_labels(old / "reference.png")
    for row in rows:
        actual = read_labels(output / f"reassign-{row['pixel']}-final.png")
        row.update(geometry_metrics(reference,actual,4))
        row["local"] = {}
        for region,box in SCENES[previous["scene"]]["regions"].items():
            left,top,right,bottom = [round((v*size/192+phase)*4) for v in box]
            a,b = reference[top:bottom,left:right],actual[top:bottom,left:right]
            row["local"][region] = dict(uncovered_area_px=float(np.count_nonzero((a!=0)&(b==0))/16),
                                         mismatch_area_px=float(np.count_nonzero(a!=b)/16))
        print(row["pixel"],row["silhouette"]["boundary_max_px"],row["local"],flush=True)
    result = dict(renderer=renderer,source=source,target=white,rows=rows)
    (output / "report.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("outputs/backend-investigation"))
    parser.add_argument("--ownership",type=Path,default=Path("outputs/backend-investigation/residual-ownership-audit/report.json"))
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--node",required=True)
    parser.add_argument("--wasm",type=Path,required=True)
    args = parser.parse_args()
    run(args.root,args.ownership,args.output,args.node,args.wasm)
