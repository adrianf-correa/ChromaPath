"""Exact approved candidate, isolated from the legacy VTracer profile.

No fixture names, saved decisions, corpus lookup, geometric changes or score
tolerances are used here. A validation adapter can supply already-verified
rendered pixels; ordinary production always performs the full 27 conditions.
"""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

import numpy as np
from src.svg_postprocess import simplify_svg_colors
from . import core

PACKAGE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@dataclass(frozen=True)
class Runtime:
    directory: Path
    node: str

    @classmethod
    def configured(cls):
        directory = Path(os.environ.get("CHROMAPATH_ORACLE_RUNTIME", PACKAGE.parents[1] / "runtime/frozen-oracle")).resolve()
        node = os.environ.get("CHROMAPATH_ORACLE_NODE") or shutil.which("node")
        if not node:
            raise RuntimeError("O perfil frozen-oracle exige o Node aprovado; veja docs/oracle-architecture.md.")
        result = cls(directory, node)
        result.verify()
        return result

    def verify(self):
        provenance = json.loads((PACKAGE / "provenance.json").read_text())
        for name, expected in provenance["artifacts"].items():
            path = self.directory / name
            if not path.is_file() or digest(path) != expected:
                raise RuntimeError(f"Runtime frozen-oracle ausente ou diferente: {name}")
        if digest(self.node) != provenance["node_sha256"]:
            raise RuntimeError("Node diferente da versão aprovada; não substituir silenciosamente.")
        return provenance

    def environment(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("CHROMAPATH_")}
        env["NODE_PATH"] = str(self.directory / "node_modules")
        return env


def backend(image, speckle, directory, runtime):
    """Same fixed backend flags as the gate, private WASI preopen."""
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "input.rgba").write_bytes(image.tobytes())
    env = runtime.environment()
    env.update(CHROMAPATH_PATCH="local-guard-contact-tip", CHROMAPATH_WATCH="0",
               CHROMAPATH_PROBE_LOG="1", CHROMAPATH_FIT_TRACE="1",
               CHROMAPATH_CONTOUR_GUARD="hole-run-relative", CHROMAPATH_CURVE_ANCHOR="1",
               CHROMAPATH_FIT_VARIANT="curvature-back", CHROMAPATH_FIT_REPRESENTATION="forward:zero")
    result = subprocess.run(
        [runtime.node, "--disable-warning=ExperimentalWarning", str(PACKAGE / "backend.cjs"),
         str(runtime.directory / "backend.wasm"), "input.rgba", str(image.width), str(image.height),
         str(speckle), "backend.svg", "backend.rgba"],
        cwd=directory, env=env, capture_output=True, text=True, check=True)
    (directory / "backend.jsonl").write_text(result.stderr, encoding="utf-8")
    return (directory / "backend.svg").read_text(encoding="utf-8")


def mapped_trace(stem):
    groups = core.trace_groups(stem.with_suffix(".jsonl"))
    paths, parts = core.svg_parts(stem.with_suffix(".svg").read_text())
    mapping = {}
    pi = 0
    for gi, group in enumerate(groups):
        if not group["fits"] and len(group["polygon"]["points"]) == 2:
            continue
        if pi >= len(parts):
            raise ValueError("Backend contour mapping differs from approved format")
        if group["fits"]:
            if len(group["fits"]) != len(parts[pi][2]):
                raise ValueError("Backend cubic mapping differs from approved format")
        elif not (len(group["polygon"]["points"]) == 3 and len(parts[pi][2]) == 1):
            raise ValueError("Unexpected degenerate contour")
        mapping[gi] = pi
        pi += 1
    if pi != len(parts):
        raise ValueError("Unmapped SVG contours")
    return groups, paths, parts, mapping


