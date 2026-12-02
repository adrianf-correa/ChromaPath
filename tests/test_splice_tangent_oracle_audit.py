"""Physical endpoint identity and isolation of the experimental oracle."""
import unittest
import numpy as np
from tools.splice_tangent_oracle_audit import physical_arc, endpoint_tangents, tangent_choice


class TangentOracleTests(unittest.TestCase):
    def setUp(self):
        self.cycle = np.array([[0.,0.],[2.,1.],[4.,0.],[4.,-3.],[0.,-3.]])
        self.arc = self.cycle[:3]
        self.witnesses = np.array([[1.,.5],[3.,.5]])

    def test_arc_identity_ignores_cycle_origin_and_direction(self):
        for shift in range(len(self.cycle)):
            for direction in (1,-1):
                cycle = np.roll(self.cycle,shift,axis=0)[::direction]
                actual = physical_arc(cycle,self.arc[0],self.arc[-1],self.witnesses)
                np.testing.assert_array_equal(actual,self.arc)
                reverse = physical_arc(cycle,self.arc[-1],self.arc[0],self.witnesses)
                np.testing.assert_array_equal(reverse,self.arc[::-1])
                np.testing.assert_allclose(endpoint_tangents(reverse),endpoint_tangents(self.arc)[::-1])

    def test_collinear_insertions_do_not_change_physical_tangent(self):
        enriched = np.array([p for i,a in enumerate(self.cycle)
            for p in (a,(a+self.cycle[(i+1)%len(self.cycle)])/2)])
        recovered = physical_arc(enriched,self.arc[0],self.arc[-1],self.witnesses)
        np.testing.assert_array_equal(recovered,self.arc)

    def test_wrong_physical_witness_is_not_silently_matched(self):
        with self.assertRaises(AssertionError):
            physical_arc(self.cycle,self.arc[0],self.arc[-1],np.array([[99.,99.]]))

    def test_ablations_replace_only_requested_endpoint_without_mutation(self):
        old = np.array([[1.,0.],[0.,1.]])
        native = np.array([[0.,1.],[-1.,0.]])
        for mode,expected in [('start',np.vstack((old[0],native[1]))),
                              ('end',np.vstack((native[0],old[1]))),('both',old)]:
            np.testing.assert_array_equal(tangent_choice(old,native,mode),expected)
        np.testing.assert_array_equal(native,[[0.,1.],[-1.,0.]])


if __name__ == '__main__': unittest.main()
