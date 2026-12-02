"""Local checks for physical-gap diagnostics (no backend or production rule)."""
import unittest

import numpy as np

from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_gap_geometry_audit import gap_geometry
from tools.splice_gap_position_audit import placements
from tools.splice_resampling_audit import length_data


class GapGeometryAuditTests(unittest.TestCase):
    def setUp(self):
        self.points = np.asarray([[0.0, 0.0], [1.0, 0.5], [2.0, 1.05],
                                  [3.0, 1.25], [4.0, 1.0]])

    def test_same_physical_gap_reversed_has_same_undirected_geometry(self):
        arc, _ = length_data(self.points)
        reverse = self.points[::-1]
        reverse_arc, _ = length_data(reverse)
        first = gap_geometry(self.points, arc, 0, 4)
        second = gap_geometry(reverse, reverse_arc, 0, 4)
        for key in ("arc_length", "chord_length", "arc_over_chord",
                    "total_abs_turn", "max_chord_deviation"):
            self.assertAlmostEqual(first[key], second[key])
        self.assertAlmostEqual(first["signed_turn"], -second["signed_turn"])

    def test_exact_collinear_insertions_do_not_change_gap(self):
        arc, _ = length_data(self.points)
        expected = gap_geometry(self.points, arc, 0, 4)
        for edge in range(len(self.points)-1):
            inserted = np.insert(self.points, edge+1,
                                 (self.points[edge]+self.points[edge+1])/2, axis=0)
            physical = geometric_vertices(inserted)
            self.assertTrue(np.array_equal(physical, self.points))
            new_arc, _ = length_data(physical)
            measured = gap_geometry(physical, new_arc, 0, 4)
            self.assertAlmostEqual(measured["arc_length"], expected["arc_length"])
            self.assertAlmostEqual(measured["max_chord_deviation"],
                                   expected["max_chord_deviation"])

    def test_each_position_adds_only_one_sample(self):
        variants, positions = placements(self.points, [0, 4], (0, 4))
        self.assertEqual(len(variants["initial"]), 2)
        for name, expected in (("arc-25", 0.25), ("arc-50", 0.5),
                               ("arc-75", 0.75)):
            self.assertEqual(len(variants[name]), 3)
            self.assertAlmostEqual(positions[name]["s_within_gap"], expected)
        self.assertEqual(len(variants["original"]), len(self.points))


if __name__ == "__main__":
    unittest.main()
