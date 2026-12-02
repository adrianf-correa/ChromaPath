"""Pair algebra and profile diagnostics; not experimental acceptance rules."""
import unittest
import numpy as np
from tools.splice_pair_weight_audit import continuous_vector_max, curve_interaction, pair_solution


class PairWeightTests(unittest.TestCase):
    def test_joint_interaction_is_cross_term_of_changed_inverse(self):
        c=np.asarray([[3.,.4],[.4,4.]]); x=np.asarray([8.,9.])
        cp=np.asarray([[.2,.03],[.03,.3]]); xp=np.asarray([.7,.6])
        cq=np.asarray([[.4,.01],[.01,.2]]); xq=np.asarray([1.,.8])
        result=pair_solution(c,x,cp,xp,cq,xq)
        np.testing.assert_allclose(result['interaction_alpha'],result['cross_term_prediction'],atol=1e-14)
        self.assertGreater(np.linalg.norm(result['interaction_alpha']),0)

    def test_pair_order_does_not_change_joint_solution(self):
        c=np.asarray([[3.,.4],[.4,4.]]); x=np.asarray([8.,9.])
        cp=np.asarray([[.2,.03],[.03,.3]]); xp=np.asarray([.7,.6])
        cq=np.asarray([[.4,.01],[.01,.2]]); xq=np.asarray([1.,.8])
        a=pair_solution(c,x,cp,xp,cq,xq); b=pair_solution(c,x,cq,xq,cp,xp)
        np.testing.assert_allclose(a['delta_joint'],b['delta_joint'],atol=1e-14)

    def test_inverse_channels_sum_to_the_exact_interaction(self):
        c=np.asarray([[3.,.4],[.4,4.]]); x=np.asarray([8.,9.])
        cp=np.asarray([[.2,.03],[.03,.3]]); xp=np.asarray([.7,.6])
        cq=np.asarray([[.4,.01],[.01,.2]]); xq=np.asarray([1.,.8])
        r=pair_solution(c,x,cp,xp,cq,xq)
        np.testing.assert_allclose(np.asarray(r['inverse_direct_channel'])+r['inverse_cross_channel'],r['interaction_alpha'],atol=1e-14)

    def test_continuous_maximum_does_not_depend_on_grid(self):
        controls=np.asarray([[0.,0.],[0.,1.],[0.,1.],[0.,0.]])
        r=continuous_vector_max(controls)
        self.assertAlmostEqual(r['max_px'],.75)
        self.assertAlmostEqual(r['t'],.5)

    def test_adding_control_deltas_exactly_adds_same_t_curve_vectors(self):
        base=np.asarray([[0.,0.],[1.,0.],[2.,0.],[3.,0.]])
        p=base.copy(); p[1,1]=.2
        q=base.copy(); q[2,1]=-.1
        predicted=p+q-base
        result=curve_interaction(base,p,q,predicted,1)
        self.assertLess(result['max_same_t_interaction_px'],1e-14)

    def test_opposite_perturbations_can_cancel_in_controls(self):
        base=np.asarray([[0.,0.],[1.,0.],[2.,0.],[3.,0.]])
        p=base.copy(); p[1,1]=.2
        q=2*base-p
        result=curve_interaction(base,p,q,base,1)
        self.assertLess(result['max_same_t_interaction_px'],1e-14)


if __name__=='__main__': unittest.main()
