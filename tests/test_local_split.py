import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from tools.local_split_metrics import topology, audit_split_events, assert_preserved_topology


class LocalSplitMetricTests(unittest.TestCase):
    def test_bridge_loss_is_rejected_without_palette_change(self):
        control = np.zeros((30, 30), np.uint8)
        control[8:20, 2:10] = 1
        control[8:20, 20:28] = 1
        control[13:15, 10:20] = 1
        candidate = control.copy()
        candidate[:, 10:20] = 0
        self.assertEqual(set(np.unique(control)), set(np.unique(candidate)))
        with self.assertRaisesRegex(AssertionError, "components changed from 1 to 2"):
            assert_preserved_topology(control, candidate)

    def test_identical_topology_passes(self):
        labels = np.zeros((20, 20), np.uint8)
        labels[4:16, 4:16] = 1
        assert_preserved_topology(labels, labels.copy())

    def test_topology_distinguishes_hole_and_disconnection(self):
        labels = np.zeros((30, 30), np.uint8)
        labels[4:20, 4:20] = 1
        labels[8:16, 8:16] = 0
        labels[24:26, 24:26] = 1
        result = topology(labels)["1"]
        self.assertEqual((result["components"], result["holes"]), (2, 1))

    def test_split_audit_rejects_missing_pixels(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            event = dict(event="local_split", area=10, destinations=[[1, 3], [2, 6]],
                         coverage=True, attached=True)
            path.write_text(json.dumps(event))
            with self.assertRaises(AssertionError):
                audit_split_events(path)

    def test_split_audit_rejects_detached_part(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            path.write_text(json.dumps(dict(event="local_split", area=3,
                            destinations=[[1, 3]], coverage=True, attached=False)))
            with self.assertRaises(AssertionError):
                audit_split_events(path)


@unittest.skipUnless(os.environ.get("CHROMAPATH_LOCAL_WASM") and os.environ.get("CHROMAPATH_TEST_NODE"),
                     "Optional Rust/Node integration; see backend_probe/README.md")
class LocalSplitBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PIL import Image
        from tools.geometry_experiment import render
        from tools.geometry_fixtures import reference_svg, PALETTE
        from tools.geometry_metrics import palette_labels
        from tools.backend_probe.inspect import probe
        cls.node = os.environ["CHROMAPATH_TEST_NODE"]
        cls.wasm = Path(os.environ["CHROMAPATH_LOCAL_WASM"])
        Path("outputs").mkdir(exist_ok=True)
        cls.temp = TemporaryDirectory(prefix="test-local-split-", dir="outputs")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.directory = Path(cls.temp.name)
        source = cls.directory / "reference.svg"
        source.write_text(reference_svg("seam", 192, .5))
        image_path = cls.directory / "input.png"
        render(cls.node, cls.directory, "input", [dict(input=str(source.resolve()),
               output=str(image_path.resolve()), scale=1)])
        with Image.open(image_path) as image:
            cls.image = image.convert("RGBA")
        cls.rgba = cls.directory / "input.rgba"
        cls.rgba.write_bytes(cls.image.tobytes())
        cls.results = {}
        for name, patch in (("control", ""), ("long", "local-long")):
            stem = cls.directory / name
            svg = probe(cls.node, cls.wasm, cls.rgba, (192,192), 4, stem, patch, 7700)
            segmented = np.asarray(Image.frombytes("RGBA", (192,192), stem.with_suffix(".rgba").read_bytes()))
            cls.results[name] = (svg, segmented, palette_labels(segmented[:,:,:3], PALETTE))

    def test_control_is_exact_native_api(self):
        from tools.fringe_experiment import trace
        self.assertEqual(self.results["control"][0], trace(self.image, 4))

    def test_local_partition_removes_segmented_fringe_without_losing_coverage(self):
        from tools.fringe_experiment import fringe_metrics
        areas = {name: sum(v["foreign_area_px"] for v in fringe_metrics(result[2], 192, .5, 1).values())
                 for name, result in self.results.items()}
        self.assertGreater(areas["control"], 100)
        self.assertEqual(areas["long"], 0)
        self.assertTrue(np.all(self.results["long"][1][:,:,3] == 255))
        for label in ("1", "2"):
            self.assertEqual(topology(self.results["control"][2])[label]["components"],
                             topology(self.results["long"][2])[label]["components"])
        audit = audit_split_events(self.directory / "long.jsonl")
        self.assertGreater(audit["multiple_destinations"], 0)

    def test_zero_speckle_does_not_activate_local_partition(self):
        from tools.backend_probe.inspect import probe
        from tools.fringe_experiment import trace
        result = probe(self.node, self.wasm, self.rgba, (192,192), 0,
                       self.directory / "unfiltered", "local-long", 7700)
        self.assertEqual(result, trace(self.image, 0))
        self.assertEqual(audit_split_events(self.directory / "unfiltered.jsonl")["operations"], 0)


if __name__ == "__main__":
    unittest.main()
