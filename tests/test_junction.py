"""Validate local-contact instrumentation, not the quality of its candidates."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.backend_probe.inspect import probe


class JunctionArgumentTests(unittest.TestCase):
    def reject(self, **overrides):
        arguments = dict(patch="local-guard-union", watch=0, context=True,
                         pin_contact=(501, 33003, 424))
        arguments.update(overrides)
        with patch("tools.backend_probe.inspect.subprocess.run") as run:
            with self.assertRaises(ValueError):
                probe("unused", Path("unused.wasm"), Path("unused.rgba"),
                      (192, 192), 4, Path("unused-output"), **arguments)
            run.assert_not_called()

    def test_contact_pin_requires_context_and_a_watched_pixel(self):
        self.reject(context=False)
        self.reject(watch=None)

    def test_contact_pin_requires_support_or_union(self):
        for mode in ("", "local-long", "local-guard-ribbon", "local-guard-anchor",
                     "local-guard-contact", "local-guard-union-extra"):
            with self.subTest(mode=mode):
                self.reject(patch=mode)

    def test_contact_pin_requires_three_nonnegative_integer_values(self):
        for values in ((), (501,), (501, 33003), (501, 33003, 424, 1)):
            with self.subTest(values=values):
                self.reject(pin_contact=values)
        for position in range(3):
            for invalid in (-1, True, False, 1.0, "1", None):
                values = [501, 33003, 424]
                values[position] = invalid
                with self.subTest(position=position, invalid=invalid):
                    self.reject(pin_contact=values)

    def test_source_and_target_ids_cannot_be_zero(self):
        self.reject(pin_contact=(0, 33003, 424))
        self.reject(pin_contact=(501, 33003, 0))

    def test_contact_pin_cannot_be_combined_with_another_intervention(self):
        self.reject(skip_source=501)
        self.reject(bypass_veto_sources=(196,))


class JunctionEnvironmentTests(unittest.TestCase):
    def run_probe(self, **arguments):
        inherited = {"PATH": "retained", "CHROMAPATH_PIN_CONTACT": "9,9,9",
                     "CHROMAPATH_PATCH": "local-guard-contact", "CHROMAPATH_CONTEXT": "1",
                     "CHROMAPATH_SKIP_SOURCE": "501", "CHROMAPATH_BYPASS_VETO_SOURCES": "196",
                     "CHROMAPATH_UNKNOWN": "must-not-leak"}
        svg = '<svg xmlns="http://www.w3.org/2000/svg"/>'
        with TemporaryDirectory(prefix="test-junction-", dir=Path.cwd()) as directory:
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

    def test_inherited_contact_pin_is_never_enabled_by_default(self):
        self.assertEqual(self.run_probe(), {})

    def test_only_explicit_pin_is_forwarded_and_pixel_zero_is_valid(self):
        for mode in ("support", "union"):
            with self.subTest(mode=mode):
                self.assertEqual(self.run_probe(patch=f"local-guard-{mode}", watch=0,
                                               context=True, pin_contact=(501, 0, 424)), {
                    "CHROMAPATH_PATCH": f"local-guard-{mode}",
                    "CHROMAPATH_PROBE_LOG": "1",
                    "CHROMAPATH_WATCH": "0",
                    "CHROMAPATH_CONTEXT": "1",
                    "CHROMAPATH_PIN_CONTACT": "501,0,424",
                })


@unittest.skipUnless(os.environ.get("CHROMAPATH_JUNCTION_WASM")
                     and os.environ.get("CHROMAPATH_TEST_NODE"),
                     "Optional junction WASI integration; see backend_probe/README.md")
class JunctionBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.preprocess import preprocess_colors
        from src.vectorize import preprocess_image
        from tools.geometry_experiment import render
        from tools.local_split_fixtures import reference_svg

        cls.node = os.environ["CHROMAPATH_TEST_NODE"]
        cls.wasm = Path(os.environ["CHROMAPATH_JUNCTION_WASM"])
        Path("outputs").mkdir(exist_ok=True)
        cls.temp = TemporaryDirectory(prefix="test-junction-backend-", dir="outputs")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.watch = 171*192 + 171
        reference = cls.root / "reference.svg"
        reference.write_text(reference_svg("triple-junction", 192, .5), encoding="utf-8")
        render(cls.node, cls.root, "input", [dict(input=str(reference.resolve()),
               output=str((cls.root / "input.png").resolve()), scale=1)])
        prep = preprocess_colors(cls.root / "input.png", cls.root / "prepared.png")
        cls.image = preprocess_image(cls.root / "prepared.png")
        cls.rgba = cls.root / "input.rgba"
        cls.rgba.write_bytes(cls.image.tobytes())
        cls.speckle = prep["filter_speckle"]
        cls.results = {}
        cls.extra_contexts = {}
        for mode in ("control", "union", "anchor", "contact", "pin"):
            stem = cls.root / mode
            patch_name = "" if mode == "control" else f"local-guard-{'union' if mode == 'pin' else mode}"
            svg = probe(cls.node, cls.wasm, cls.rgba, cls.image.size, cls.speckle,
                        stem, patch_name, cls.watch, context=True,
                        pin_contact=(501, cls.watch, 424) if mode == "pin" else None)
            cls.results[mode] = dict(svg=svg, rgba=stem.with_suffix(".rgba").read_bytes(),
                                    events=cls.read_events(stem))

    @staticmethod
    def read_events(stem):
        return [json.loads(line) for line in stem.with_suffix(".jsonl").read_text().splitlines()]

    def neighbours(self, pixel):
        width, height = self.image.size
        x, y = pixel % width, pixel // width
        return [yy*width + xx for xx, yy in ((x-1, y), (x+1, y), (x, y-1), (x, y+1))
                if 0 <= xx < width and 0 <= yy < height]

    def context_at(self, mode, source, pixel):
        key = (mode, source, pixel)
        if key not in self.extra_contexts:
            events = self.results[mode]["events"]
            matching = [e for e in events if e["event"] == "context" and e["stage"] == "proposal"
                        and e["source"] == source and e["watch"] == pixel]
            if not matching:
                stem = self.root / f"witness-{mode}-{source}-{pixel}"
                svg = probe(self.node, self.wasm, self.rgba, self.image.size, self.speckle,
                            stem, f"local-guard-{mode}", pixel, context=True)
                self.assertEqual(svg, self.results[mode]["svg"])
                matching = [e for e in self.read_events(stem) if e["event"] == "context"
                            and e["stage"] == "proposal" and e["source"] == source]
            self.assertEqual(len(matching), 1, key)
            self.extra_contexts[key] = matching[0]
        return self.extra_contexts[key]

    def independent_witness_targets(self, mode, source, pixel):
        """Recompute axial witnesses from observed cells, not the candidate log."""
        context = self.context_at(mode, source, pixel)
        self.assertTrue(context["source_complete"])
        points = {p for p, _ in context["source_points"]}
        self.assertIn(pixel, points)
        cells = {p: before for p, before, _ in context["cells"]}
        regions = {region["id"]: region for region in context["regions"]}
        candidates = {key for key, region in regions.items()
                      if region["area"] >= len(points) and region["perimeter"] < region["area"]}
        width, height = self.image.size
        x, y = pixel % width, pixel // width

        def outside(dx, dy, sign):
            for step in (1, 2):
                xx, yy = x + sign*step*dx, y + sign*step*dy
                if not (0 <= xx < width and 0 <= yy < height):
                    return None
                neighbour_id = cells[yy*width + xx]
                if neighbour_id != source:
                    return neighbour_id
            return None

        observed = []
        touching = {cells[p] for p in self.neighbours(pixel)}
        for dx, dy in ((1, 0), (0, 1)):
            a, b = outside(dx, dy, -1), outside(dx, dy, 1)
            if a is None or b is None or a == 0 or b == 0:
                continue
            if (a == b or regions[a]["color"] == regions[b]["color"]) and {a, b} <= candidates:
                observed.append((candidates & touching) - {a, b})
        self.assertTrue(observed, (mode, source, pixel))
        return set.intersection(*observed)

    def contact_events(self, mode):
        return [e for e in self.results[mode]["events"] if e["event"] == "local_contact"]

    def test_control_matches_native_backend(self):
        from tools.fringe_experiment import trace
        self.assertEqual(self.results["control"]["svg"], trace(self.image, self.speckle))

    def test_protected_contacts_have_independent_axial_and_attachment_evidence(self):
        for mode in ("anchor", "contact"):
            contacts = self.contact_events(mode)
            self.assertGreater(len(contacts), 0, mode)
            for event in contacts:
                with self.subTest(mode=mode, source=event["from"]):
                    self.assertTrue(event["points_complete"])
                    self.assertTrue(event["witnesses_complete"])
                    protected = dict(event["points"])
                    witnesses = {p: set(ids) for p, ids in event["witnesses"]}
                    self.assertEqual(len(protected), event["protected_count"])
                    self.assertEqual(len(protected), len(event["points"]))
                    self.assertTrue(set(protected) <= set(witnesses))
                    for pixel, targets in witnesses.items():
                        self.assertEqual(targets, self.independent_witness_targets(mode, event["from"], pixel))
                    if mode == "anchor":
                        for pixel, target in protected.items():
                            self.assertEqual(witnesses[pixel], {target})
                    else:
                        self.assertEqual(set(protected), set(witnesses))
                        remaining = set(witnesses)
                        while remaining:
                            start = remaining.pop()
                            component, pending = {start}, [start]
                            while pending:
                                for neighbour in self.neighbours(pending.pop()):
                                    if neighbour in remaining:
                                        remaining.remove(neighbour)
                                        component.add(neighbour)
                                        pending.append(neighbour)
                            targets = set.union(*(witnesses[p] for p in component))
                            self.assertEqual(len(targets), 1)
                            self.assertEqual({protected[p] for p in component}, targets)

    def test_contact_log_is_only_a_proposal_until_partition_acceptance(self):
        for mode in ("anchor", "contact"):
            events = self.results[mode]["events"]
            for position, event in enumerate(events):
                if event["event"] != "local_contact":
                    continue
                outcome = next(e for e in events[position+1:]
                               if e["event"] in ("local_split", "contact_rejected")
                               and e["from"] == event["from"])
                if outcome["event"] == "local_split":
                    self.assertTrue(outcome["coverage"])
                    self.assertTrue(outcome["attached"])
                    self.assertEqual(sum(count for _, count in outcome["destinations"]), outcome["area"])
                else:
                    self.assertEqual(outcome["reason"], "detached")

    def test_all_variants_preserve_complete_alpha_coverage(self):
        for mode, result in self.results.items():
            with self.subTest(mode=mode):
                self.assertEqual(len(result["rgba"]), 192*192*4)
                self.assertEqual(set(result["rgba"][3::4]), {255})

    def test_context_does_not_change_candidate_output(self):
        for mode in ("anchor", "contact"):
            stem = self.root / f"unobserved-{mode}"
            svg = probe(self.node, self.wasm, self.rgba, self.image.size, self.speckle,
                        stem, f"local-guard-{mode}")
            self.assertEqual(svg, self.results[mode]["svg"])
            self.assertEqual(stem.with_suffix(".rgba").read_bytes(), self.results[mode]["rgba"])

    def test_zero_filter_preserves_native_output(self):
        from tools.fringe_experiment import trace
        expected = trace(self.image, 0)
        for mode in ("anchor", "contact"):
            svg = probe(self.node, self.wasm, self.rgba, self.image.size, 0,
                        self.root / f"zero-{mode}", f"local-guard-{mode}", self.watch, context=True)
            self.assertEqual(svg, expected)

    def test_diagnostic_pin_changes_only_the_requested_proposal_assignment(self):
        pin_events = self.results["pin"]["events"]
        interventions = [e for e in pin_events if e["event"] == "contact_intervention"]
        self.assertEqual(interventions, [dict(event="contact_intervention", source=501,
                                             pixel=self.watch, target=424, previous=2)])

        def assignment(mode, stage):
            contexts = [e for e in self.results[mode]["events"] if e["event"] == "context"
                        and e["source"] == 501 and e["stage"] == stage]
            self.assertEqual(len(contexts), 1)
            self.assertTrue(contexts[0]["source_complete"])
            return dict(contexts[0]["source_points"])

        before, proposed = assignment("union", "proposal"), assignment("pin", "proposal")
        self.assertEqual(set(before), set(proposed))
        self.assertEqual([p for p in before if before[p] != proposed[p]], [self.watch])
        self.assertEqual(proposed[self.watch], 424)
        self.assertEqual(proposed, assignment("pin", "accepted"))
        self.assertTrue(any(e["event"] == "local_split" and e["from"] == 501 for e in pin_events))
        # This verifies the intervention, not diagonal quality or final-raster equality.


if __name__ == "__main__":
    unittest.main()
