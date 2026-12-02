import re
import unittest
from unittest.mock import patch
from tools.development_oos_scope import REVIEW, SOURCES, definition, source_url


class DevelopmentOosScopeTests(unittest.TestCase):
    def test_original_scope_review_is_complete(self):
        self.assertEqual(len(REVIEW),4)
        self.assertEqual(sum(r['scope']=='borderline' for r in REVIEW.values()),3)
        self.assertEqual(REVIEW['local-photo-c']['scope'],'out-of-scope')
        self.assertTrue(all(r['reason'] for r in REVIEW.values()))

    def test_sources_are_fixed_pngs_from_two_independent_collections(self):
        self.assertEqual(len(SOURCES),4)
        self.assertEqual(len({r['id'] for r in SOURCES}),4)
        self.assertEqual(len({r['repo'] for r in SOURCES}),2)
        for row in SOURCES:
            self.assertRegex(row['revision'],r'^[a-f0-9]{40}$')
            self.assertTrue(row['path'].endswith('.png'))
            self.assertIn(row['revision'],source_url(row))
            self.assertNotIn('/master/',source_url(row))
            self.assertNotIn('/main/',source_url(row))
            self.assertTrue(row['license'] and row['attribution'])

    def test_scope_definition_reads_readme_not_results(self):
        from pathlib import Path
        native_read=Path.read_text
        touched=[]
        def read(path,*args,**kwargs):
            touched.append(str(path))
            return native_read(path,*args,**kwargs)
        with patch.object(Path,'read_text',read):data=definition()
        self.assertEqual(touched,['README.md'])
        self.assertTrue(data['no_new_fits_or_scores'])
        self.assertFalse(data['candidate_changes'])

    def test_primary_and_limitations_are_declared_before_evaluation(self):
        d=definition()
        self.assertEqual(d['intended_primary_counts'],{'controlled':16,'external_graphics':4})
        self.assertEqual(d['limitations_only_count'],3)
        self.assertIn('no enlargement/crop/redraw/phase',d['input_policy'])
        self.assertIn('No fitting',d['sampling_and_candidate_policy'])


if __name__=='__main__':unittest.main()
