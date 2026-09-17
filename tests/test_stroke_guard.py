"""Research guards: validate the controls, including the rejected trade-off."""
import copy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.local_split_acceptance import failures
from tools.local_split_metrics import audit_split_events, topology


class StrokeGuardGateTests(unittest.TestCase):
    def check_report(self, control, candidate, reference):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            path.write_text(json.dumps(dict(rows=[dict(case="synthetic", reference_topology=reference,
                variants=dict(control=control, span=candidate))])))
            return failures([path], "span")

    def fixture(self):
        reference = {str(k): dict(components=1, holes=0) for k in (1, 2)}
        stats = dict(uncovered_raster_pixels=0, segmented_topology=copy.deepcopy(reference),
                     rendered_topology=copy.deepcopy(reference), silhouette=dict(boundary_max_px=1.),
                     local=dict(stroke=dict(uncovered_area_px=0.)))
        return reference, stats

    def test_local_stroke_loss_fails_even_without_component_change(self):
        reference, control = self.fixture()
        candidate = copy.deepcopy(control)
        candidate["local"]["stroke"]["uncovered_area_px"] = 3.
        self.assertEqual(self.check_report(control, candidate, reference)[0]["reasons"],
                         ["local feature coverage worsened"])

    def test_removing_false_control_hole_is_not_regression(self):
        reference, candidate = self.fixture()
        control = copy.deepcopy(candidate)
        for stage in ("segmented_topology", "rendered_topology"):
            control[stage]["2"]["holes"] = 1
        self.assertEqual(self.check_report(control, candidate, reference), [])

    def test_veto_is_not_counted_as_successful_partition(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "trace.jsonl"
            path.write_text(json.dumps(dict(event="local_veto", area=48)))
            audit = audit_split_events(path)
            self.assertEqual(audit["vetoes"], 1)
            self.assertEqual(audit["operations"], 0)


@unittest.skipUnless(os.environ.get("CHROMAPATH_GUARD_WASM") and os.environ.get("CHROMAPATH_TEST_NODE"),
                     "Optional stroke-guard WASI integration; see backend_probe/README.md")
class StrokeGuardBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np
        from PIL import Image
        from src.preprocess import preprocess_colors
        from src.vectorize import preprocess_image
        from tools.backend_probe.inspect import probe
        from tools.geometry_experiment import render
        from tools.geometry_fixtures import reference_svg, PALETTE
        from tools.geometry_metrics import palette_labels
        from tools.local_split_fixtures import reference_svg as counterexample
        cls.node = os.environ["CHROMAPATH_TEST_NODE"]
        cls.wasm = Path(os.environ["CHROMAPATH_GUARD_WASM"])
        Path("outputs").mkdir(exist_ok=True)
        cls.temp = TemporaryDirectory(prefix="test-stroke-guard-", dir="outputs")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.results, cls.inputs = {}, {}
        for scene, size, phase, fixture in (("thin-neck", 96, 0., counterexample),
                                            ("curved-stroke", 192, 0., counterexample),
                                            ("seam", 192, .5, reference_svg)):
            directory = cls.root / scene
            directory.mkdir()
            source = directory / "reference.svg"
            source.write_text(fixture(scene, size, phase))
            render(cls.node, directory, "input", [dict(input=str(source.resolve()),
                   output=str((directory / "input.png").resolve()), scale=1)])
            prep = preprocess_colors(directory / "input.png", directory / "prepared.png")
            image = preprocess_image(directory / "prepared.png")
            rgba = directory / "input.rgba"
            rgba.write_bytes(image.tobytes())
            cls.inputs[scene] = (image, rgba, prep["filter_speckle"])
            cls.results[scene] = {}
            for name, mode in (("control", ""), ("long", "local-long"),
                               ("span", "local-guard-span"), ("diagonal", "local-guard-diagonal"),
                               ("barrier", "local-guard-barrier")):
                stem = directory / name
                svg = probe(cls.node, cls.wasm, rgba, image.size, prep["filter_speckle"], stem, mode, 0)
                pixels = np.asarray(Image.frombytes("RGBA", image.size, stem.with_suffix(".rgba").read_bytes()))
                cls.results[scene][name] = (svg, pixels, palette_labels(pixels[:,:,:3], PALETTE))

    def test_span_preserves_bridge_that_unprotected_partition_erases(self):
        results = self.results["thin-neck"]
        self.assertEqual(topology(results["long"][2])["1"]["components"], 2)
        self.assertEqual(topology(results["span"][2])["1"]["components"], 1)
        self.assertEqual(results["span"][0], results["control"][0])
        self.assertEqual(results["barrier"][0], results["control"][0])
        self.assertGreater(audit_split_events(self.root / "thin-neck/span.jsonl")["vetoes"], 0)

    def test_span_keeps_segmented_fringe_improvement_but_diagonal_does_not(self):
        import numpy as np
        from tools.fringe_experiment import fringe_metrics
        areas = {name: sum(v["foreign_area_px"] for v in fringe_metrics(value[2], 192, .5, 1).values())
                 for name, value in self.results["seam"].items()}
        self.assertEqual(areas["span"], 0)
        self.assertEqual(areas["barrier"], 0)
        self.assertGreater(areas["diagonal"], 100)
        self.assertGreater(areas["control"], 100)
        for results in self.results.values():
            for _, pixels, _ in results.values():
                self.assertTrue(np.all(pixels[:,:,3] == 255))

    def test_disabled_experiment_is_exact_native(self):
        from tools.fringe_experiment import trace
        for scene, (image, _, speckle) in self.inputs.items():
            self.assertEqual(self.results[scene]["control"][0], trace(image, speckle))

    def test_zero_filter_bypasses_all_guard_modes(self):
        from tools.backend_probe.inspect import probe
        from tools.fringe_experiment import trace
        image, rgba, _ = self.inputs["thin-neck"]
        for mode in ("adjacent", "span", "diagonal", "barrier"):
            stem = self.root / f"unfiltered-{mode}"
            svg = probe(self.node, self.wasm, rgba, image.size, 0, stem, f"local-guard-{mode}", 0)
            self.assertEqual(svg, trace(image, 0))
            audit = audit_split_events(stem.with_suffix(".jsonl"))
            self.assertEqual((audit["operations"], audit["vetoes"]), (0, 0))

    def test_barrier_recognizes_separate_identical_colored_sides_of_closed_stroke(self):
        results = self.results["curved-stroke"]
        self.assertGreater(topology(results["span"][2])["1"]["components"],
                           topology(results["control"][2])["1"]["components"])
        self.assertEqual(results["barrier"][0], results["control"][0])
        events = [json.loads(line) for line in
                  (self.root / "curved-stroke/barrier.jsonl").read_text().splitlines()]
        self.assertTrue(any(e["event"] == "local_veto" and e["distinct_same_color"] for e in events))