def register(stem):
    """Exactly one predeclared longest eligible physical subarc, no retry."""
    groups, _, _, mapping = mapped_trace(stem)
    contours = [np.asarray(g["polygon"]["points"]) for g in groups]
    eligible = []
    for gi, group in enumerate(groups):
        for si, fit in enumerate(group["fits"]):
            points = core.geometric_vertices(np.asarray(fit["points"]))
            if not 3 <= len(points) <= 100:
                continue
            events = core.describe_events(points, contours, gi)
            indices = sorted(set([0, len(points) - 1, *[e["index"] for e in events if e["turn_peak"] or e["contact_exact"]]]))
            if len(indices) < 3:
                continue
            arc, _ = core.length_data(points)
            eligible.append(dict(contour=gi, part=mapping[gi], segment=si, points=points.tolist(),
                                 indices=indices, length=float(arc[-1])))
    eligible.sort(key=lambda row: (-row["length"], row["contour"], row["segment"]))
    return dict(eligible_count=len(eligible), selected=eligible[0] if eligible else None)


def candidates(stem, registered, runtime):
    selected = registered["selected"]
    if selected is None:
        return {}, dict(status="not_assessable", reason="No eligible segment")
    points = np.asarray(selected["points"])
    reduced = points[selected["indices"]]
    base = core.observe(runtime.directory / "fitter.exe", {"old": (points, None, None), "normal": (reduced, None, None)})
    queries = {name: (reduced, core.tangent_choice(base["old"]["tangents"], base["normal"]["tangents"], name),
                      base["normal"]["t"]) for name in core.ORDER[1:]}
    observations = {"normal": base["normal"], **core.observe(runtime.directory / "fitter.exe", queries)}
    if any(o["would_split_after_initial"] for o in [base["old"], *observations.values()]):
        return {}, dict(status="not_assessable", reason="Existing helper requires recursive/reparameterized fit",
                        observations=observations)
    source = stem.with_suffix(".svg").read_text()
    groups, paths, parts, _ = mapped_trace(stem)
    part = parts[selected["part"]]
    fit = groups[selected["contour"]]["fits"][selected["segment"]]
    np.testing.assert_allclose(base["old"]["initial_controls"], fit["raw_controls"], atol=1e-5, rtol=0)
    offset = core.values(part[2][selected["segment"]].group())[:2] - np.asarray(fit["controls"])[1]
    emitted = {name: core.backend_retract(o["initial_controls"]) for name, o in observations.items()}
    aliases, sources = {}, {}
    for name in core.ORDER:
        raw = core.replace_command(source, paths, part, selected["segment"], emitted[name], offset)
        final = simplify_svg_colors(raw)[0]
        representative = next((n for n in sources if final == sources[n] and np.array_equal(emitted[name], emitted[n])), name)
        aliases[name] = representative
        if representative == name:
            sources[name] = final
    return sources, dict(status="assessable", selected=selected, observations=observations,
                         emitted_controls={name: control.tolist() for name, control in emitted.items()},
                         aliases=aliases, candidates=list(sources))


def conditions():
    return [(s, phase, pad) for s in core.SCALES for phase, pad in [*((p, 1) for p in core.PHASES), ((.5, .5), 3)]]


def integrated_render(source, size, scale, phase, padding, runtime, directory):
    """Same full-canvas loader and bounded exact integration as the gate."""
    width, height = size
    with tempfile.TemporaryDirectory(prefix="oracle-render-", dir=directory) as scratch:
        scratch = Path(scratch)
        svg = scratch / "sampling.svg"
        svg.write_text(core.sampling_svg(source, scale, phase, padding), encoding="utf-8")
        raw = scratch / "canvas.rgb"
        manifest = scratch / "jobs.json"
        manifest.write_text(json.dumps(dict(jobs=[dict(input=str(svg), output=str(raw), scale=scale,
                                                       format="raw", stripRows=64 * scale)])))
        process = subprocess.run([runtime.node, str(PACKAGE / "render.cjs"), str(manifest)],
                                 env=runtime.environment(), capture_output=True, text=True, check=True)
        report = json.loads(process.stdout)
        expected = json.loads((PACKAGE / "provenance.json").read_text())["renderer_versions"]
        if report["versions"] != expected:
            raise RuntimeError("Renderer different from the frozen approved runtime")
        shape = (height * scale + 2 * padding, width * scale + 2 * padding, 3)
        record = report["records"][0]
        if (record["height"], record["width"], 3) != shape:
            raise ValueError("Renderer returned a different sampling grid")
        pixels = np.memmap(raw, dtype=np.uint8, mode="r", shape=shape)
        try:
            result = core.integrate_bands(pixels, scale, width, height, phase, padding)
        finally:
            del pixels
        return result, report["peakRSSObservedBytes"]


