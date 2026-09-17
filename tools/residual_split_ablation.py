"""Diagnostic single-source ablations for remaining gates; IDs never form a rule."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from src.svg_postprocess import simplify_svg_colors
from tools.backend_probe.inspect import probe
from tools.geometry_experiment import read_labels, render
from tools.geometry_metrics import geometry_metrics, palette_labels
from tools.geometry_fixtures import PALETTE, SCENES as GEOMETRY_SCENES
from tools.local_split_fixtures import SCENES as COUNTER_SCENES, GUARD_SCENES
from tools.local_split_metrics import topology
from tools.residual_stage_audit import CASES


def run(root, output, node, wasm):
    output.mkdir(parents=True, exist_ok=False)
    jobs, rows = [], []
    for family, case, scenes in CASES:
        old = root / family / case
        directory = output / case
        directory.mkdir()
        previous = next(row for row in json.loads((root / family / "report.json").read_text())["rows"]
                        if row["case"] == case)
        size, phase, scene = int(previous["size"]), float(previous["phase"]), previous["scene"]
        earlier_events = [json.loads(line) for line in (old / "contact-tip.jsonl").read_text().splitlines()]
        sources = [e["from"] for e in earlier_events if e["event"] == "local_split"]
        assert sources and len(sources) == len(set(sources))
        choices = [("control", "", None), ("contact-tip", "local-guard-contact-tip", None)]
        choices += [(f"skip-{source}", "local-guard-contact-tip", source) for source in sources]
        for name, patch, skip_source in choices:
            stem = directory / name
            raw = probe(node, wasm, old / "input.rgba", (size, size),
                        int(previous["preprocessing"]["filter_speckle"]), stem,
                        patch, watch=0, context=True, skip_source=skip_source)
            if skip_source is None:
                assert stem.with_suffix(".svg").read_bytes() == (old / f"{name}.svg").read_bytes()
                assert stem.with_suffix(".rgba").read_bytes() == (old / f"{name}.rgba").read_bytes()
            final = simplify_svg_colors(raw)[0]
            final_path = directory / f"{name}-final.svg"
            final_path.write_text(final, encoding="utf-8")
            events = [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]
            intervention = [e for e in events if e["event"] == "context_intervention"]
            if skip_source is not None:
                assert len(intervention) == 1 and intervention[0]["source"] == skip_source
            pixels = np.frombuffer(stem.with_suffix(".rgba").read_bytes(), dtype=np.uint8).reshape(size,size,4)
            row = dict(case=case, family=family, scene=scene, size=size, phase=phase,
                       variant=name, skipped_source=skip_source, input_sha256=hashlib.sha256((old / "input.rgba").read_bytes()).hexdigest(),
                       svg_sha256=hashlib.sha256(raw.encode()).hexdigest(),
                       rgba_sha256=hashlib.sha256(pixels.tobytes()).hexdigest(),
                       earlier_split_sources=sources,
                       decisions=[e for e in events if e["event"] in ("local_split", "local_veto", "local_contact")],
                       context=[{k:v for k,v in e.items() if k not in ("cells", "regions", "source_points")}
                                for e in events if e["event"] == "context" and e.get("source") == skip_source],
                       interventions=intervention,
                       segmentation_topology=topology(palette_labels(pixels[:,:,:3], PALETTE)),
                       uncovered_raster_pixels=int(np.count_nonzero(pixels[:,:,3] == 0)))
            rows.append(row)
            jobs.append(dict(input=str(final_path.resolve()), output=str((directory / f"{name}-final.png").resolve()), scale=4))
            print("Traced ablation", case, name, flush=True)
    renderer = render(node, output, "ablation", jobs)
    for row in rows:
        old = root / row["family"] / row["case"]
        directory = output / row["case"]
        reference = read_labels(old / "reference.png")
        actual = read_labels(directory / f"{row['variant']}-final.png")
        stats = geometry_metrics(reference, actual, 4)
        row.update(stats)
        row["rendered_topology"] = topology(actual)
        scenes = next(s for f,c,s in CASES if c == row["case"])
        row["local"] = {}
        for name, box in scenes[row["scene"]]["regions"].items():
            left, top, right, bottom = [round((v * row["size"] / 192 + row["phase"]) * 4)
                                        for v in box]
            ref_roi, act_roi = reference[top:bottom, left:right], actual[top:bottom, left:right]
            row["local"][name] = dict(uncovered_area_px=float(np.count_nonzero((ref_roi != 0) & (act_roi == 0)) / 16),
                                      mismatch_area_px=float(np.count_nonzero(ref_roi != act_roi) / 16))
        if row["variant"] in ("control", "contact-tip"):
            assert ((directory / f"{row['variant']}-final.svg").read_bytes() ==
                    (old / f"{row['variant']}-final.svg").read_bytes())
        print("Measured ablation", row["case"], row["variant"], row["silhouette"]["boundary_max_px"], row["local"], flush=True)
    result = dict(wasm_sha256=hashlib.sha256(wasm.read_bytes()).hexdigest(), renderer=renderer, rows=rows)
    (output / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--wasm", type=Path, required=True)
    args = parser.parse_args()
    run(args.root, args.output, args.node, args.wasm)
