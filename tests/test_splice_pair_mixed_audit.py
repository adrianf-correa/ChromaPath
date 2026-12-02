"""Distinguish coefficient interaction from nonlinear response of saved systems."""
import unittest
import numpy as np
from tools.splice_pair_mixed_audit import decompose


class MixedSystemTests(unittest.TestCase):
    def test_additive_coefficients_can_have_nonzero_output_interaction(self):
        base = np.array([2.,-.4,1.5,3.,4.])
        tangent = np.array([0.,-.1,0.,0.,0.])
        parameter = np.array([0.,0.,0.,.2,0.])
        r = decompose({'00':base,'10':base+tangent,'01':base+parameter,'11':base+tangent+parameter})
        self.assertGreater(abs(r['mixed_beta_px']),1e-4)
        self.assertAlmostEqual(r['contributions_px']['coefficient_matrix'],0.,12)
        self.assertAlmostEqual(r['contributions_px']['coefficient_rhs'],0.,12)
        self.assertAlmostEqual(r['contributions_px']['nonlinear_additive_solve'],r['mixed_beta_px'],12)

    def test_fixed_matrix_attributes_rhs_interaction_without_solver_remainder(self):
        base = np.array([2.,-.4,1.5,3.,4.])
        t = np.array([0.,0.,0.,.1,0.]); p = np.array([0.,0.,0.,0.,.2])
        interaction = np.array([0.,0.,0.,.05,0.])
        r = decompose({'00':base,'10':base+t,'01':base+p,'11':base+t+p+interaction})
        self.assertAlmostEqual(r['contributions_px']['coefficient_matrix'],0.,12)
        self.assertAlmostEqual(r['contributions_px']['nonlinear_additive_solve'],0.,12)
        self.assertAlmostEqual(r['contributions_px']['coefficient_rhs'],r['mixed_beta_px'],12)


if __name__ == '__main__': unittest.main()
