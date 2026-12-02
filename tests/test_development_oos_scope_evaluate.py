import unittest
from unittest.mock import patch
from tools import development_oos_audit as audit
from tools import development_oos_scope_evaluate as scope


class ScopeEvaluationAdapterTests(unittest.TestCase):
    def test_adapter_does_not_replace_candidate_or_sampling_functions(self):
        old_out=audit.OUT;old_verify=audit.verify_corpus
        functions=[audit.candidates,audit.trace,audit.evaluate,audit.comparisons,audit.integrate_cells,audit.mse]
        with patch.object(scope,'validate_inputs',return_value={}):
            with scope.adapter([]):
                self.assertEqual(audit.OUT,scope.OUT)
                self.assertEqual(audit.verify_corpus(),{'cases':[]})
                self.assertEqual(functions,[audit.candidates,audit.trace,audit.evaluate,audit.comparisons,audit.integrate_cells,audit.mse])
        self.assertEqual(audit.OUT,old_out)
        self.assertIs(audit.verify_corpus,old_verify)

    def test_sampling_conditions_are_the_existing_27(self):
        conditions=[(s,p,pad) for s in audit.SCALES for p,pad in [*((p,1) for p in audit.PHASES),((.5,.5),3)]]
        self.assertEqual(len(conditions),27)
        self.assertEqual(len(set(conditions)),27)
        self.assertEqual(audit.SCALES,(2,4,8))

    def test_strict_paired_preference_and_fallback_are_unchanged(self):
        realizations=[dict(scores={'normal':2,'start':1},ranking={'winner':'start'}),
                      dict(scores={'normal':1,'start':2},ranking={'winner':'normal'})]
        self.assertIsNone(audit.comparisons(realizations,['normal','start'])['paired_dominant_candidate'])
        realizations[1]['scores']={'normal':2,'start':1};realizations[1]['ranking']={'winner':'start'}
        self.assertEqual(audit.comparisons(realizations,['normal','start'])['paired_dominant_candidate'],'start')


if __name__=='__main__':unittest.main()
