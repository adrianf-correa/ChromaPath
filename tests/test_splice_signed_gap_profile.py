"""Focused checks for the experimental signed-profile measurement."""
import unittest

import numpy as np

from tools.splice_signed_gap_profile import cumulative, outward, physical_profile, stats


class SignedGapProfileTests(unittest.TestCase):
    def test_filled_side_is_unchanged_when_traversal_reverses(self):
        # A vertical boundary: filled region is to the right of x=10.
        mask = np.zeros((80, 80), dtype=np.float32)
        mask[:, 40:] = 1
        positions = np.asarray([[10.0, y] for y in (5., 10., 15.)])
        forward = np.repeat([[0., 1.]], 3, axis=0)
        normal, _ = outward(forward, positions, mask, (0, 0, 20, 20), 4)
        reversed_normal, _ = outward(-forward, positions, mask, (0, 0, 20, 20), 4)
        np.testing.assert_allclose(normal, reversed_normal)
        np.testing.assert_allclose(normal, np.repeat([[-1., 0.]], 3, axis=0))

    def test_physical_arc_is_the_same_after_reversal(self):
        points = np.asarray([[0., 0.], [1., 0.2], [2., 0.]])
        s, forward, tangent, length = physical_profile(points, (0, 2))
        _, backward, reverse_tangent, reverse_length = physical_profile(points[::-1], (0, 2))
        np.testing.assert_allclose(forward, backward[::-1])
        np.testing.assert_allclose(tangent, -reverse_tangent[::-1], atol=1e-9)
        self.assertAlmostEqual(length, reverse_length)
        self.assertAlmostEqual(s[0], 0.)
        self.assertAlmostEqual(s[-1], 1.)

    def test_signed_profile_records_both_lobes_without_threshold(self):
        result = stats(np.asarray([-1., 0., 1.]), 10.)
        self.assertAlmostEqual(result['mean_px'], 0.)
        self.assertAlmostEqual(result['absolute_integral_px2'], 5.)
        self.assertAlmostEqual(result['out_width_px'], 5.)
        self.assertAlmostEqual(result['in_width_px'], 5.)
        self.assertAlmostEqual(cumulative([-1., 0., 1.], 10.)[-1], 0.)
        self.assertAlmostEqual(cumulative([1., 0., 1.], 10.)[-1], 5.)


if __name__ == '__main__':
    unittest.main()
