"""Resumable production/probe parity, preservation and actual-runtime benchmarks.

Historical candidate generation remains the independent read-only reference.
Replay never supplies fits, decisions or scores: it supplies verified existing
pixel arrays only after exact production SVG/wrapper equality. Fresh production
renders are separately exercised. No corpus artifacts are written.
"""
import argparse
import ast
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import time

import numpy as np
from PIL import Image
from src.oracle import core
from src.oracle.pipeline import Runtime, candidates, convert, digest, evaluate, integrated_render
from src.vectorize import preprocess_image, vectorize_image
from src.comparison import compare_vectorizations
from src.svg_postprocess import simplify_svg_colors

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "outputs/backend-investigation"
OUT = BASE / "oracle-production-integration"
GATE = BASE / "frozen-oracle-equivalent-gate"
FROZEN = BASE / "development-out-of-sample-scope-v2-evaluation/candidate-frozen.json"


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=True), encoding="utf-8")


def cases():
    scope = json.loads((BASE / "development-out-of-sample-scope-v2/corpus-frozen.json").read_text())
    development = []
    for row in scope["cases"]:
        if row["id"] not in scope["primary_ids"]:
            continue
        directory = Path(row["directory"])
        if not (directory / "backend.svg").exists():
            directory = BASE / "development-out-of-sample-scope-v2-evaluation" / row["id"]
        development.append(dict(**{k: v for k, v in row.items() if k != "directory"}, directory=str(directory)))
    gate = json.loads((GATE / "corpus-frozen.json").read_text())["cases"]
    assert len(development) == 20 and len(gate) == 66
    return [("development", r) for r in development] + [("gate", r) for r in gate]


def contract():
    frozen = json.loads(FROZEN.read_text())
    before = json.loads((OUT / "before.json").read_text())
    assert digest(FROZEN) == before["candidate_sha256"]
    changes = []
    for name, expected in frozen["critical_implementation_sha256"].items():
        if digest(ROOT / name) != expected:
            assert name.replace("\\", "/") in ("src/vectorize.py", "src/preprocess.py"), name
            changes.append(name)
    from tools.development_oos_audit import protected_digest
    from tools.splice_pair_algebra_audit import baseline_hashes
    assert protected_digest() == before["protected"]
    assert baseline_hashes(BASE)["count"] == 36
    provenance = json.loads((ROOT / "src/oracle/provenance.json").read_text())
    nodes = {n.name: n for n in ast.parse((ROOT / "src/oracle/core.py").read_text()).body if isinstance(n, ast.FunctionDef)}
    for name, expected in provenance["functions"].items():
        actual = hashlib.sha256(ast.dump(nodes[name], include_attributes=False).encode()).hexdigest()
        assert actual == expected["ast_sha256"], name
    assert digest(ROOT / "src/oracle/render.cjs") == digest(ROOT / "tools/render_gate_strips.cjs")
    Runtime.configured().verify()
    # Original checkpoint hashes, not reconstructed after integration.
    old_registered = json.loads((BASE / "frozen-oracle-final-gate/preregistration.json").read_text())
    development_files = 0
    for folder, hashes in old_registered["development_corpora"].items():
        base = Path(folder)
        for name, expected in hashes.items():
            assert digest(ROOT / name) == expected, (folder, name)
            development_files += 1
    gate_inputs = 0
    for row in json.loads((GATE / "corpus-frozen.json").read_text())["cases"]:
        for name, expected in row["input_candidate_artifact_sha256"].items():
            assert digest(Path(row["directory"]) / name) == expected, (row["id"], name)
            gate_inputs += 1
    return dict(candidate_sha256=digest(FROZEN), unchanged_frozen_files=len(frozen["critical_implementation_sha256"])-len(changes),
                authorized_production_adapter_changes=changes, frozen_primitive_functions_exact=len(nodes),
                renderer_source_exact=True, protected=before["protected"], retained_baseline_svg_count=36,
                development_artifacts_verified=development_files, gate_inputs_and_candidates_verified=gate_inputs)


def reference_report(directory):
    for name in ("gate-status.json", "oracle-report.json"):
        if (directory / name).exists():
            return json.loads((directory / name).read_text())
    raise FileNotFoundError(directory)


