"""Manual VM parity of frozen refs. No numerical tolerance introduced."""
import argparse
import json
from pathlib import Path
import time
from unittest.mock import patch

from PIL import Image
from src.oracle import pipeline, transport
from src.preprocess import preprocess_and_vectorize
from .runtime import ROOT, sha, platform_context, verify_snapshot


def run(case):
    verify_snapshot()
    refs = ROOT / "validation-references"
    manifest = json.loads((refs / "manifest.json").read_text())
    entry = next(row for row in manifest["cases"] if row["id"] == case)
    out = ROOT / "validation-results" / case
    out.mkdir(parents=True, exist_ok=True)
    image = refs / entry["input"]
    assert sha(image) == entry["input_sha256"]
    started = time.perf_counter()
    if case == "legacy-simple":
        preprocess_and_vectorize(image, out / "selected.svg")
        report = dict(svg_byte_exact=sha(out / "selected.svg") == entry["svg_sha256"])
    else:
        runtime_check = json.loads((ROOT / "validation-results/runtime-check.json").read_text())
        if not runtime_check["renderer_exact"]:
            raise RuntimeError("Renderer versions differ. Stop and report, do not bypass.")
        original = transport.Session
        class Stripes(original):
            def __init__(self, *args, **kwargs):
                kwargs.update(mode="band-pipe", strip_native_rows=128, renderer_cache=False)
                super().__init__(*args, **kwargs)
        with platform_context() as runtime, patch.object(transport, "Session", Stripes):
            with Image.open(image) as source:
                text, actual = pipeline.convert(source.convert("RGBA"), entry["filter_speckle"],
                                                runtime=runtime, directory=out)
        if text is None:
            raise RuntimeError("Unexpected not-applicable result.")
        (out / "selected.svg").write_text(text, encoding="utf-8")
        expected = json.loads((refs / entry["decisions"]).read_text())
        comparisons = {key: actual[key] == value for key, value in expected.items()}
        report = dict(svg_byte_exact=sha(out / "selected.svg") == entry["svg_sha256"],
                      decisions_and_scores_exact=comparisons,
                      winner=actual["winner"], renderer_closed=True)
    report.update(case=case, seconds=time.perf_counter()-started, linux_executed=True,
                  production_approved=False)
    passed = report["svg_byte_exact"] and all(report.get("decisions_and_scores_exact", {}).values())
    report["passed"] = passed
    (out / "parity.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)
    return 0 if passed else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=["legacy-simple", "frozen-simple", "frozen-medium", "frozen-heavy"])
    raise SystemExit(run(parser.parse_args().case))
