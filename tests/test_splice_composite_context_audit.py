"""Tests for the isolated SVG-composition diagnostic, not production rules."""
import unittest

import numpy as np

from tools.splice_composite_context_audit import (backend_retract, replace_command,
                                                  svg_parts)


class CompositeSpliceAuditTests(unittest.TestCase):
    def test_retract_preserves_straight_curve(self):
        controls = [[0, 0], [1, 0], [2, 0], [3, 0]]
        np.testing.assert_allclose(backend_retract(controls), controls)

    def test_retract_matches_recorded_triple_contact(self):
        controls = [[48.8753080368042, 200.92282485961914],
                    [-35.80933234395077, 116.15585364119273],
                    [0, 175.0512437069565], [0, 0]]
        actual = backend_retract(controls)
        np.testing.assert_allclose(actual[1], [0, 152], atol=1e-8)
        np.testing.assert_allclose(actual[2], actual[1])

    def test_replacement_changes_only_chosen_cubic(self):
        source = ('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">'
                  '<path d="M0 0 C1 0 2 0 3 0 C4 0 5 0 6 0 Z " fill="#111111" '
                  'transform="translate(0,0)"/>'
                  '<path d="M0 1 C1 1 2 1 3 1 Z " fill="#222222" '
                  'transform="translate(0,0)"/></svg>')
        paths, parts = svg_parts(source)
        changed = replace_command(source, paths, parts[0], 1,
                                  [[3, 0], [4, 2], [5, 2], [6, 0]], np.zeros(2))
        self.assertIn('C1 0 2 0 3 0', changed)
        self.assertIn('C4 2 5 2 6 0', changed)
        self.assertIn('<path d="M0 1 C1 1 2 1 3 1 Z "', changed)


if __name__ == "__main__":
    unittest.main()