def pixel_replay(directory):
    """Hash/geometry-gated reuse of historical raster observations, not scores."""
    def provider(name, source, size, scale, phase, pad):
        assert source == (directory / f"{name}.svg").read_text()
        tag = f"{name}-grid-{scale}-{phase[0]}-{phase[1]}-{pad}"
        wrapper = core.sampling_svg(source, scale, phase, pad)
        assert wrapper == (directory / f"{tag}.svg").read_text()
        native = directory / f"{tag}-native.npy"
        if native.exists():
            meta = json.loads((directory / f"{tag}-render.json").read_text())
            assert digest(native) == meta["native_sha256"]
            return np.load(native), 0
        with Image.open(directory / f"{tag}.png") as im:
            pixels = np.asarray(im.convert("RGB"))
        return core.integrate_cells(pixels, scale, *size, phase, pad), 0
    return provider


def parity():
    preservation = contract()
    results = []
    runtime = Runtime.configured()
    for family, row in cases():
        directory = Path(row["directory"]).resolve()
        target = OUT / "parity" / family / row["id"]
        checkpoint = target / "parity.json"
        if checkpoint.exists():
            record = json.loads(checkpoint.read_text())
            assert digest(target / "production-report.json") == record["production_report_sha256"]
            results.append(record)
            continue
        image = preprocess_image(directory / "prepared.png")
        text, report = convert(image, row["preprocessing"]["filter_speckle"], directory=target,
                               runtime=runtime, pixel_provider=pixel_replay(directory))
        old_fit = json.loads((directory / "candidate-fit.json").read_text())
        assert digest(target / "backend.svg") == digest(directory / "backend.svg"), row["id"]
        # Logs may contain irrelevant cluster diagnostics; compared independently.
        trace_exact = digest(target / "backend.jsonl") == digest(directory / "backend.jsonl")
        expected = reference_report(directory)
        if old_fit["status"] == "assessable":
            for key in ("selected", "observations", "emitted_controls", "aliases", "candidates"):
                assert report["fit"][key] == old_fit[key], (row["id"], key)
            for name in old_fit["candidates"]:
                assert digest(target / f"{name}.svg") == old_fit["candidate_sha256"][name]
            for key in ("winner", "fallback", "realizations", "comparisons"):
                assert report[key] == expected[key], (row["id"], key)
            assert text == (directory / f"{expected['winner']}.svg").read_text()
            (target / "selected.svg").write_text(text, encoding="utf-8")
            status = "exact"
        else:
            assert text is None and report["status"] == "not_applicable"
            status = "not_applicable"
        record = dict(id=row["id"], family=family, status=status, winner=report["winner"],
                      backend_exact=True, trace_exact=trace_exact, candidates_and_controls_exact=old_fit["status"]=="assessable",
                      all_27_scores_rankings_comparisons_and_decisions_exact=old_fit["status"]=="assessable",
                      fit_source="Fresh production backend/eligibility/fitter, no saved fit or decision supplied",
                      pixels="Historical observations reused only after exact candidate/wrapper/hash equality",
                      numerical_error=0 if status=="exact" else None, seconds=report["seconds"],
                      production_report_sha256=digest(target / "production-report.json"))
        save(checkpoint, record)
        results.append(record)
        print("PRODUCTION PARITY", family, row["id"], status, report["winner"], flush=True)
    save(OUT / "parity.json", dict(cases=results, exact=sum(r["status"]=="exact" for r in results),
                                 not_applicable=sum(r["status"]=="not_applicable" for r in results), preservation=preservation,
                                 all_inputs_processed=len(results)==86, max_numeric_error=0))


