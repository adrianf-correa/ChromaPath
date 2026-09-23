"""Arguments/isolation for the experimental junction fitter, not image quality."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.backend_probe.inspect import probe


class NeckFitArgumentTests(unittest.TestCase):
    def test_unknown_variant_rejected_before_execution(self):
        with patch('tools.backend_probe.inspect.subprocess.run') as run:
            with self.assertRaises(ValueError):
                probe('unused', Path('unused'), Path('unused'), (8, 8), 4,
                      Path('unused'), fit_variant='fixture-specific')
            run.assert_not_called()

    def test_trace_requires_persisted_log(self):
        with patch('tools.backend_probe.inspect.subprocess.run') as run:
            with self.assertRaises(ValueError):
                probe('unused', Path('unused'), Path('unused'), (8, 8), 4,
                      Path('unused'), fit_trace=True)
            run.assert_not_called()

    def environment(self, **options):
        with TemporaryDirectory(dir=Path.cwd(), prefix='test-neck-fit-') as directory:
            def fake(command, **kwargs):
                Path(command[-2]).write_text('<svg/>', encoding='utf-8')
                return subprocess.CompletedProcess(command, 0, '', '')
            inherited = {'CHROMAPATH_FIT_VARIANT': 'support-join', 'CHROMAPATH_FIT_TRACE': '1',
                         'CHROMAPATH_FIT_REPRESENTATION': 'reverse:last'}
            with patch.dict(os.environ, inherited):
                with patch('tools.backend_probe.inspect.subprocess.run', side_effect=fake) as run:
                    probe('unused', Path('unused'), Path('unused'), (8, 8), 4,
                          Path(directory)/'result', **options)
                    return run.call_args.kwargs['env']

    def test_inherited_candidate_flags_do_not_leak(self):
        env = self.environment()
        self.assertNotIn('CHROMAPATH_FIT_VARIANT', env)
        self.assertNotIn('CHROMAPATH_FIT_TRACE', env)
        self.assertNotIn('CHROMAPATH_FIT_REPRESENTATION', env)

    def test_only_explicit_candidate_is_enabled(self):
        env = self.environment(fit_variant='junction-back', fit_trace=True, watch=0)
        self.assertEqual(env['CHROMAPATH_FIT_VARIANT'], 'junction-back')
        self.assertEqual(env['CHROMAPATH_FIT_TRACE'], '1')

    def test_curvature_candidate_is_explicit_and_isolated(self):
        env = self.environment(fit_variant='curvature-back')
        self.assertEqual(env['CHROMAPATH_FIT_VARIANT'], 'curvature-back')
        self.assertNotIn('CHROMAPATH_FIT_TRACE', env)

    def test_fit_representation_is_explicit_and_validated(self):
        env = self.environment(fit_representation='reverse:quarter')
        self.assertEqual(env['CHROMAPATH_FIT_REPRESENTATION'], 'reverse:quarter')
        with patch('tools.backend_probe.inspect.subprocess.run') as run:
            with self.assertRaises(ValueError):
                probe('unused', Path('unused'), Path('unused'), (8, 8), 4,
                      Path('unused'), fit_representation='reverse:fixture')
            run.assert_not_called()
