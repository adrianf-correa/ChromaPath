"""Checks for measurement tools used only by the experimental fit audit."""
import unittest

from tools.seam_splice_quality import segment_metrics
from tools.splice_direction_audit import curve_locus_distance, retraction_decision
from tools.splice_local_event_audit import fit_to_polyline_ratio, local_signature
from tools.splice_resampling_audit import (circular_arc_signature, event, metric,
                                           physical_gap, variants)
from tools.splice_canonical_sampling_audit import (canonical_cycle, canonical_samples,
                                                   geometric_vertices)
from tools.splice_event_budget_audit import budget_samples, describe_events, event_set
from tools.splice_joint_event_audit import longest_gap_midpoint, points_at_arc
from tools.splice_metric_divergence_audit import profile
from tools.splice_context_mask_audit import contextual_path, locate
import numpy as np


class SpliceDiagnosticsTests(unittest.TestCase):
    def test_directed_error_detects_bulge_between_sparse_samples(self):
        controls = [[1.0, 0.0], [-34.827518908111834, 35.827518908111834],
                    [0.0, 101.33223685396973], [0.0, 152.0]]
        fit = {"points": [[1.0, 0.0], [0.0, 1.0], [0.0, 152.0]],
               "raw_controls": controls, "controls": controls, "returned_curves": 1}
        result = segment_metrics(fit, 192, curve_samples=128)
        self.assertLess(result["input_to_fit_max"], 0.05)
        self.assertGreater(result["fit_to_input_max"], 15.0)
        self.assertGreater(result["arc_chord_ratio"], 1.0)
        self.assertLess(result["arc_chord_ratio"], 1.01)

    def test_same_raw_curve_can_trigger_opposite_retraction_decisions(self):
        controls = [[1.0, 0.0], [-34.827518908111834, 35.827518908111834],
                    [0.0, 101.33223685396973], [0.0, 152.0]]
        self.assertLess(curve_locus_distance(controls, list(reversed(controls))), 1e-8)
        self.assertFalse(retraction_decision(controls)["opposite_signs"])
        self.assertTrue(retraction_decision(list(reversed(controls)))["opposite_signs"])

    def test_local_event_signature_is_circular_and_direction_independent(self):
        points = [[0.0, 0.0], [3.0, 0.0], [3.0, 2.0], [0.0, 2.0]]
        expected = local_signature(points)
        for shift in range(len(points)):
            rotated = points[shift:] + points[:shift]
            self.assertEqual(expected, local_signature(rotated))
            self.assertEqual(expected, local_signature(list(reversed(rotated))))
        self.assertEqual(local_signature([[0.0, 0.0]]),
                         local_signature([[0.0, 0.0]]))

    def test_local_fit_ratio_detects_sparse_chamfer_bulge(self):
        controls = [[1.0, 0.0], [-34.827518908111834, 35.827518908111834],
                    [0.0, 101.33223685396973], [0.0, 152.0]]
        ratio, deviation = fit_to_polyline_ratio({
            "points": [[1.0, 0.0], [0.0, 1.0], [0.0, 152.0]],
            "controls": controls})
        self.assertGreater(ratio, 10.0)
        self.assertGreater(deviation, 15.0)

    def test_normalized_arc_matches_rotated_and_reversed_contour(self):
        cycle = [[0.0, 0.0], [3.0, 0.0], [3.0, 2.0], [0.0, 2.0]]
        expected = circular_arc_signature(cycle)
        for shift in range(len(cycle)):
            rotated = cycle[shift:] + cycle[:shift]
            self.assertEqual(expected, circular_arc_signature(rotated))
            self.assertEqual(expected, circular_arc_signature(list(reversed(rotated))))

    def test_exact_resampling_preserves_arc_event_and_fixed_curve_error(self):
        points = np.asarray([[1.0, 0.0], [0.0, 1.0], [0.0, 152.0]])
        controls = np.asarray([[1.0, 0.0], [-34.827518908111834, 35.827518908111834],
                               [0.0, 101.33223685396973], [0.0, 152.0]])
        original = metric(controls, points)
        original_event = event(points)
        for name, (resampled, exact) in variants(points).items():
            if not exact:
                continue
            with self.subTest(name=name):
                self.assertLess(physical_gap(points, resampled), 1e-9)
                self.assertEqual(original_event["point"], event(resampled)["point"])
                self.assertAlmostEqual(original_event["physical_s"],
                                       event(resampled)["physical_s"], places=10)
                self.assertAlmostEqual(original["bidirectional_max"],
                                       metric(controls, resampled)["bidirectional_max"], places=8)
        denser = variants(points)["all_edges_midpoint"][0]
        self.assertGreater(metric(controls, denser)["max_over_min_edge"],
                           original["max_over_min_edge"])

    def test_curve_sampling_converges_for_sparse_chamfer(self):
        points = np.asarray([[1.0, 0.0], [0.0, 1.0], [0.0, 152.0]])
        controls = np.asarray([[1.0, 0.0], [-34.827518908111834, 35.827518908111834],
                               [0.0, 101.33223685396973], [0.0, 152.0]])
        error_512 = metric(controls, points, 512)["bidirectional_max"]
        error_1024 = metric(controls, points, 1024)["bidirectional_max"]
        self.assertLess(abs(error_512 - error_1024), 0.01)

    def test_event_preserving_arc_grid_is_invariant_to_exact_insertions(self):
        points = np.asarray([[1.0, 0.0], [0.0, 1.0], [0.0, 152.0]])
        reference, _ = canonical_samples(points, 24)
        self.assertTrue(any(np.array_equal(p, points[1]) for p in reference))
        for name, (sampled, exact) in variants(points).items():
            if exact:
                with self.subTest(name=name):
                    candidate, _ = canonical_samples(sampled, 24)
                    np.testing.assert_allclose(candidate, reference, atol=1e-9)
        backward, _ = canonical_samples(points[::-1], 24)
        np.testing.assert_allclose(backward[::-1], reference, atol=1e-9)
        np.testing.assert_allclose(geometric_vertices(reference), points, atol=1e-9)

    def test_canonical_cycle_is_shift_and_direction_invariant(self):
        points = [[0.0, 0.0], [3.0, 0.0], [3.0, 2.0], [0.0, 2.0]]
        expected, _ = canonical_samples(canonical_cycle(points), 16)
        for shift in range(len(points)):
            rotated = points[shift:] + points[:shift]
            for direction in (rotated, list(reversed(rotated))):
                observed, _ = canonical_samples(canonical_cycle(direction), 16)
                np.testing.assert_allclose(observed, expected, atol=1e-9)

    def test_budget_preserves_events_and_does_not_silently_drop_overflow(self):
        points = np.asarray([[1.0, 0.0], [0.0, 1.0], [0.0, 152.0]])
        events = describe_events(points)
        chosen = event_set(events, "turn_peaks")
        self.assertEqual(chosen, [1])
        sampled, info = budget_samples(points, chosen, 8)
        self.assertEqual(len(sampled), 8)
        self.assertFalse(info["infeasible"])
        self.assertTrue(any(np.array_equal(point, points[1]) for point in sampled))
        reversed_sample, _ = budget_samples(points[::-1], [1], 8)
        np.testing.assert_allclose(reversed_sample[::-1], sampled, atol=1e-9)
        overflow, info = budget_samples(points, chosen, 2)
        self.assertIsNone(overflow)
        self.assertTrue(info["infeasible"])

    def test_exact_insertions_do_not_change_budgeted_physical_input(self):
        points = np.asarray([[1.0, 0.0], [0.0, 1.0], [0.0, 152.0]])
        expected, _ = budget_samples(points, [1], 24)
        for label, (variant, exact) in variants(points).items():
            if exact:
                with self.subTest(label=label):
                    skeleton = geometric_vertices(variant)
                    observed, _ = budget_samples(skeleton, [1], 24)
                    np.testing.assert_allclose(observed, expected, atol=1e-9)

    def test_equal_arc_gap_tie_uses_physical_point_not_direction(self):
        forward = np.asarray([[0.0, 0.0], [0.0, 4.0]])
        backward = forward[::-1].copy()
        positions = [0.0, 2.0, 4.0]
        _, left = longest_gap_midpoint(forward, positions)
        _, right = longest_gap_midpoint(backward, positions)
        np.testing.assert_allclose(points_at_arc(forward, [left]),
                                   points_at_arc(backward, [right]), atol=1e-9)

    def test_held_out_stroke_raster_detects_bulging_fit(self):
        from tools.splice_joint_event_audit import stroke_raster
        physical = np.asarray([[0.0, 0.0], [0.0, 10.0]])
        straight = np.asarray([[0.0, 0.0], [0.0, 3.0],
                               [0.0, 7.0], [0.0, 10.0]])
        bulging = np.asarray([[0.0, 0.0], [4.0, 3.0],
                              [4.0, 7.0], [0.0, 10.0]])
        self.assertEqual(stroke_raster(straight, physical)["symmetric_area"], 0)
        self.assertGreater(stroke_raster(bulging, physical)["symmetric_area"], 0)

    def test_continuous_diagnostic_is_physical_under_reversal_and_insertions(self):
        physical = np.asarray([[0.0, 0.0], [2.0, 1.0], [4.0, 0.0]])
        controls = np.asarray([[0.0, 0.0], [1.0, 1.4],
                               [3.0, 1.4], [4.0, 0.0]])
        direct = profile(controls, physical)
        reverse = profile(controls[::-1].copy(), physical[::-1].copy())
        dense = variants(physical)['all_edges_midpoint'][0]
        inserted = profile(controls, geometric_vertices(dense))
        for key in ('bidirectional_max', 'absolute_area_proxy'):
            self.assertAlmostEqual(direct[key], reverse[key], places=8)
            self.assertAlmostEqual(direct[key], inserted[key], places=8)
        self.assertAlmostEqual(direct['forward']['mean'], reverse['forward']['mean'], places=8)

    def test_contextual_path_replaces_only_contiguous_subarc(self):
        path = np.asarray([[0., 0.], [2., 0.], [2., 2.], [0., 2.]])
        segment = np.asarray([[2., 2.], [0., 2.], [0., 0.]])
        ordered, start = locate(path, segment)
        controls = np.asarray([[2., 2.], [2., 3.], [0., 3.], [0., 0.]])
        replaced = contextual_path(ordered, start, len(segment), controls)
        np.testing.assert_allclose(replaced[0], segment[0])
        np.testing.assert_allclose(replaced[2048], segment[-1])
        np.testing.assert_allclose(replaced[-1], [2., 0.])


if __name__ == "__main__":
    unittest.main()