def fresh():
    """Full 27-condition production renders on development, seam and neck controls."""
    runtime = Runtime.configured()
    chosen = (("development", "openmoji-parrot"), ("gate", "thin-neck-192-phase0.5"),
              ("gate", "seam-384-phase0"), ("gate", "triple-junction-192-phase0.5"))
    rows = {(family, row["id"]): row for family, row in cases()}
    results = []
    for family, name in chosen:
        d = OUT / "parity" / family / name
        report = json.loads((d / "production-report.json").read_text())
        sources = {n: (d / f"{n}.svg").read_text() for n in report["fit"]["candidates"]}
        row = rows[family, name]
        image = preprocess_image(Path(row["directory"]) / "prepared.png")
        checkpoint = OUT / "fresh" / name / "fresh.json"
        if checkpoint.exists():
            results.append(json.loads(checkpoint.read_text()))
            continue
        checkpoint.parent.mkdir(parents=True, exist_ok=True)
        actual = evaluate(sources, image, runtime, checkpoint.parent)
        for key in ("winner", "fallback", "realizations", "comparisons"):
            assert actual[key] == report[key], (name, key)
        record = dict(id=name, full_27_fresh=True, decisions_and_scores_exact=True,
                      distinct=len(sources), render_count=len(sources)*27, **actual)
        save(checkpoint, record)
        results.append(record)
        print("FRESH RASTER EXACT", name, len(sources)*27, flush=True)
    save(OUT / "fresh-raster.json", dict(cases=results, all_exact=True))


def baseline():
    contract()
    manifest = json.loads((ROOT / "outputs/geometry-baseline-20260908/baseline.json").read_text())["reports"]
    results = []
    for filename, expected in manifest.items():
        d = OUT / "legacy36" / Path(filename).stem
        actual = compare_vectorizations(Path(filename), d)
        for stage, row in actual.items():
            assert Path(row["path"]).read_bytes() == Path(expected[stage]["path"]).read_bytes()
            results.append(dict(input=filename, stage=stage, path=str(row["path"]), sha256=digest(row["path"]), exact=True))
        print("FRESH LEGACY 3/3", Path(filename).stem, flush=True)
    assert len(results) == 36
    save(OUT / "production36.json", dict(regenerated=True, exact=36, rows=results))


def scope():
    """Prove the oracle modifies only the one approved command, not neighbours.

The legacy stock backend and approved prerequisite backend are different
profiles: that pre-existing difference is reported, never attributed to RGB.
"""
    results = []
    for family, row in cases():
        d = OUT / "parity" / family / row["id"]
        report = json.loads((d / "production-report.json").read_text())
        if report["status"] != "assessable":
            continue
        selected = report["fit"]["selected"]
        source = simplify_svg_colors((d / "backend.svg").read_text())[0]
        original_paths, original_parts = core.svg_parts(source)
        path_index, subpath, commands = original_parts[selected["part"]]
        selected_span = (subpath.start()+commands[selected["segment"]].start(),
                         subpath.start()+commands[selected["segment"]].end())
        unaffected = original_paths[path_index].attrib["d"][:selected_span[0]], original_paths[path_index].attrib["d"][selected_span[1]:]
        for name in report["fit"]["candidates"]:
            paths, parts = core.svg_parts((d / f"{name}.svg").read_text())
            assert len(paths) == len(original_paths)
            for i, (a, b) in enumerate(zip(original_paths, paths)):
                attrs_a, attrs_b = dict(a.attrib), dict(b.attrib)
                if i == path_index:
                    attrs_a.pop("d"); attrs_b.pop("d")
                assert attrs_a == attrs_b, (row["id"], name, i)
            _, changed_subpath, changed_commands = parts[selected["part"]]
            command = changed_commands[selected["segment"]]
            start, end = changed_subpath.start()+command.start(), changed_subpath.start()+command.end()
            changed_d = paths[path_index].attrib["d"]
            assert (changed_d[:start], changed_d[end:]) == unaffected, (row["id"], name)
        record = dict(id=row["id"], family=family, single_eligible_command_only=True,
                      other_paths_fills_order_transforms_and_commands_exact=True, winner=report["winner"])
        if family == "gate" and "scene" not in row:
            legacy = OUT / "legacy36" / row["id"] / f"{row['id']}-chromapath.svg"
            chosen = d / "selected.svg"
            record.update(legacy_sha256=digest(legacy), approved_profile_sha256=digest(chosen),
                          approved_profile_differs_from_legacy=chosen.read_bytes()!=legacy.read_bytes(),
                          normal_to_chosen_changes=(d / "normal.svg").read_bytes()!=chosen.read_bytes(),
                          approved_prerequisite_backend_differs_from_legacy=source.encode()!=legacy.read_bytes())
        results.append(record)
    real = [r for r in results if r["family"]=="gate" and "approved_profile_differs_from_legacy" in r]
    save(OUT / "scope-preservation.json", dict(cases=results, all_applicable_single_command_only=True,
        legacy_36_unchanged=True, real_profile_changes_vs_legacy=sum(r["approved_profile_differs_from_legacy"] for r in real),
        actual_oracle_changed_real_images=sum(r["normal_to_chosen_changes"] for r in real),
        note="Approved prerequisite backend is opt-in, never replaces stock legacy outside the controlled profile. Its pre-existing differences are separate from the single oracle intervention."))


