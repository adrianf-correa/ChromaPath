"""Integrity of pure observation-weight interventions and their diagnostics."""
import unittest
from unittest.mock import patch
from pathlib import Path
import json
import subprocess

import numpy as np

from tools.splice_frozen_weight_audit import (evaluate_fixed_objective,
    frozen_jobs, normal_solution, physical_error, point_system, rank_correlation)
from tools.splice_pre_gap_fit_audit import observe


class FrozenWeightAuditTests(unittest.TestCase):
    def test_removal_never_recalculates_common_parameters_or_directions(self):
        points=np.asarray([[0.,0.],[1.,.5],[2.,.8],[3.,.5],[4.,0.]])
        full={'t':[0,.23,.49,.76,1],'tangents':[[1,.2],[-1,.2]]}
        native={'t':[0,.5,1],'tangents':[[1,.3],[-1,.3]]}
        jobs,indices,_=frozen_jobs(points,[0,2,4],full,native)
        for i in (1,2,3):
            kept=[j for j in range(5) if j!=i]
            p,tangent,t=jobs[f'loo-{i}']
            np.testing.assert_array_equal(p,points[kept])
            np.testing.assert_array_equal(t,np.asarray(full['t'])[kept])
            self.assertIs(tangent,full['tangents'])
            self.assertEqual(indices[f'loo-{i}'],kept)

    def test_native_add_back_keeps_every_common_t_bit_exact(self):
        points=np.asarray([[0.,0.],[1.,.5],[2.,.8],[3.,.5],[4.,0.]])
        full={'t':[0,.23,.49,.76,1],'tangents':[[1,.2],[-1,.2]]}
        native={'t':[0,.6,1],'tangents':[[1,.3],[-1,.3]]}
        jobs,indices,tmap=frozen_jobs(points,[0,2,4],full,native)
        self.assertEqual(tmap[2],.6)
        for i in (1,3):
            positions=indices[f'add-native-{i}']
            parameters=jobs[f'add-native-{i}'][2]
            for j,t in zip((0,2,4),native['t']):
                self.assertEqual(parameters[positions.index(j)],t)

    def test_point_terms_reconstruct_both_sides_of_the_system(self):
        c,x=point_system([2.,-.5,3.,7.,8.])
        np.testing.assert_array_equal(c,[[2,-.5],[-.5,3]])
        np.testing.assert_array_equal(x,[7,8])

    def test_frozen_objective_partitions_without_double_counting(self):
        controls=np.asarray([[0.,0.],[1.,0.],[2.,0.],[3.,0.]])
        points=np.asarray([[0.,0.],[1.,1.],[2.,2.],[3.,0.]])
        result=evaluate_fixed_objective(controls,points,[0,1/3,2/3,1],(1,2))
        self.assertAlmostEqual(result['total_sse_px2'],5)
        self.assertAlmostEqual(sum(result['regions_sse_px2'].values()),5)
        self.assertAlmostEqual(result['regions_sse_px2']['gap'],5)

    def test_deletion_formula_and_full_objective_penalty(self):
        c=np.asarray([[3.,.4],[.4,4.]])
        x=np.asarray([8.,9.])
        ci=np.asarray([[.2,.03],[.03,.3]])
        xi=np.asarray([.7,.6])
        alpha=np.linalg.solve(c,x)
        actual=np.linalg.solve(c-ci,x-xi)-alpha
        predicted=np.linalg.solve(c-ci,ci@alpha-xi)
        np.testing.assert_allclose(actual,predicted,atol=1e-15)
        self.assertGreater(float(actual@c@actual),0)

    def test_physical_fidelity_uses_arc_distance_not_sample_index(self):
        controls=np.asarray([[0.,0.],[1.,0.],[2.,0.],[3.,0.]])
        points=np.asarray([[0.,0.],[.01,0.],[2.9,0.],[3.,0.]])
        result=physical_error(controls,points,(1,2))
        self.assertLess(result['max_distance_px'],1e-12)
        self.assertIsNone(rank_correlation([1,2,3],[0,0,0]))
        self.assertAlmostEqual(rank_correlation([1,2,3],[3,2,1]),-1)

    def test_formal_solution_does_not_claim_a_backend_guard_is_singularity(self):
        observation={'C':[[.001,0],[0,.001]],'X':[.002,.003],
            'tangents':[[1,0],[0,-1]],'fallback':True,'alpha':[0,0]}
        alpha,controls=normal_solution(observation,[[0,0],[4,1]])
        np.testing.assert_allclose(alpha,[2,3])
        np.testing.assert_allclose(controls,[[0,0],[2,0],[4,-2],[4,1]])
        # Observation of the original guard remains intact, not "fixed".
        self.assertTrue(observation['fallback'])
        self.assertEqual(observation['alpha'],[0,0])

    def test_protocol_supplies_both_overrides_without_auto_fit(self):
        completed=subprocess.CompletedProcess([],0,
            'frozen|'+json.dumps({'unconstrained_fit_skipped':True,'actual_controls':[]})+'\n','')
        with patch('tools.splice_pre_gap_fit_audit.subprocess.run',return_value=completed) as call:
            result=observe(Path('probe.exe'),{'frozen':(np.asarray([[0,0],[1,1],[2,0]]),[[1,0],[-1,0]],[0,.3,1])})
        text=call.call_args.kwargs['input'].strip().split('|')
        self.assertEqual(text[2],'1,0;-1,0')
        self.assertNotEqual(text[3],'-')
        self.assertTrue(result['frozen']['unconstrained_fit_skipped'])


if __name__=='__main__':
    unittest.main()
