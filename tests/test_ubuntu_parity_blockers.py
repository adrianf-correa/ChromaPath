"""Only NEW parity-preparation tests, not repeats of the passed Linux suite."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from tools.ubuntu_vm.newline_audit import compare, normalize_eol
from tools.ubuntu_vm.parity_plan import verify_snapshot, version_tuple
from tools.ubuntu_vm.parity_compare import PixelTap, condition_key


class ParityBlockerTests(unittest.TestCase):
    def test_pixel_tap_forwards_without_hashing_json(self):
        stream = io.BytesIO(b'{"frame":1}\nabcdef{"done":1}\n')
        tap = PixelTap(stream)
        self.assertEqual(tap.readline(), b'{"frame":1}\n')
        view = bytearray(6)
        self.assertEqual(tap.readinto(view), 6)
        self.assertEqual(bytes(view), b'abcdef')
        self.assertEqual(tap.digest.hexdigest(), hashlib.sha256(b'abcdef').hexdigest())
        self.assertEqual(tap.count, 6)
        self.assertEqual(tap.readline(), b'{"done":1}\n')
        tap.reset()
        self.assertEqual(tap.count, 0)

    def test_condition_keeps_every_frozen_dimension(self):
        self.assertEqual(condition_key('normal', 4, (0.0, 0.5), 1), 'normal|4|0.0|0.5|1')

    def test_eol_only_preserves_xml_and_geometry(self):
        svg = b'<svg xmlns="http://www.w3.org/2000/svg">\n<path d="M0 0L1 1"/>\n</svg>\n'
        result = compare(svg.replace(b'\n', b'\r\n'), svg)
        self.assertTrue(result['only_crlf_lf'])
        self.assertTrue(result['xml_structure_and_all_attributes_equal'])
        self.assertEqual(result['windows_bytes'] - result['linux_bytes'], 3)

    def test_normalization_does_not_mask_geometry(self):
        a = b'<svg><path d="M0 0L1 1"/></svg>\r\n'
        b = b'<svg><path d="M0 0L2 1"/></svg>\n'
        self.assertFalse(compare(a, b)['normalized_bytes_equal'])
        self.assertFalse(compare(a, b)['geometry_style_transform_attributes_equal'])

    def test_normalization_does_not_reformat_whitespace_or_lone_cr(self):
        self.assertEqual(normalize_eol(b'a \r\nb\rc\n'), b'a \nb\rc\n')

    def test_rust_minimum_is_not_met_by_existing_190(self):
        self.assertLess(version_tuple('rustc 1.90.0 (commit)'), (1, 92, 0))
        self.assertEqual(version_tuple('rustc 1.92.0 (commit)'), (1, 92, 0))
        self.assertIsNone(version_tuple('missing'))

    def test_snapshot_cannot_escape_or_change(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch).resolve()
            data = b'original'
            (root / 'protected').write_bytes(data)
            manifest = root / 'ubuntu-bundle-manifest.json'
            manifest.write_text(json.dumps({'files': {'protected': hashlib.sha256(data).hexdigest()}}))
            self.assertEqual(verify_snapshot(root), 1)
            (root / 'protected').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'changed'):
                verify_snapshot(root)
            manifest.write_text(json.dumps({'files': {'../outside': 'unused'}}))
            with self.assertRaisesRegex(ValueError, 'escapes'):
                verify_snapshot(root)


if __name__ == '__main__':
    unittest.main()
