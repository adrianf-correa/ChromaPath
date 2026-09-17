"""Re-run the twelve existing cases; alpha mode must run in its own process."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
import vtracer

from src.comparison import compare_vectorizations
from src.preprocess import preprocess_colors
from src.svg_analysis import analyze_svg
from src.svg_postprocess import simplify_svg_colors
from src.vectorize import preprocess_image
from tools.geometry_experiment import render
from tools.backend_probe.inspect import probe
from tools.local_split_metrics import audit_split_events


def run(baseline, output, node, control=None, local_wasm=None, guards=False, open_strokes=False,
        continuity=False, junctions=False, contact_tip=False):
    junctions = junctions or contact_tip
    reports = json.loads(baseline.read_text())["reports"]
    output.mkdir(parents=True, exist_ok=False)
    rows, jobs = [], []
    for filename, previous in reports.items():
        source = Path(filename)
        directory = output / source.stem
        directory.mkdir()
        prepared = directory / "prepared.png"
        prep = preprocess_colors(source, prepared)
        variants = {}
        if control is None:
            result = compare_vectorizations(source, directory)
            for stage, info in result.items():
                assert info["path"].read_bytes() == Path(previous[stage]["path"]).read_bytes(), (filename, stage)
            path = result["chromapath"]["path"]
            variants["control"] = dict(**analyze_svg(path), svg=str(path),
                                       sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            if local_wasm:
                image = preprocess_image(prepared)
                rgba = directory / "input.rgba"
                rgba.write_bytes(image.tobytes())
                choices = (("native-probe", ""), ("geodesic", "local-geodesic"),
                           ("contact", "local-contact"), ("long", "local-long"))
                if guards:
                    choices = (("native-probe", ""), ("long", "local-long"),
                               ("adjacent", "local-guard-adjacent"), ("span", "local-guard-span"),
                               ("diagonal", "local-guard-diagonal"), ("barrier", "local-guard-barrier"))
                if open_strokes:
                    choices = (("native-probe", ""), ("barrier", "local-guard-barrier"),
                               ("chain", "local-guard-chain"), ("ring", "local-guard-ring"),
                               ("open", "local-guard-open"), ("ribbon2", "local-guard-ribbon2"),
                               ("ribbon", "local-guard-ribbon"))
                if continuity:
                    choices = (("native-probe", ""), ("barrier", "local-guard-barrier"),
                               ("ribbon", "local-guard-ribbon"), ("support", "local-guard-support"),
                               ("union", "local-guard-union"))
                if junctions:
                    choices = (("native-probe", ""), ("barrier", "local-guard-barrier"),
                               ("ribbon", "local-guard-ribbon"), ("support", "local-guard-support"),
                               ("union", "local-guard-union"), ("anchor", "local-guard-anchor"),
                               ("contact-run", "local-guard-contact"))
                if contact_tip:
                    choices += (("contact-tip", "local-guard-contact-tip"),)
                for name, patch in choices:
                    stem = directory / name
                    raw = probe(node, local_wasm, rgba, image.size, prep["filter_speckle"], stem, patch, 0)
                    if name == "native-probe":
                        assert raw == result["prepared"]["path"].read_text(encoding="utf-8"), source
                    final = simplify_svg_colors(raw)[0]
                    path = directory / f"{name}-final.svg"
                    path.write_text(final, encoding="utf-8")
                    variants[name] = dict(**analyze_svg(path), svg=str(path),
                                         sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                         split_audit=audit_split_events(stem.with_suffix(".jsonl")))
                    variants[name]["segmented_alpha_identical"] = (
                        stem.with_suffix(".rgba").read_bytes()[3::4] ==
                        (directory / "native-probe.rgba").read_bytes()[3::4])
                    variants[name]["segmented_coverage_identical"] = all(
                        (a == 0) == (b == 0) for a, b in zip(
                            stem.with_suffix(".rgba").read_bytes()[3::4],
                            (directory / "native-probe.rgba").read_bytes()[3::4]))
        else:
            assert vtracer.__version__ == "1.0.0-alpha.3"
            image = preprocess_image(prepared)
            for clustering in ("color-cluster", "watershed"):
                config = vtracer.Config(clustering=clustering, filter_speckle=prep["filter_speckle"],
                                        color_precision=5, corner_threshold=45, optimize=0,
                                        hierarchical="stacked", mode="spline", layer_difference=16,
                                        length_threshold=4., max_iterations=10, splice_threshold=45,
                                        simplify=None, watershed_detail=128)
                config.path_precision = None
                svg = simplify_svg_colors(config.convert_pixels(image.tobytes(), *image.size))[0]
                path = directory / f"{clustering}.svg"
                path.write_text(svg, encoding="utf-8")
                variants[clustering] = dict(**analyze_svg(path), svg=str(path),
                                           sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        for name, stats in variants.items():
            jobs.append(dict(input=str(Path(stats["svg"]).resolve()),
                             output=str((directory / f"{name}.png").resolve()), scale=1))
        rows.append(dict(case=source.stem, input=str(source), preprocessing=prep, variants=variants))
        print("Compared", source.stem, {k:(v["paths"],v["colors"]) for k,v in variants.items()}, flush=True)
    renderer = render(node, output, "traces", jobs)
    if control or local_wasm:
        for row in rows:
            with Image.open((control or output) / row["case"] / "control.png") as image:
                reference = np.asarray(image.convert("RGB"), dtype=np.int16)
            for name, stats in row["variants"].items():
                with Image.open(output / row["case"] / f"{name}.png") as image:
                    actual = np.asarray(image.convert("RGB"), dtype=np.int16)
                delta = np.abs(reference - actual)
                stats["render_equals_control"] = bool(np.array_equal(reference, actual))
                stats["changed_pixels_rgb_gt8"] = int(np.count_nonzero(delta.max(axis=2) > 8))
                stats["mean_channel_difference"] = float(delta.mean())
    result = dict(rows=rows, renderer=renderer, production_stages_identical=36 if control is None else None,
                  note="Real-image differences measure change, not fidelity; no vector ground truth for local samples.")
    (output / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--control", type=Path)
    parser.add_argument("--local-wasm", type=Path)
    parser.add_argument("--guards", action="store_true")
    parser.add_argument("--open-strokes", action="store_true")
    parser.add_argument("--continuity", action="store_true")
    parser.add_argument("--junctions", action="store_true")
    parser.add_argument("--contact-tip", action="store_true")
    args = parser.parse_args()
    run(args.baseline, args.output, args.node, args.control, args.local_wasm, args.guards, args.open_strokes,
        args.continuity, args.junctions, args.contact_tip)