def entrypoint():
    """Real CLI, including preprocessing and temporary-directory boundaries."""
    rows = {(f, r["id"]): r for f, r in cases()}
    results = []
    for family, name in (("gate", "thin-neck-192-phase0.5"), ("development", "openmoji-parrot")):
        row = rows[family, name]
        directory = Path(row["directory"])
        original = Path(row.get("source_directory", directory)) / "input.png"
        if not original.exists():
            original = directory / "input.png"
        assert original.is_file()
        output = OUT / "entrypoint" / f"{name}.svg"
        output.parent.mkdir(parents=True, exist_ok=True)
        expected = OUT / "parity" / family / name / "selected.svg"
        previous = OUT / "entrypoint.json"
        completed = json.loads(previous.read_text())["cases"] if previous.exists() else []
        reused = next((r for r in completed if r["id"] == name and r.get("complete_preprocessing_and_public_entrypoint")), None)
        if reused is not None and output.exists():
            assert output.read_bytes() == expected.read_bytes()
            results.append(reused)
            continue
        result = subprocess.run([__import__("sys").executable, "-B", str(ROOT / "main.py"), str(original),
                                 "--frozen-oracle", "--output", str(output)],
                                check=True, capture_output=True, text=True, cwd=ROOT)
        assert output.read_bytes() == expected.read_bytes(), name
        results.append(dict(id=name, raw_input=str(original), cli_output=str(output), output_exact=True,
                            stdout=result.stdout, complete_preprocessing_and_public_entrypoint=True))
        print("END TO END CLI EXACT", name, flush=True)
    for family, row in cases():
        if family != "gate" or not row.get("applicability", "").startswith("not-applicable"):
            continue
        output = OUT / "entrypoint" / f"{row['id']}-not-applicable.svg"
        legacy = OUT / "entrypoint" / f"{row['id']}-legacy.svg"
        image = Path(row["directory"]) / "prepared.png"
        kwargs = dict(filter_speckle=row["preprocessing"]["filter_speckle"])
        vectorize_image(image, output, use_oracle=True, **kwargs)
        vectorize_image(image, legacy, **kwargs)
        assert output.read_bytes() == legacy.read_bytes()
        results.append(dict(id=row["id"], controlled_ineligible_profile_exact_to_legacy=True,
                            output_exact=True, cli_output=str(output)))
        print("INELIGIBLE PRODUCTION LEGACY EXACT", row["id"], flush=True)
    save(OUT / "entrypoint.json", dict(cases=results, all_exact=True))


class Counters(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]


def memory():
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return dict(parent_peak_rss_bytes=counters.PeakWorkingSetSize, parent_rss_bytes=counters.WorkingSetSize)


def benchmark_worker(family, name, mode):
    row = next(r for f, r in cases() if (f, r["id"]) == (family, name))
    image_path = Path(row["directory"]) / "prepared.png"
    d = OUT / "performance" / name / mode
    d.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    if mode == "legacy":
        vectorize_image(image_path, d / "selected.svg", filter_speckle=row["preprocessing"]["filter_speckle"])
        report = {}
    else:
        text, report = convert(preprocess_image(image_path), row["preprocessing"]["filter_speckle"], directory=d)
        assert text is not None
        (d / "selected.svg").write_text(text, encoding="utf-8")
        expected = json.loads((OUT / "parity" / family / name / "production-report.json").read_text())
        for key in ("winner", "fallback", "realizations", "comparisons"):
            assert report[key] == expected[key], (name, key)
    result = dict(id=name, mode=mode, seconds=time.perf_counter()-started, **memory(),
                  node_peak_rss_observed_bytes=report.get("renderer_peak_rss_observed_bytes"),
                  candidate_count=len(report.get("fit", {}).get("candidates", [])),
                  chosen_svg_sha256=digest(d / "selected.svg"), fresh_all_conditions=mode=="oracle")
    save(d / "measurement.json", result)
    print("MEASURED", name, mode, result["seconds"], flush=True)