def evaluate(sources, image, runtime, directory, pixel_provider=None):
    if pixel_provider is None:
        # Exact implementation optimization only: same source/grid sequence,
        # one engine process, sequential full-canvas responses with bounded
        # integration bands. No early exit and no cached/approximate scores.
        from .transport import Session
        jobs = []
        for scale, phase, pad in conditions():
            for name, source in sources.items():
                jobs.append(dict(id=len(jobs), name=name, source=source, size=image.size,
                                 scale=scale, phase=phase, padding=pad))
        with Session(runtime, directory, mode="full-pipe", batch=True, cache=False, fast=True) as renderer:
            renderer.submit(jobs)
            result = evaluate(sources, image, runtime, directory,
                              pixel_provider=lambda *args: renderer.next())
        result["execution"] = dict(renderer_initializations=1, logical_renders=len(jobs),
                                   rasterizer_calls=sum(r["renderCalls"] for r in renderer.records),
                                   batches=renderer.batches, cache_hits=0, raw_disk_bytes=0,
                                   startup_seconds=renderer.startup_seconds,
                                   shutdown_seconds=renderer.shutdown_seconds,
                                   raster_seconds=sum(r["renderMs"] for r in renderer.records) / 1000,
                                   pipe_write_wall_seconds=sum(r["ioMs"] for r in renderer.records) / 1000,
                                   integration_read_wall_seconds=sum(r["integration_seconds"] for r in renderer.records),
                                   transport="exact sequential full-pipe, 64-native-row integration with halo")
        return result
    reference = np.asarray(image.convert("RGB"))  # Frozen policy: deliberately drops alpha.
    realizations = []
    node_peak = 0
    for scale, phase, pad in conditions():
        scores = {}
        for name, source in sources.items():
            if pixel_provider is None:
                pixels, peak = integrated_render(source, image.size, scale, phase, pad, runtime, directory)
            else:
                pixels, peak = pixel_provider(name, source, image.size, scale, phase, pad)
            node_peak = max(node_peak, peak)
            scores[name] = core.mse(reference, pixels)
            # Do not retain the previous native frame during the next render.
            del pixels
        realizations.append(dict(scale=scale, phase=list(phase), padding=pad, scores=scores, ranking=core.rankings(scores)))
    paired = core.comparisons(realizations, list(sources))
    winner = paired["paired_dominant_candidate"] or "normal"
    return dict(winner=winner, fallback=paired["paired_dominant_candidate"] is None,
                realizations=realizations, comparisons=paired, renderer_peak_rss_observed_bytes=node_peak)


def convert(image, speckle, *, directory=None, runtime=None, pixel_provider=None):
    runtime = runtime or Runtime.configured()
    runtime.verify()
    if directory is None:
        with tempfile.TemporaryDirectory(prefix="chromapath-oracle-") as scratch:
            return convert(image, speckle, directory=Path(scratch), runtime=runtime, pixel_provider=pixel_provider)
    directory = Path(directory).resolve()
    started = time.perf_counter()
    source = backend(image, speckle, directory, runtime)
    stem = directory / "backend"
    registered = register(stem)
    sources, fit = candidates(stem, registered, runtime)
    for name, text in sources.items():
        (directory / f"{name}.svg").write_text(text, encoding="utf-8")
    report = dict(registered=registered, fit=fit, backend_sha256=digest(stem.with_suffix(".svg")))
    if not sources:
        # Not an oracle abstention: caller retains the unchanged legacy profile.
        report.update(winner=None, fallback=False, status="not_applicable")
        text = None
    else:
        report.update(evaluate(sources, image, runtime, directory, pixel_provider))
        report["status"] = "assessable"
        text = sources[report["winner"]]
    report["seconds"] = time.perf_counter() - started
    (directory / "production-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return text, report
