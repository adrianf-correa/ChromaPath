"""Independent checks for algebraic attribution, derivatives and closure."""
import unittest
import numpy as np
from tools.splice_pair_algebra_audit import all_orders, beta, numerator_denominator, solve


class PairAlgebraTests(unittest.TestCase):
    def test_shapley_splits_interaction_and_is_order_independent(self):
        def evaluate(s):
            return 7+2*('a' in s)-3*('b' in s)+8*({'a','b'} <= s)
        result = all_orders(('a','b'),evaluate)
        reverse = all_orders(('b','a'),evaluate)
        self.assertEqual(result['shapley'],{'a':6.,'b':1.})
        self.assertEqual(result['interaction_beyond_main'],8.)
        self.assertEqual(result['shapley'],reverse['shapley'])

    def test_three_component_shapley_allocates_pair_and_triple_terms(self):
        def evaluate(s):
            return 3*('a' in s)+6*({'a','b'} <= s)+9*({'a','b','c'} <= s)
        result = all_orders(('a','b','c'),evaluate)
        self.assertEqual(result['shapley'],{'a':9.,'b':6.,'c':3.})
        self.assertEqual(len(result['orders']),6)

    def test_analytic_gradient_matches_independent_linear_solver(self):
        v = np.asarray([2.,-.4,1.5,3.,4.])
        result = solve(v)
        def independent(x):
            return np.linalg.solve([[x[0],x[1]],[x[1],x[2]]],x[3:])[1]
        derivatives = []
        for i in range(5):
            step = np.zeros(5); step[i] = 1e-5
            derivatives.append((independent(v+step)-independent(v-step))/(2e-5))
        np.testing.assert_allclose(list(result['gradient_beta'].values()),derivatives,atol=1e-9,rtol=0)

    def test_numerator_denominator_preserve_interaction_without_double_counting(self):
        old = np.asarray([2.,-.4,1.5,3.,4.]); new = old.copy(); new[1] = -.6
        result = numerator_denominator(old,new[1],old[3:])['decomposition']
        self.assertAlmostEqual(result['total'],beta(new)-beta(old),12)
        self.assertAlmostEqual(sum(result['shapley'].values()),result['total'],12)
        self.assertGreater(result['interaction_beyond_main'],0)


if __name__ == '__main__': unittest.main()