def performance():
    # Fixed representative set by size/type, selected before performance timings.
    selected = (("development", "drifting-leaf-128"), ("development", "openmoji-parrot"),
                ("gate", "thin-neck-192-phase0.5"), ("gate", "seam-384-phase0"), ("gate", "Cubo mágico"))
    records = []
    for family, name in selected:
        for mode in ("legacy", "oracle"):
            target = OUT / "performance" / name / mode / "measurement.json"
            if not target.exists():
                subprocess.run([__import__("sys").executable, "-B", "-m", "tools.oracle_integration_audit", "worker",
                                "--family", family, "--case", name, "--mode", mode], check=True, cwd=ROOT)
            records.append(json.loads(target.read_text()))
    summary = {}
    for mode in ("legacy", "oracle"):
        subset = [r for r in records if r["mode"]==mode]
        summary[mode] = dict(images=len(subset), mean_seconds=statistics.mean(r["seconds"] for r in subset),
                             worst_seconds=max(r["seconds"] for r in subset),
                             parent_peak_rss_bytes=max(r["parent_peak_rss_bytes"] for r in subset),
                             node_peak_rss_observed_bytes=max((r["node_peak_rss_observed_bytes"] or 0) for r in subset))
    summary["time_ratio"] = summary["oracle"]["mean_seconds"] / summary["legacy"]["mean_seconds"]
    save(OUT / "performance.json", dict(records=records, summary=summary,
        scope="Five fixed representative prepared images; cold subprocess, full 27 conditions, no pixel replay. One run per mode/image, descriptive not statistical.",
        memory_note="Windows parent peak working set and Node sampled peak recorded separately; NOT aggregate simultaneous process-tree peak. Includes module startup in parent RSS, excludes it in timer.",
        preprocessing_note="Same existing preprocessing, measured conversion-only to isolate oracle cost. No performance-driven candidate changes.",
        concurrency_note="Some first measurements overlapped read-only parity/fresh-validation work; descriptive single-run timings, not an isolated statistical benchmark."))


