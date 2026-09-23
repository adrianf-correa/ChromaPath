"""Audit the isolated long/short contour guard against saved contact-tip controls.

Reuses reference renders and measurements from the completed 54-case and
12-image experiments. Never writes to production or replaces those reports.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from src.svg_analysis import analyze_svg
from src.svg_postprocess import simplify_svg_colors
from tools.backend_probe.inspect import probe
from tools.fringe_experiment import fringe_metrics
from tools.geometry_experiment import read_labels, render
from tools.geometry_metrics import geometry_metrics, path_complexity, palette_labels
from tools.geometry_fixtures import PALETTE
from tools.local_split_fixtures import SCENES as COUNTER_SCENES, GUARD_SCENES
from tools.geometry_fixtures import SCENES as GEOMETRY_SCENES
from tools.local_split_metrics import topology


SAVED = ("junction-tip-geometry", "junction-tip-counterexamples", "junction-tip-stress")
SCENES = (GEOMETRY_SCENES, COUNTER_SCENES, GUARD_SCENES)


def run(root, output, node, wasm, guard, curve_anchor=False,
        patch="local-guard-contact-tip", color_ratio=None, fit_variant=None,
        fit_representation=None, splice_mode=None):
    output.mkdir(parents=True, exist_ok=False)
    jobs, rows = [], []
    for source_name, scenes in zip(SAVED, SCENES):
        prior_root = root / source_name
        prior_rows = json.loads((prior_root / "report.json").read_text(encoding="utf-8"))["rows"]
        family = output / source_name
        family.mkdir()
        for previous in prior_rows:
            case = previous["case"]
            old = prior_root / case
            target = family / case
            target.mkdir()
            stem = target / "contour-guard"
            size = int(previous["size"])
            raw = probe(node, wasm, old / "input.rgba", (size, size),
                        int(previous["preprocessing"]["filter_speckle"]), stem,
                        patch, contour_guard=guard, curve_anchor=curve_anchor,
                        color_ratio=color_ratio, fit_variant=fit_variant,
                        fit_representation=fit_representation, splice_mode=splice_mode)
            segmented_bytes = stem.with_suffix(".rgba").read_bytes()
            source_exact = segmented_bytes == (old / "contact-tip.rgba").read_bytes()
            segmented = np.frombuffer(segmented_bytes, dtype=np.uint8).reshape(size, size, 4)
            segmented_topology = topology(palette_labels(segmented[:,:,:3], PALETTE))
            uncovered_raster_pixels = int(np.count_nonzero(segmented[:,:,3] == 0))
            if patch == "local-guard-contact-tip":
                assert source_exact, case
            final = simplify_svg_colors(raw)[0]
            final_path = target / "contour-guard-final.svg"
            final_path.write_text(final, encoding="utf-8")
            jobs.append(dict(input=str(final_path.resolve()),
                             output=str((target / "contour-guard-final.png").resolve()), scale=4))
            rows.append(dict(case=case, scene=previous["scene"], size=size, phase=previous["phase"],
                             family=source_name, prior=previous, target=target, raw=raw,
                             final=final, scenes=scenes, source_exact=source_exact,
                             segmented_topology=segmented_topology,
                             uncovered_raster_pixels=uncovered_raster_pixels))
            print("Traced", case, flush=True)
    renderer = render(node, output, "controlled", jobs)
    report_rows = []
    for item in rows:
        previous, target = item["prior"], item["target"]
        reference = read_labels(root / item["family"] / item["case"] / "reference.png")
        actual = read_labels(target / "contour-guard-final.png")
        raw, final = item["raw"], item["final"]
        stats = dict(delta_e=simplify_svg_colors(raw)[1], bytes=len(final.encode()),
                     **path_complexity(final), raw_equals_final=raw == final,
                     **geometry_metrics(reference, actual, 4), rendered_topology=topology(actual),
                     segmented_topology=item["segmented_topology"],
                     uncovered_raster_pixels=item["uncovered_raster_pixels"])
        if item["scene"] == "seam":
            stats["fringe"] = fringe_metrics(actual, item["size"], item["phase"], 4)
        stats["local"] = {}
        for region, box in item["scenes"][item["scene"]]["regions"].items():
            left, top, right, bottom = [round((v * item["size"] / 192 + item["phase"]) * 4)
                                        for v in box]
            ref_roi, act_roi = reference[top:bottom, left:right], actual[top:bottom, left:right]
            stats["local"][region] = dict(
                mismatch_area_px=float(np.count_nonzero(ref_roi != act_roi) / 16),
                uncovered_area_px=float(np.count_nonzero((ref_roi != 0) & (act_roi == 0)) / 16))
        old_raw = (root / item["family"] / item["case"] / "contact-tip.svg").read_text(encoding="utf-8")
        old_final = (root / item["family"] / item["case"] / "contact-tip-final.svg").read_text(encoding="utf-8")
        report_rows.append(dict(case=item["case"], scene=item["scene"], size=item["size"],
                                phase=item["phase"], family=item["family"],
                                source_segmented_identical=item["source_exact"],
                                raw_svg_equal_contact_tip=raw == old_raw,
                                final_svg_equal_contact_tip=final == old_final,
                                reference_topology=previous["reference_topology"],
                                variants={**{name: previous["variants"][name]
                                             for name in ("control", "contact-run", "contact-tip")},
                                          "contour-guard": stats}))
        print("Measured", item["case"], stats["mismatch_area_px"], flush=True)
    assert len(report_rows) == 54
    result = dict(wasm_sha256=hashlib.sha256(wasm.read_bytes()).hexdigest(), contour_guard=guard,
                  curve_anchor=curve_anchor, patch=patch, color_ratio=color_ratio, fit_variant=fit_variant,
                  fit_representation=fit_representation, splice_mode=splice_mode,
                  renderer=renderer,
                  controlled_cases=len(report_rows), rows=report_rows)
    (output / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def run_real(root, output, node, wasm, guard, curve_anchor=False,
             patch="local-guard-contact-tip", color_ratio=None, fit_variant=None,
             fit_representation=None, splice_mode=None):
    """Measure candidate changes on the saved twelve real-image inputs."""
    output.mkdir(parents=True, exist_ok=False)
    prior_root = root / "junction-tip-regressions"
    prior_rows = json.loads((prior_root / "report.json").read_text(encoding="utf-8"))["rows"]
    jobs, rows = [], []
    for previous in prior_rows:
        case = previous["case"]
        old = prior_root / case
        target = output / case
        target.mkdir()
        with Image.open(old / "prepared.png") as image:
            size = image.size
        stem = target / "contour-guard"
        raw = probe(node, wasm, old / "input.rgba", size,
                    int(previous["preprocessing"]["filter_speckle"]), stem,
                    patch, contour_guard=guard, curve_anchor=curve_anchor,
                    color_ratio=color_ratio, fit_variant=fit_variant,
                    fit_representation=fit_representation, splice_mode=splice_mode)
        source_exact = stem.with_suffix(".rgba").read_bytes() == (old / "contact-tip.rgba").read_bytes()
        if patch == "local-guard-contact-tip":
            assert source_exact, case
        final = simplify_svg_colors(raw)[0]
        path = target / "contour-guard-final.svg"
        path.write_text(final, encoding="utf-8")
        jobs.append(dict(input=str(path.resolve()), output=str((target / "contour-guard.png").resolve()),
                         scale=1))
        rows.append(dict(case=case, old=old, target=target, prior=previous, final=final,
                         source_exact=source_exact))
        print("Traced real", case, flush=True)
    renderer = render(node, output, "real", jobs)
    results = []
    for row in rows:
        target, old = row["target"], row["old"]
        with Image.open(target / "contour-guard.png") as image:
            actual = np.asarray(image.convert("RGB"), dtype=np.int16)
        comparisons = {}
        for name in ("control", "contact-run", "contact-tip"):
            with Image.open(old / f"{name}.png") as image:
                reference = np.asarray(image.convert("RGB"), dtype=np.int16)
            delta = np.abs(actual - reference)
            comparisons[name] = dict(render_equals=bool(np.array_equal(actual, reference)),
                                     changed_pixels_rgb_gt8=int(np.count_nonzero(delta.max(axis=2) > 8)),
                                     mean_channel_difference=float(delta.mean()))
        results.append(dict(case=row["case"], segmented_equals_contact_tip=row["source_exact"],
                            final_equals_contact_tip=row["final"] ==
                            (old / "contact-tip-final.svg").read_text(encoding="utf-8"),
                            **analyze_svg(target / "contour-guard-final.svg"), comparisons=comparisons))
        print("Measured real", row["case"], comparisons["contact-tip"], flush=True)
    assert len(results) == 12
    result = dict(wasm_sha256=hashlib.sha256(wasm.read_bytes()).hexdigest(), contour_guard=guard,
                  curve_anchor=curve_anchor, patch=patch, color_ratio=color_ratio, fit_variant=fit_variant,
                  fit_representation=fit_representation, splice_mode=splice_mode,
                  real_cases=len(results), renderer=renderer, rows=results,
                  note="Real-image difference measures change, not fidelity; no vector ground truth.")
    (output / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def verify_disabled(root, output, node, wasm):
    """Prove diagnostic switches leave the preceding contact-tip baseline exact."""
    output.mkdir(parents=True, exist_ok=False)
    cases = []
    for family in (*SAVED, "junction-tip-regressions"):
        old_root = root / family
        for row in json.loads((old_root / "report.json").read_text(encoding="utf-8"))["rows"]:
            case = row["case"]
            old = old_root / case
            directory = output / family / case
            directory.mkdir(parents=True)
            if "size" in row:
                size = (int(row["size"]), int(row["size"]))
            else:
                with Image.open(old / "prepared.png") as image:
                    size = image.size
            stem = directory / "disabled"
            raw = probe(node, wasm, old / "input.rgba", size,
                        int(row["preprocessing"]["filter_speckle"]), stem,
                        "local-guard-contact-tip")
            assert raw == (old / "contact-tip.svg").read_text(encoding="utf-8"), (family, case)
            assert stem.with_suffix(".rgba").read_bytes() == (old / "contact-tip.rgba").read_bytes(), (family, case)
            cases.append(dict(family=family, case=case, svg_exact=True, rgba_exact=True))
    assert len(cases) == 66
    result = dict(wasm_sha256=hashlib.sha256(wasm.read_bytes()).hexdigest(), cases=cases,
                  exact_svg=66, exact_rgba=66)
    (output / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--wasm", type=Path, required=True)
    parser.add_argument("--guard", choices=("broad", "run", "hole-run", "hole-run-relative"), required=True)
    parser.add_argument("--curve-anchor", action="store_true")
    parser.add_argument("--patch", choices=("local-guard-contact-tip", "local-guard-contact-tip-color"),
                        default="local-guard-contact-tip")
    parser.add_argument("--color-ratio", type=float)
    parser.add_argument("--fit-variant", choices=("support-back", "support-join", "junction-back", "curvature-back"))
    parser.add_argument("--fit-representation")
    parser.add_argument("--splice-mode", choices=("lex", "max-turn"))
    parser.add_argument("--real", action="store_true")
    parser.add_argument("--verify-disabled", action="store_true")
    args = parser.parse_args()
    if args.verify_disabled:
        verify_disabled(args.root, args.output, args.node, args.wasm)
    elif args.real:
        run_real(args.root, args.output, args.node, args.wasm, args.guard, args.curve_anchor,
                 args.patch, args.color_ratio, args.fit_variant, args.fit_representation,
                 args.splice_mode)
    else:
        run(args.root, args.output, args.node, args.wasm, args.guard, args.curve_anchor,
            args.patch, args.color_ratio, args.fit_variant, args.fit_representation,
            args.splice_mode)
