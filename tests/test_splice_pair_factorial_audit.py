"""Causal identities and parameter correspondence of the isolated 2x2 audit."""
import unittest
import numpy as np
from tools.splice_pair_factorial_audit import factorial, parameter_change, signature


class PairFactorialTests(unittest.TestCase):
    def test_mixed_term_is_not_assigned_to_either_main_effect(self):
        result=factorial({'00':1.,'10':3.,'01':2.,'11':8.})
        self.assertEqual(result['tangent'],2.)
        self.assertEqual(result['parameter'],1.)
        self.assertEqual(result['mixed'],4.)
        self.assertEqual(result['total'],7.)

    def test_vector_decomposition_does_not_add_norms(self):
        r=factorial({'00':[0.,0.],'10':[1.,0.],'01':[-1.,0.],'11':[0.,0.]})
        self.assertEqual(r['total'],[0.,0.])
        self.assertEqual(r['mixed'],[0.,0.])

    def test_parameter_change_is_explained_by_prefix_and_total_chords(self):
        points=np.asarray([[0.,0.],[1.,1.],[2.,0.],[3.,0.],[4.,0.]])
        original=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
        original/=original[-1]
        native=np.asarray([0.,.5,.75,1.])
        r=parameter_change(points,[0,2,3,4],original,native)
        self.assertGreater(r['total_chord_loss_px'],0.)
        self.assertEqual(r['max_delta_index'],2)
        self.assertEqual(r['changed_indices'],[2,3])

    def test_reuse_requires_identical_points_directions_and_parameters(self):
        p=np.asarray([[0,0],[1,1],[2,0]])
        a=signature(p,[[1,0],[-1,0]],[0,.5,1])
        self.assertEqual(a,signature(p.copy(),[[1,0],[-1,0]],[0,.5,1]))
        self.assertNotEqual(a,signature(p,[[1,0],[-1,0]],[0,.5000000000000001,1]))


if __name__=='__main__': unittest.main()
