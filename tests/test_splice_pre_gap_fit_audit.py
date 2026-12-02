"""Integrity checks for local fit-causality diagnostics, not acceptance rules."""
import unittest

import numpy as np

from tools.splice_pre_gap_fit_audit import (factorial_jobs, fit_term_details,
    handle_summary, influence_profile, ordered_samples, projected_t)
from tools.splice_resampling_audit import cubic


class PreGapFitAuditTests(unittest.TestCase):
    def test_ordered_samples_preserve_physical_interpolation(self):
        points = np.asarray([[0.,0.],[3.,0.],[3.,4.]])
        samples, positions = ordered_samples(points,[7,1.5,0,5])
        np.testing.assert_allclose(samples,[[0,0],[1.5,0],[3,2],[3,4]])
        np.testing.assert_array_equal(positions,[0,1.5,5,7])

    def test_duplicate_samples_are_not_silently_reweighted(self):
        with self.assertRaises(ValueError):
            ordered_samples(np.asarray([[0.,0.],[1.,0.]]),[0,.5,.5,1])

    def test_factorial_freezes_common_t_and_separates_inserted_weight(self):
        before = np.asarray([[0.,0.],[2.,0.],[3.,1.]])
        after = np.asarray([[0.,0.],[1.,0.],[2.,0.],[3.,1.]])
        observations = ({'t':[0,.6,1], 'tangents':[[1,0],[-1,0]]},
                        {'t':[0,.2,.5,1], 'tangents':[[1,0],[0,-1]]})
        jobs, common = factorial_jobs(before,after,np.asarray([0,2,4]),np.asarray([0,1,2,4]),observations)
        np.testing.assert_array_equal(common,[0,2,3])
        np.testing.assert_allclose(jobs['001'][2],[0,.3,.6,1])
        np.testing.assert_array_equal(jobs['000'][0],before)
        np.testing.assert_allclose(jobs['010'][2],[0,.5,1])
        self.assertEqual(len(jobs),8)

    def test_projection_recovers_exact_bezier_parameters(self):
        controls = np.asarray([[0.,0.],[2.,-3.],[7.,4.],[9.,0.]])
        t = np.linspace(0,1,103)
        np.testing.assert_allclose(projected_t(controls,cubic(controls,t)),t,atol=1e-12)

    def test_control_effect_has_no_finite_interior_onset(self):
        original = np.asarray([[0.,0.],[3.,0.],[6.,0.],[9.,0.]])
        controls = original.copy()
        controls[1,1]=1
        profile = influence_profile(original,controls,1)
        self.assertEqual(profile['distance_px'][0],0)
        self.assertGreater(profile['distance_px'][1],0)
        self.assertAlmostEqual(profile['distance_px'][-1],0,places=12)
        np.testing.assert_allclose(profile['start_derivative_delta'],[0,3])
        self.assertGreater(profile['accumulated_normal_area_px2'][-1],0)

    def test_handles_and_leverage_are_geometric_not_sample_counts(self):
        controls=np.asarray([[0.,0.],[3.,0.],[6.,1.],[9.,1.]])
        summary=handle_summary(controls,controls)
        np.testing.assert_allclose(summary['handle_lengths'],[3,3])
        details=fit_term_details({'C':[[2,0],[0,3]],
            'point_terms':[[2,0,0,0,0],[0,0,3,0,0]]})
        self.assertAlmostEqual(details['leverage_sum'],2)


if __name__=='__main__':
    unittest.main()
