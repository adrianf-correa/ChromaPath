"""Checks for the isolated open-stroke investigation, not backend acceptance."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


class OpenStrokeContextTests(unittest.TestCase):
    def test_single_source_ablation_is_not_enabled_without_context(self):
        from tools.backend_probe.inspect import probe
        with self.assertRaisesRegex(ValueError, "ablation requires"):
            probe("unused", Path("unused"), Path("unused"), (1,1), 4,
                  Path("unused"), patch="local-guard-barrier", skip_source=1)

    def test_context_requires_a_watched_pixel(self):
        from tools.backend_probe.inspect import probe
        with self.assertRaisesRegex(ValueError, "watched pixel"):
            probe("unused", Path("unused"), Path("unused"), (1, 1), 4,
                  Path("unused"), context=True)


@unittest.skipUnless(os.environ.get("CHROMAPATH_OPEN_WASM") and os.environ.get("CHROMAPATH_TEST_NODE"),
                     "Optional open-stroke WASI integration; see backend_probe/README.md")
class OpenStrokeBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np
        from PIL import Image
        from src.preprocess import preprocess_colors
        from src.vectorize import preprocess_image
        from tools.backend_probe.inspect import probe
        from tools.geometry_experiment import render
        from tools.geometry_fixtures import reference_svg, PALETTE
        from tools.local_split_fixtures import reference_svg as extra_svg
        from tools.geometry_metrics import palette_labels
        cls.node = os.environ["CHROMAPATH_TEST_NODE"]
        cls.wasm = Path(os.environ["CHROMAPATH_OPEN_WASM"])
        Path("outputs").mkdir(exist_ok=True)
        cls.temp = TemporaryDirectory(prefix="test-open-stroke-", dir="outputs")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.results, cls.inputs = {}, {}
        for scene, size, watch, fixture in (("thin-lines", 384, 138*384+164, extra_svg),
                                            ("seam", 192, 40*192+20, reference_svg)):
            directory = cls.root / scene
            directory.mkdir()
            source = directory / "reference.svg"
            source.write_text(fixture(scene, size, .5), encoding="utf-8")
            render(cls.node, directory, "input", [dict(input=str(source.resolve()),
                   output=str((directory / "input.png").resolve()), scale=1)])
            prep = preprocess_colors(directory / "input.png", directory / "prepared.png")
            image = preprocess_image(directory / "prepared.png")
            rgba = directory / "input.rgba"
            rgba.write_bytes(image.tobytes())
            cls.inputs[scene] = (image, rgba, prep["filter_speckle"], watch)
            cls.results[scene] = {}
            for mode in ("control", "barrier", "ring", "ribbon"):
                stem = directory / mode
                svg = probe(cls.node, cls.wasm, rgba, image.size, prep["filter_speckle"], stem,
                            "" if mode == "control" else f"local-guard-{mode}", watch, context=True)
                pixels = np.asarray(Image.frombytes("RGBA", image.size, stem.with_suffix(".rgba").read_bytes()))
                events = [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]
                cls.results[scene][mode] = dict(svg=svg, pixels=pixels,
                    labels=palette_labels(pixels[:,:,:3], PALETTE), events=events)

    def test_closed_band_guard_preserves_line_edges(self):
        r = self.results["thin-lines"]
        self.assertGreater(int(r["barrier"]["pixels"][138, 164, 0]), 250)
        for mode in ("ring", "ribbon"):
            self.assertEqual(r[mode]["pixels"][138,164].tolist(), r["control"]["pixels"][138,164].tolist())
            self.assertEqual(r[mode]["svg"], r["control"]["svg"])
            self.assertTrue(any(e["event"] == "local_veto" and e.get("kind") == "closed_barrier"
                                for e in r[mode]["events"]))

    def test_rust_ring_veto_matches_independent_background_connectivity(self):
        import cv2
        import numpy as np
        events = self.results["thin-lines"]["ring"]["events"]
        ids = {e["from"] for e in events if e["event"] == "local_veto" and e.get("kind") == "closed_barrier"}
        checked = 0
        for e in events:
            if e["event"] != "context" or e["stage"] != "whole" or e["source"] not in ids:
                continue
            self.assertTrue(e["source_complete"])
            mask = np.zeros((e["height"]+2, e["width"]+2), np.uint8)
            for p, _ in e["source_points"]:
                mask[p//e["width"]+1, p%e["width"]+1] = 1
            # Padding identifies the exterior; additional background components are holes.
            self.assertGreater(cv2.connectedComponents(1-mask, connectivity=4)[0]-2, 0)
            checked += 1
        self.assertGreater(checked, 0)

    def test_context_is_observation_only_and_control_is_native(self):
        from tools.backend_probe.inspect import probe
        from tools.fringe_experiment import trace
        for scene, (image, rgba, speckle, watch) in self.inputs.items():
            self.assertEqual(self.results[scene]["control"]["svg"], trace(image, speckle))
            svg = probe(self.node, self.wasm, rgba, image.size, speckle,
                        self.root / f"unobserved-{scene}", "local-guard-ribbon", watch)
            self.assertEqual(svg, self.results[scene]["ribbon"]["svg"])

    def test_segmented_fringe_and_coverage_remain_protected(self):
        import numpy as np
        from tools.fringe_experiment import fringe_metrics
        result = self.results["seam"]["ribbon"]
        self.assertEqual(sum(v["foreign_area_px"] for v in fringe_metrics(result["labels"],192,.5,1).values()), 0)
        for results in self.results.values():
            for r in results.values():
                self.assertTrue(np.all(r["pixels"][:,:,3] == 255))

    def test_zero_filter_bypasses_new_guards(self):
        from tools.backend_probe.inspect import probe
        from tools.fringe_experiment import trace
        image, rgba, _, watch = self.inputs["seam"]
        for mode in ("chain", "ring", "open", "ribbon2", "ribbon"):
            svg = probe(self.node, self.wasm, rgba, image.size, 0, self.root / f"zero-{mode}",
                        f"local-guard-{mode}", watch)
            self.assertEqual(svg, trace(image,0))

    def test_four_background_pixels_causally_change_later_line_assignment(self):
        from tools.backend_probe.inspect import probe
        image, rgba, speckle, watch = self.inputs["thin-lines"]
        stem = self.root / "single-intervention"
        # ID is observed in this fixed fixture, never a condition in the candidate.
        probe(self.node, self.wasm, rgba, image.size, speckle, stem,
              "local-guard-barrier", watch, context=True, skip_source=3866)
        pixel = list(stem.with_suffix(".rgba").read_bytes()[watch*4:watch*4+4])
        self.assertEqual(pixel, self.results["thin-lines"]["control"]["pixels"][138,164].tolist())
        events = [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]
        self.assertEqual([e["source"] for e in events if e["event"]=="context_intervention"], [3866])
