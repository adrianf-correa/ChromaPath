"""Safety checks for isolated continuity ablations, not candidate acceptance."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.backend_probe.inspect import probe


class ContinuityAblationArgumentTests(unittest.TestCase):
    def reject(self, **overrides):
        arguments = dict(patch="local-guard-ribbon", watch=0, context=True,
                         bypass_veto_sources=(196,))
        arguments.update(overrides)
        with patch("tools.backend_probe.inspect.subprocess.run") as run:
            with self.assertRaises(ValueError):
                probe("unused", Path("unused.wasm"), Path("unused.rgba"),
                      (1, 1), 4, Path("unused-output"), **arguments)
            run.assert_not_called()

    def test_veto_ablation_requires_explicit_context(self):
        self.reject(context=False)

    def test_veto_ablation_requires_a_watched_pixel(self):
        self.reject(watch=None)

    def test_veto_ablation_requires_exact_ribbon_mode(self):
        for mode in ("", "local-long", "local-guard-barrier", "local-guard-ribbon2",
                     "local-guard-ribbon-extra", "local-guard-support", "local-guard-union"):
            with self.subTest(mode=mode):
                self.reject(patch=mode)

    def test_veto_ablation_requires_positive_integer_ids(self):
        for invalid in (0, -1, True, False, 196.0, "196", None):
            with self.subTest(invalid=invalid):
                self.reject(bypass_veto_sources=(196, invalid))

    def test_veto_ablation_cannot_be_combined_with_skip_source(self):
        self.reject(skip_source=196)


class ContinuityAblationEnvironmentTests(unittest.TestCase):
    SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>'
    INHERITED = {
        "PATH": "retained-path",
        "UNRELATED_SETTING": "retained-value",
        "CHROMAPATH_PATCH": "local-guard-open",
        "CHROMAPATH_CONTEXT": "1",
        "CHROMAPATH_WATCH": "999",
        "CHROMAPATH_PROBE_LOG": "1",
        "CHROMAPATH_TRACE_MODE": "pixel",
        "CHROMAPATH_SKIP_SOURCE": "273",
        "CHROMAPATH_BYPASS_VETO_SOURCES": "1024",
        "CHROMAPATH_MIN_AREA": "0",
        "CHROMAPATH_UNKNOWN_DIAGNOSTIC": "must-not-leak",
    }

    def run_probe(self, **arguments):
        # The real launcher resolves WASI paths inside the current repository.
        with TemporaryDirectory(prefix="test-continuity-", dir=Path.cwd()) as directory:
            output = Path(directory) / "result"

            def fake_run(command, **kwargs):
                Path(command[-2]).write_text(self.SVG, encoding="utf-8")
                return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

            with patch.dict(os.environ, self.INHERITED, clear=True):
                with patch("tools.backend_probe.inspect.subprocess.run", side_effect=fake_run) as run:
                    result = probe("unused-node", Path("unused.wasm"), Path("unused.rgba"),
                                   (1, 1), 4, output, **arguments)
                    run.assert_called_once()
                    environment = run.call_args.kwargs["env"]
                self.assertEqual(dict(os.environ), self.INHERITED)
            self.assertEqual(result, self.SVG)
        self.assertEqual(environment["PATH"], "retained-path")
        self.assertEqual(environment["UNRELATED_SETTING"], "retained-value")
        return {key: value for key, value in environment.items() if key.startswith("CHROMAPATH_")}

    def test_default_call_strips_all_inherited_experimental_settings(self):
        self.assertEqual(self.run_probe(), {})

    def test_empty_ids_do_not_enable_an_intervention(self):
        self.assertEqual(self.run_probe(patch="local-guard-ribbon", watch=0, context=True,
                                       bypass_veto_sources=()), {
            "CHROMAPATH_PATCH": "local-guard-ribbon",
            "CHROMAPATH_PROBE_LOG": "1",
            "CHROMAPATH_WATCH": "0",
            "CHROMAPATH_CONTEXT": "1",
        })

    def test_only_explicit_ids_are_forwarded_sorted_and_deduplicated(self):
        self.assertEqual(self.run_probe(patch="local-guard-ribbon", watch=0, context=True,
                                       skip_source=None, bypass_veto_sources=(273, 196, 273)), {
            "CHROMAPATH_PATCH": "local-guard-ribbon",
            "CHROMAPATH_PROBE_LOG": "1",
            "CHROMAPATH_WATCH": "0",
            "CHROMAPATH_CONTEXT": "1",
            "CHROMAPATH_BYPASS_VETO_SOURCES": "196,273",
        })


@unittest.skipUnless(os.environ.get("CHROMAPATH_CONTINUITY_WASM")
                     and os.environ.get("CHROMAPATH_TEST_NODE"),
                     "Optional continuity WASI integration; see backend_probe/README.md")
class ContinuityBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.preprocess import preprocess_colors
        from src.vectorize import preprocess_image
        from tools.geometry_experiment import render
        from tools.geometry_fixtures import reference_svg
        from tools.local_split_fixtures import reference_svg as extra_svg

        cls.node = os.environ["CHROMAPATH_TEST_NODE"]
        cls.wasm = Path(os.environ["CHROMAPATH_CONTINUITY_WASM"])
        Path("outputs").mkdir(exist_ok=True)
        cls.temp = TemporaryDirectory(prefix="test-continuity-backend-", dir="outputs")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.results, cls.inputs = {}, {}
        for scene, size, watch, fixture in (("seam", 192, 40*192+20, reference_svg),
                                            ("thin-lines", 384, 138*384+164, extra_svg)):
            directory = cls.root / scene
            directory.mkdir()
            reference = directory / "reference.svg"
            reference.write_text(fixture(scene, size, .5), encoding="utf-8")
            render(cls.node, directory, "input", [dict(input=str(reference.resolve()),
                   output=str((directory / "input.png").resolve()), scale=1)])
            prep = preprocess_colors(directory / "input.png", directory / "prepared.png")
            image = preprocess_image(directory / "prepared.png")
            rgba = directory / "input.rgba"
            rgba.write_bytes(image.tobytes())
            cls.inputs[scene] = (image, rgba, prep["filter_speckle"], watch)
            cls.results[scene] = {}
            for mode in ("control", "barrier", "ribbon", "support", "union"):
                stem = directory / mode
                svg = probe(cls.node, cls.wasm, rgba, image.size, prep["filter_speckle"],
                            stem, "" if mode == "control" else f"local-guard-{mode}",
                            watch, context=True)
                events = [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]
                cls.results[scene][mode] = dict(svg=svg, events=events,
                                                rgba=stem.with_suffix(".rgba").read_bytes())

    def test_control_matches_native_backend(self):
        from tools.fringe_experiment import trace
        for scene, (image, _, speckle, _) in self.inputs.items():
            with self.subTest(scene=scene):
                self.assertEqual(self.results[scene]["control"]["svg"], trace(image, speckle))

    def test_geometry_context_is_observation_only(self):
        for scene, (image, rgba, speckle, watch) in self.inputs.items():
            for mode in ("support", "union"):
                with self.subTest(scene=scene, mode=mode):
                    stem = self.root / f"unobserved-{scene}-{mode}"
                    svg = probe(self.node, self.wasm, rgba, image.size, speckle, stem,
                                f"local-guard-{mode}", watch)
                    self.assertEqual(svg, self.results[scene][mode]["svg"])
                    self.assertEqual(stem.with_suffix(".rgba").read_bytes(),
                                     self.results[scene][mode]["rgba"])
                    events = [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]
                    self.assertFalse(any(e["event"] == "support_context" for e in events))

    def test_support_compatibility_matches_independent_pca(self):
        from tools.continuity_ablation import support_geometry
        checked = {"support": 0, "union": 0}
        for scene, variants in self.results.items():
            for mode in checked:
                for event in variants[mode]["events"]:
                    if event["event"] != "support_context":
                        continue
                    with self.subTest(scene=scene, mode=mode, source=event["source"]):
                        self.assertTrue(event["source_complete"])
                        self.assertTrue(event["target_complete"])
                        self.assertEqual(len(event["source_points"]), event["source_area"])
                        self.assertEqual(len(event["target_points"]), event["target_area"])
                        geometry = support_geometry(event)
                        key = "target_geometry" if mode == "support" else "union_geometry"
                        self.assertEqual(event["compatible"], geometry[key]["elongated4"])
                        checked[mode] += 1
        for mode, count in checked.items():
            self.assertGreater(count, 0, mode)

    def test_union_rejects_the_three_observed_seam_supports(self):
        result = self.results["seam"]["union"]
        # These IDs identify this fixed diagnostic fixture, not candidate rules.
        watched = (196, 273, 1024)
        decisions = [e for e in result["events"]
                     if e["event"] == "support_context" and e["source"] in watched]
        self.assertCountEqual([e["source"] for e in decisions], watched)
        self.assertTrue(all(not e["compatible"] for e in decisions))
        self.assertFalse(any(e["event"] == "local_veto" and e.get("kind") == "elongated_support"
                             and e["from"] in watched for e in result["events"]))
        # Matching this comparator does not approve its remaining SVG fringe.
        self.assertEqual(result["svg"], self.results["seam"]["barrier"]["svg"])

    def test_candidates_preserve_thin_line_control(self):
        results = self.results["thin-lines"]
        for mode in ("support", "union"):
            with self.subTest(mode=mode):
                self.assertEqual(results[mode]["svg"], results["control"]["svg"])
                self.assertTrue(any(e["event"] == "local_veto" and e.get("kind") == "closed_barrier"
                                    for e in results[mode]["events"]))

    def test_zero_filter_keeps_native_backend_output(self):
        from tools.fringe_experiment import trace
        for scene, (image, rgba, _, watch) in self.inputs.items():
            expected = trace(image, 0)
            for mode in ("support", "union"):
                with self.subTest(scene=scene, mode=mode):
                    svg = probe(self.node, self.wasm, rgba, image.size, 0,
                                self.root / f"zero-{scene}-{mode}", f"local-guard-{mode}",
                                watch, context=True)
                    self.assertEqual(svg, expected)

    def test_three_veto_ablation_reproduces_barrier_comparator(self):
        image, rgba, speckle, watch = self.inputs["seam"]
        stem = self.root / "three-veto-ablation"
        observed = (196, 273, 1024)
        svg = probe(self.node, self.wasm, rgba, image.size, speckle, stem,
                    "local-guard-ribbon", watch, context=True, bypass_veto_sources=observed)
        events = [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]
        self.assertEqual([e["source"] for e in events if e["event"] == "veto_intervention"],
                         list(observed))
        self.assertEqual(svg, self.results["seam"]["barrier"]["svg"])


if __name__ == "__main__":
    unittest.main()
