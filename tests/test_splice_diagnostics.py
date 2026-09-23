"""Checks for measurement tools used only by the experimental fit audit."""
import unittest

from tools.seam_splice_quality import segment_metrics
from tools.splice_direction_audit import curve_locus_distance, retraction_decision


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


if __name__ == "__main__":
    unittest.main()
