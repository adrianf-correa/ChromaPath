"""Check the one-assignment junction diagnostic, not candidate acceptance."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.backend_probe.inspect import probe


class JunctionLossArgumentTests(unittest.TestCase):
    def reject(self, **overrides):
        arguments = dict(patch="local-guard-contact", watch=5883, context=True,
                         reassign_contact=(262, 5883, 552))
        arguments.update(overrides)
        with patch("tools.backend_probe.inspect.subprocess.run") as run:
            with self.assertRaises(ValueError):
                probe("unused", Path("unused.wasm"), Path("unused.rgba"),
                      (192, 192), 4, Path("unused-output"), **arguments)
            run.assert_not_called()

    def test_reassignment_requires_context_and_a_watched_pixel(self):
        self.reject(context=False)
        self.reject(watch=None)

    def test_reassignment_requires_exact_contact_mode(self):
        for mode in ("", "local-long", "local-guard-anchor", "local-guard-union",
                     "local-guard-support", "local-guard-contact-extra"):
            with self.subTest(mode=mode):
                self.reject(patch=mode)

    def test_reassignment_requires_three_exact_integer_values(self):
        for values in ((), (262,), (262, 5883), (262, 5883, 552, 1)):
            with self.subTest(values=values):
                self.reject(reassign_contact=values)
        for position in range(3):
            for invalid in (-1, True, False, 1.0, "1", None):
                values = [262, 5883, 552]
                values[position] = invalid
                with self.subTest(position=position, invalid=invalid):
                    self.reject(reassign_contact=values)

    def test_source_and_target_ids_must_be_positive(self):
        self.reject(reassign_contact=(0, 5883, 552))
        self.reject(reassign_contact=(262, 5883, 0))

    def test_pixel_must_be_within_the_supplied_image(self):
        self.reject(reassign_contact=(262, 192*192, 552))
        self.reject(reassign_contact=(262, 192*192 + 1, 552))

    def test_reassignment_cannot_mix_with_other_interventions(self):
        self.reject(skip_source=262)
        self.reject(bypass_veto_sources=(262,))
        self.reject(pin_contact=(262, 5883, 552))


class JunctionLossEnvironmentTests(unittest.TestCase):
    def run_probe(self, **arguments):
        inherited = {
            "PATH": "retained", "CHROMAPATH_REASSIGN_CONTACT": "1,2,3",
            "CHROMAPATH_PIN_CONTACT": "9,9,9", "CHROMAPATH_CONTEXT": "1",
            "CHROMAPATH_PATCH": "local-guard-contact", "CHROMAPATH_SKIP_SOURCE": "262",
            "CHROMAPATH_BYPASS_VETO_SOURCES": "262", "CHROMAPATH_UNKNOWN": "must-not-leak",
        }
        svg = '<svg xmlns="http://www.w3.org/2000/svg"/>'
        with TemporaryDirectory(prefix="test-junction-loss-", dir=Path.cwd()) as directory:
            def fake_run(command, **kwargs):
                Path(command[-2]).write_text(svg, encoding="utf-8")
                return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

            with patch.dict(os.environ, inherited, clear=True):
                with patch("tools.backend_probe.inspect.subprocess.run", side_effect=fake_run) as run:
                    result = probe("unused", Path("unused.wasm"), Path("unused.rgba"),
                                   (192, 192), 4, Path(directory) / "result", **arguments)
                    run.assert_called_once()
                    environment = run.call_args.kwargs["env"]
                self.assertEqual(dict(os.environ), inherited)
            self.assertEqual(result, svg)
        self.assertEqual(environment["PATH"], "retained")
        return {key: value for key, value in environment.items() if key.startswith("CHROMAPATH_")}

    def test_inherited_reassignment_does_not_enable_an_intervention(self):
        self.assertEqual(self.run_probe(), {})

    def test_only_explicit_reassignment_is_forwarded_and_pixel_zero_is_valid(self):
        self.assertEqual(self.run_probe(patch="local-guard-contact", watch=0, context=True,
                                       reassign_contact=(262, 0, 552)), {
            "CHROMAPATH_PATCH": "local-guard-contact", "CHROMAPATH_PROBE_LOG": "1",
            "CHROMAPATH_WATCH": "0", "CHROMAPATH_CONTEXT": "1",
            "CHROMAPATH_REASSIGN_CONTACT": "262,0,552",
        })


@unittest.skipUnless(os.environ.get("CHROMAPATH_JUNCTION_LOSS_WASM")
                     and os.environ.get("CHROMAPATH_TEST_NODE"),
                     "Optional junction-loss WASI integration")
class JunctionLossBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.preprocess import preprocess_colors
        from src.vectorize import preprocess_image
        from tools.geometry_experiment import render
        from tools.local_split_fixtures import reference_svg

        cls.node = os.environ["CHROMAPATH_TEST_NODE"]
        cls.wasm = Path(os.environ["CHROMAPATH_JUNCTION_LOSS_WASM"])
        Path("outputs").mkdir(exist_ok=True)
        cls.temp = TemporaryDirectory(prefix="test-junction-loss-backend-", dir="outputs")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        # These IDs identify this generated diagnostic fixture only.
        cls.source, cls.watch, cls.target = 262, 30*192 + 123, 552
        reference = cls.root / "reference.svg"
        reference.write_text(reference_svg("curved-stroke", 192, .5), encoding="utf-8")
        render(cls.node, cls.root, "input", [dict(input=str(reference.resolve()),
               output=str((cls.root / "input.png").resolve()), scale=1)])
        prep = preprocess_colors(cls.root / "input.png", cls.root / "prepared.png")
        cls.image = preprocess_image(cls.root / "prepared.png")
        cls.rgba = cls.root / "input.rgba"
        cls.rgba.write_bytes(cls.image.tobytes())
        cls.speckle = prep["filter_speckle"]
        cls.results = {}
        for name, mode, intervention in (
            ("control", "", {}),
            ("union", "local-guard-union", {}),
            ("contact", "local-guard-contact", {}),
            ("tip", "local-guard-contact-tip", {}),
            ("reassigned", "local-guard-contact", {
                "reassign_contact": (cls.source, cls.watch, cls.target)}),
            ("reassigned-solid", "local-guard-contact", {
                "reassign_contact": (cls.source, cls.watch, 323)}),
            ("skip262", "local-guard-contact", {"skip_source": cls.source}),
            ("skip552", "local-guard-contact", {"skip_source": cls.target}),
        ):
            stem = cls.root / name
            svg = probe(cls.node, cls.wasm, cls.rgba, cls.image.size, cls.speckle,
                        stem, mode, cls.watch, context=True, **intervention)
            cls.results[name] = dict(svg=svg, rgba=stem.with_suffix(".rgba").read_bytes(),
                                     events=cls.read_events(stem))

    @staticmethod
    def read_events(stem):
        return [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]

    def source_context(self, name, stage):
        contexts = [e for e in self.results[name]["events"] if e["event"] == "context"
                    and e["source"] == self.source and e["stage"] == stage]
        self.assertEqual(len(contexts), 1, (name, stage))
        self.assertTrue(contexts[0]["source_complete"])
        return contexts[0]

    def test_control_matches_native_backend(self):
        from tools.fringe_experiment import trace
        self.assertEqual(self.results["control"]["svg"], trace(self.image, self.speckle))

    def test_context_is_observation_only(self):
        stem = self.root / "unobserved"
        svg = probe(self.node, self.wasm, self.rgba, self.image.size, self.speckle,
                    stem, "local-guard-contact")
        self.assertEqual(svg, self.results["contact"]["svg"])
        self.assertEqual(stem.with_suffix(".rgba").read_bytes(), self.results["contact"]["rgba"])

    def test_reassignment_changes_only_the_requested_accepted_assignment(self):
        events = self.results["reassigned"]["events"]
        interventions = [e for e in events if e["event"] == "contact_reassignment"]
        self.assertEqual(interventions, [dict(event="contact_reassignment", source=self.source,
                                             pixel=self.watch, target=self.target, previous=2)])
        # "proposal" is logged BEFORE contact protection; only compare the final
        # accepted maps, so mask expansion is not mistaken for the intervention.
        before = dict(self.source_context("contact", "accepted")["source_points"])
        after = dict(self.source_context("reassigned", "accepted")["source_points"])
        self.assertEqual(set(before), set(after))
        self.assertEqual({p for p in before if before[p] != after[p]}, {self.watch})
        self.assertEqual(before[self.watch], 2)
        self.assertEqual(after[self.watch], self.target)
        position = events.index(interventions[0])
        outcome = next(e for e in events[position+1:]
                       if e["event"] in ("local_split", "contact_rejected")
                       and e["from"] == self.source)
        self.assertEqual(outcome["event"], "local_split")
        self.assertTrue(outcome["coverage"])
        self.assertTrue(outcome["attached"])
        self.assertEqual(sum(count for _, count in outcome["destinations"]), len(after))

    def test_reassignment_target_is_a_direct_thin_neighbour(self):
        context = self.source_context("contact", "proposal")
        cells = {pixel: before for pixel, before, _ in context["cells"]}
        self.assertEqual(cells[self.watch], self.source)
        self.assertEqual(cells[self.watch+1], self.target)
        regions = {r["id"]: r for r in context["regions"]}
        self.assertEqual(regions[self.target]["perimeter"], regions[self.target]["area"])

    def test_singleton_tip_recovers_local_curve_without_fixture_ids(self):
        import numpy as np
        from src.svg_postprocess import simplify_svg_colors
        from tools.geometry_experiment import read_labels, render
        from tools.geometry_metrics import geometry_metrics
        from tools.local_split_fixtures import GUARD_SCENES

        events = [e for e in self.results["tip"]["events"] if e["event"] == "contact_tip"]
        self.assertEqual(events, [dict(event="contact_tip", **{"from": self.source},
                                       pixel=self.watch, previous=2, target=323)])
        self.assertEqual(self.results["tip"]["svg"], self.results["reassigned-solid"]["svg"])
        self.assertEqual(self.results["tip"]["rgba"], self.results["reassigned-solid"]["rgba"])
        before = dict(self.source_context("contact", "accepted")["source_points"])
        after = dict(self.source_context("tip", "accepted")["source_points"])
        self.assertEqual({p for p in before if before[p] != after[p]}, {self.watch})

        jobs = [dict(input=str((self.root / "reference.svg").resolve()),
                     output=str((self.root / "reference-4x.png").resolve()), scale=4)]
        for name in ("union", "contact", "tip"):
            path = self.root / f"{name}-final.svg"
            path.write_text(simplify_svg_colors(self.results[name]["svg"])[0], encoding="utf-8")
            jobs.append(dict(input=str(path.resolve()),
                             output=str((self.root / f"{name}-4x.png").resolve()), scale=4))
        render(self.node, self.root, "tip-geometry", jobs)
        reference = read_labels(self.root / "reference-4x.png")
        actual = {name: read_labels(self.root / f"{name}-4x.png")
                  for name in ("union", "contact", "tip")}
        box = GUARD_SCENES["curved-stroke"]["regions"]["ellipse"]
        left, top, right, bottom = [round((v + .5) * 4) for v in box]
        def uncovered(name):
            ref = reference[top:bottom, left:right]
            candidate = actual[name][top:bottom, left:right]
            return np.count_nonzero((ref != 0) & (candidate == 0)) / 16
        self.assertLess(uncovered("tip"), uncovered("contact"))
        self.assertEqual(uncovered("tip"), uncovered("union"))
        self.assertLessEqual(geometry_metrics(reference, actual["tip"], 4)["silhouette"]["boundary_max_px"],
                             geometry_metrics(reference, actual["union"], 4)["silhouette"]["boundary_max_px"])

    def test_all_observed_variants_preserve_complete_coverage(self):
        for name, result in self.results.items():
            with self.subTest(name=name):
                self.assertEqual(len(result["rgba"]), 192*192*4)
                self.assertEqual(set(result["rgba"][3::4]), {255})
                for event in result["events"]:
                    if event["event"] == "local_split":
                        self.assertTrue(event["coverage"])
                        self.assertTrue(event["attached"])
                        self.assertEqual(sum(n for _, n in event["destinations"]), event["area"])

    def test_zero_filter_does_not_execute_reassignment(self):
        from tools.fringe_experiment import trace
        stem = self.root / "zero"
        svg = probe(self.node, self.wasm, self.rgba, self.image.size, 0,
                    stem, "local-guard-contact", self.watch, context=True,
                    reassign_contact=(self.source, self.watch, self.target))
        self.assertEqual(svg, trace(self.image, 0))
        self.assertFalse(any(e["event"] == "contact_reassignment" for e in self.read_events(stem)))

    def test_single_source_ablations_separate_first_divergence_from_later_effect(self):
        for name, source, comparator in (("skip262", self.source, "union"),
                                         ("skip552", self.target, "contact")):
            with self.subTest(name=name):
                result, expected = self.results[name], self.results[comparator]
                actual = [e["source"] for e in result["events"]
                          if e["event"] == "context_intervention"]
                self.assertEqual(actual, [source])
                self.assertEqual(result["svg"], expected["svg"])
                self.assertEqual(result["rgba"], expected["rgba"])


if __name__ == "__main__":
    unittest.main()
