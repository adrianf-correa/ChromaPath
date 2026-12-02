"""Production boundary and exact frozen-core contract, independent of corpus IDs."""
import ast
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
from src.oracle import core
from src.oracle.pipeline import Runtime, conditions, evaluate, candidates
from src.vectorize import vectorize_image

ROOT = Path(__file__).resolve().parents[1]


class FrozenCoreTests(unittest.TestCase):
    def test_extracted_function_bodies_are_exact(self):
        provenance = json.loads((ROOT / "src/oracle/provenance.json").read_text())
        source = ast.parse((ROOT / "src/oracle/core.py").read_text())
        nodes = {n.name: n for n in source.body if isinstance(n, ast.FunctionDef)}
        for name, expected in provenance["functions"].items():
            with self.subTest(name=name):
                self.assertEqual(hashlib.sha256(ast.dump(nodes[name], include_attributes=False).encode()).hexdigest(),
                                 expected["ast_sha256"])
                old = ast.parse((ROOT / expected["source"]).read_text())
                old_node = next(n for n in old.body if isinstance(n, ast.FunctionDef) and n.name == name)
                self.assertEqual(ast.dump(nodes[name], include_attributes=False), ast.dump(old_node, include_attributes=False))

    def test_renderer_source_is_the_approved_source(self):
        self.assertEqual((ROOT / "src/oracle/render.cjs").read_bytes(), (ROOT / "tools/render_gate_strips.cjs").read_bytes())

    def test_all_27_registered_sampling_conditions(self):
        actual = conditions()
        self.assertEqual(len(actual), 27)
        for scale in (2, 4, 8):
            self.assertEqual(sum(s == scale for s, _, _ in actual), 9)
            self.assertIn((scale, (.5, .5), 3), actual)

    def test_exact_banded_integration_for_every_registered_grid(self):
        rng = np.random.default_rng(628)
        for scale, phase, pad in conditions():
            with self.subTest(scale=scale, phase=phase, pad=pad):
                pixels = rng.integers(0, 256, (5*scale+2*pad, 7*scale+2*pad, 3), dtype=np.uint8)
                np.testing.assert_array_equal(core.integrate_bands(pixels, scale, 7, 5, phase, pad, native_rows=2),
                                              core.integrate_cells(pixels, scale, 7, 5, phase, pad))

    def test_strict_dominance_without_epsilon(self):
        reals = [dict(scores={"normal": 1., "start": np.nextafter(1., 0.)},
                      ranking=core.rankings({"normal": 1., "start": np.nextafter(1., 0.)})) for _ in conditions()]
        self.assertEqual(core.comparisons(reals, ["normal", "start"])["paired_dominant_candidate"], "start")

    def test_exact_tie_abstains(self):
        scores = {"normal": 1., "start": 1.}
        reals = [dict(scores=scores, ranking=core.rankings(scores)) for _ in conditions()]
        self.assertIsNone(core.comparisons(reals, list(scores))["paired_dominant_candidate"])

    def test_rank_changes_abstain(self):
        scores = [{"normal": 1., "start": 2.}, {"normal": 2., "start": 1.}]
        reals = [dict(scores=s, ranking=core.rankings(s)) for s in scores]
        self.assertIsNone(core.comparisons(reals, ["normal", "start"])["paired_dominant_candidate"])

    def test_geometric_alias_is_not_a_distinct_preference(self):
        scores = {"normal": 7.}
        self.assertIsNone(core.comparisons([dict(scores=scores, ranking=core.rankings(scores))], ["normal"])["paired_dominant_candidate"])

    def test_production_evaluator_keeps_frozen_rgb_alpha_policy(self):
        image = Image.new("RGBA", (1, 1), (7, 9, 13, 0))
        def pixels(name, source, size, scale, phase, padding):
            return np.array([[[7, 9, 13] if name == "end" else [255, 255, 255]]], dtype=float), 0
        result = evaluate({"normal": "normal-svg", "end": "end-svg"}, image, None, None, pixels)
        self.assertEqual(result["winner"], "end")
        self.assertTrue(all(r["scores"]["end"] == 0 for r in result["realizations"]))
        self.assertEqual(len(result["realizations"]), 27)

    def test_no_eligible_segment_never_calls_the_fitter(self):
        with patch("src.oracle.pipeline.core.observe") as fit:
            sources, result = candidates(Path("not-used"), {"selected": None}, None)
        fit.assert_not_called()
        self.assertEqual(sources, {})
        self.assertEqual(result["status"], "not_assessable")

    def test_recursive_fit_does_not_retry_another_segment(self):
        registered = dict(selected=dict(points=[[0.,0.], [1.,1.], [2.,0.]], indices=[0,1,2]))
        observation = dict(tangents=[[1.,0.],[-1.,0.]], t=[0.,.5,1.], would_split_after_initial=True)
        with patch("src.oracle.pipeline.core.observe", side_effect=[dict(old=observation, normal=observation),
                    dict(start=observation, end=observation, both=observation)]) as observe:
            sources, result = candidates(Path("not-used"), registered, Runtime(Path("."), "node"))
        self.assertEqual(observe.call_count, 2)
        self.assertEqual(sources, {})
        self.assertEqual(result["status"], "not_assessable")


class ProductionBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.input = Path(self.temp.name) / "input.png"
        self.output = Path(self.temp.name) / "output.svg"
        Image.new("RGBA", (3, 3), "red").save(self.input)

    def test_legacy_is_default_and_never_loads_oracle(self):
        with patch("src.vectorize.vtracer.convert_pixels_to_svg", return_value="<svg/>") as legacy, \
                patch("src.oracle.pipeline.convert") as oracle:
            vectorize_image(self.input, self.output, simplify_colors=False)
        oracle.assert_not_called()
        self.assertEqual(legacy.call_count, 1)
        self.assertEqual(self.output.read_text(), "<svg/>")

    def test_controlled_profile_writes_exact_approved_svg(self):
        with patch("src.oracle.pipeline.convert", return_value=("approved", {})) as oracle, \
                patch("src.vectorize.vtracer.convert_pixels_to_svg") as legacy:
            vectorize_image(self.input, self.output, use_oracle=True, filter_speckle=2)
        legacy.assert_not_called()
        self.assertEqual(oracle.call_args.args[1], 2)
        self.assertEqual(self.output.read_text(), "approved")

    def test_ineligible_input_keeps_exact_legacy_output(self):
        with patch("src.oracle.pipeline.convert", return_value=(None, {})), \
                patch("src.vectorize.vtracer.convert_pixels_to_svg", return_value="<svg/>"), \
                patch("src.vectorize.simplify_svg_colors", return_value=("legacy", {})):
            vectorize_image(self.input, self.output, use_oracle=True)
        self.assertEqual(self.output.read_text(), "legacy")

    def test_runtime_failure_does_not_silently_degrade_or_overwrite(self):
        self.output.write_text("previous")
        with patch("src.oracle.pipeline.convert", side_effect=RuntimeError("wrong pinned renderer")):
            with self.assertRaises(RuntimeError):
                vectorize_image(self.input, self.output, use_oracle=True)
        self.assertEqual(self.output.read_text(), "previous")

    def test_oracle_rejects_nonfinal_color_stage(self):
        with patch("src.oracle.pipeline.convert") as convert:
            with self.assertRaises(ValueError):
                vectorize_image(self.input, self.output, use_oracle=True, simplify_colors=False)
        convert.assert_not_called()

    def test_runtime_environment_removes_external_experiment_flags(self):
        runtime = Runtime(Path(self.temp.name), "node")
        with patch.dict("os.environ", {"CHROMAPATH_PATCH": "unapproved", "CHROMAPATH_ORACLE_RUNTIME": "elsewhere"}):
            env = runtime.environment()
        self.assertFalse(any(k.startswith("CHROMAPATH_") for k in env))
        self.assertEqual(env["NODE_PATH"], str(Path(self.temp.name) / "node_modules"))

    def test_missing_runtime_fails_explicitly(self):
        with self.assertRaisesRegex(RuntimeError, "Runtime frozen-oracle"):
            Runtime(Path(self.temp.name), "node").verify()


if __name__ == "__main__":
    unittest.main()