def suites():
    env = dict(os.environ)
    env["CHROMAPATH_TEST_NODE"] = Runtime.configured().node
    wasm = str(BASE / "target-junction-tip/wasm32-wasip1/release/chromapath-backend-probe.wasm")
    for name in ("LOCAL", "GUARD", "OPEN", "CONTINUITY", "JUNCTION", "JUNCTION_LOSS"):
        env[f"CHROMAPATH_{name}_WASM"] = wasm
    commands = {
        "python": [__import__("sys").executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
        "rust": [str(BASE / "rustup-home/toolchains/1.90.0-x86_64-pc-windows-gnu/bin/cargo.exe"),
                 "test", "--offline", "--locked", "--manifest-path",
                 str(BASE / "junction-representation-source-final/visioncortex-0.8.10/Cargo.toml"),
                 "--target-dir", str(OUT / "rust-tests")],
        "rust-fitter": [str(BASE / "rustup-home/toolchains/1.90.0-x86_64-pc-windows-gnu/bin/cargo.exe"),
                        "test", "--offline", "--locked", "--manifest-path", str(ROOT / "tools/fit_terms_probe/Cargo.toml"),
                        "--target-dir", str(OUT / "fitter-tests")],
    }
    env.update(CARGO_HOME=str(BASE / "cargo-home"), RUSTUP_HOME=str(BASE / "rustup-home"))
    env["PATH"] = str(BASE / "rustup-home/toolchains/1.90.0-x86_64-pc-windows-gnu/bin") + os.pathsep + env["PATH"]
    results = {}
    for name, command in commands.items():
        started = time.perf_counter()
        result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        text = result.stdout + "\n" + result.stderr
        (OUT / f"{name}-tests.log").write_text(text, encoding="utf-8")
        record = dict(exit_code=result.returncode, seconds=time.perf_counter()-started,
                      log=str(OUT / f"{name}-tests.log"), command=command)
        if name == "python":
            match = re.search(r"Ran (\d+) tests", text)
            record["count"] = int(match[1]) if match else None
            record["skipped"] = int(re.search(r"skipped=(\d+)", text)[1]) if re.search(r"skipped=(\d+)", text) else 0
        else:
            record["test_result_lines"] = re.findall(r"test result:.*", text)
        save(OUT / f"{name}-tests.json", record)
        results[name] = record
        print("TEST SUITE", name, json.dumps(record), flush=True)
        if result.returncode:
            print(text[-7000:], flush=True)
            raise RuntimeError(f"Suite failed: {name}; see preserved log")
    save(OUT / "test-results.json", results)


def finalize():
    preservation = contract()
    parity_report = json.loads((OUT / "parity.json").read_text())
    assert parity_report["all_inputs_processed"] and parity_report["exact"] == 80 and parity_report["not_applicable"] == 6
    assert parity_report["max_numeric_error"] == 0
    fresh_report = json.loads((OUT / "fresh-raster.json").read_text())
    assert fresh_report["all_exact"] and sum(r["render_count"] for r in fresh_report["cases"]) == 324
    entry = json.loads((OUT / "entrypoint.json").read_text())
    assert entry["all_exact"] and len(entry["cases"]) == 8
    assert all(r["output_exact"] for r in entry["cases"])
    scope_report = json.loads((OUT / "scope-preservation.json").read_text())
    assert scope_report["all_applicable_single_command_only"]
    assert scope_report["actual_oracle_changed_real_images"] == 5
    production = json.loads((OUT / "production36.json").read_text())
    assert production["regenerated"] and production["exact"] == 36
    tests = json.loads((OUT / "test-results.json").read_text())
    assert all(r["exit_code"] == 0 for r in tests.values())
    assert tests["python"]["skipped"] == 0
    performance_report = json.loads((OUT / "performance.json").read_text())
    assert len(performance_report["records"]) == 10
    assert all(r["fresh_all_conditions"] for r in performance_report["records"] if r["mode"]=="oracle")
    source = [ROOT / "main.py", ROOT / "README.md", ROOT / ".gitignore", ROOT / "src/vectorize.py",
              ROOT / "src/preprocess.py", ROOT / "tools/oracle_integration_audit.py",
              ROOT / "tools/prepare_oracle_integration.py", ROOT / "tools/oracle_production_probe.py",
              ROOT / "tests/test_oracle_production.py", *sorted((ROOT / "src/oracle").glob("*.*"))]
    hashes = {str(p.relative_to(ROOT)): digest(p) for p in source if p.is_file()}
    result = dict(decision="PASS - controlled production integration, exact frozen candidate",
                  human_authorization="All five trade-offs classified A; integration explicitly authorized, no commit/push",
                  default_profile="legacy, unchanged", explicit_profile="--frozen-oracle / use_oracle=True",
                  web_api_activation=False, approved_for_controlled_local_use=True,
                  broad_default_activation=False, fast_synchronous_web_readiness_claimed=False,
                  scientific_candidate_changed=False, new_heuristics_or_thresholds=False,
                  applicable_parity=80, not_applicable=6, numerical_error=0,
                  production_36_regenerated_exact=True, tests=tests, performance=performance_report["summary"],
                  high_performance_cost_documented=True, preservation=preservation,
                  fresh_control_renders=324, actual_public_entrypoint_checks=2, actual_ineligible_wrapper_checks=6,
                  replay_note="Exact generated SVG/wrapper checked before reuse of hash-verified frozen native observations; production decisions and scores recomputed. Fresh renderer and benchmarks run separately.",
                  integration_implementation_sha256=hashes, commit_or_push_performed=False)
    save(OUT / "integration-decision.json", result)
    print("CONTROLLED INTEGRATION PASS; exact candidate, documented high cost, no global activation/commit/push", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("contract", "parity", "fresh", "baseline", "scope", "entrypoint", "performance", "worker", "suites", "finalize"))
    parser.add_argument("--family")
    parser.add_argument("--case")
    parser.add_argument("--mode")
    args = parser.parse_args()
    if args.stage == "worker":
        benchmark_worker(args.family, args.case, args.mode)
    elif args.stage == "contract":
        print(json.dumps(contract()))
    else:
        globals()[args.stage]()
