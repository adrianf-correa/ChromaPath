"""Geometric integrity of the experimental area attribution."""
import unittest

import numpy as np

from tools.splice_arcs_decomposition import fragment, path_contains, ribbon_area
from tools.splice_resampling_audit import cubic


class ArcsDecompositionTests(unittest.TestCase):
    def test_subcurve_keeps_the_exact_cubic_geometry(self):
        controls = np.asarray([[0., 0.], [2., -3.], [7., 4.], [9., 0.]])
        section = fragment(controls, 0.23, 0.81)
        t = np.linspace(0, 1, 101)
        np.testing.assert_allclose(cubic(section, t), cubic(controls, .23+t*(.81-.23)), atol=1e-12)

    def test_signed_ribbon_has_the_analytic_area(self):
        baseline = np.asarray([[0., 0.], [3., 0.], [6., 0.], [9., 0.]])
        curve = baseline.copy()
        curve[1:3, 1] = 1
        # y(t)=3t(1-t), x(t)=9t: integral y dx = 4.5.
        self.assertAlmostEqual(ribbon_area(baseline, curve), 4.5, places=12)

    def test_attribution_caps_cancel_even_with_different_cut_parameters(self):
        baseline = np.asarray([[0., 0.], [2., -3.], [7., 4.], [9., 0.]])
        curve = baseline.copy()
        curve[1] += [.3, -.6]
        curve[2] += [-.2, .8]
        intervals_a, intervals_b = (0, .3, .8, 1), (0, .27, .82, 1)
        areas = [ribbon_area(fragment(baseline, a, b), fragment(curve, c, d))
                 for a, b, c, d in zip(intervals_a[:-1], intervals_a[1:],
                                       intervals_b[:-1], intervals_b[1:])]
        self.assertAlmostEqual(sum(areas), ribbon_area(baseline, curve), places=12)

    def test_nonzero_fill_keeps_the_adjacent_path_hole(self):
        outer = np.asarray([[0, 0], [10, 0], [10, 10], [0, 10]], dtype=np.float32)
        hole = np.asarray([[3, 3], [3, 7], [7, 7], [7, 3]], dtype=np.float32)
        filled = path_contains([(outer, 1), (hole, -1)], np.asarray([[1, 1], [5, 5], [12, 5]]))
        np.testing.assert_array_equal(filled, [True, False, False])


if __name__ == '__main__':
    unittest.main()
