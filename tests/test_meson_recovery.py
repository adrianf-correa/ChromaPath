"""Only new recovery preparation checks; no old suites, compilation or oracle."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from tools.ubuntu_vm.native_meson_recovery import resume_recipe, validate_wheel, inventory
from tools.ubuntu_vm.native_recipe import adapt

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'outputs/backend-investigation/ubuntu-vm/native-alignment-20261014/sources/posix.sh'
WHEEL = ROOT / 'outputs/backend-investigation/ubuntu-vm/meson-recovery-20261014/meson-1.11.0-py3-none-any.whl'


class MesonRecoveryTests(unittest.TestCase):
    def test_official_wheel_record_metadata_and_universal_platform(self):
        pin = json.loads((ROOT / 'deploy/ubuntu-meson-recovery.lock.json').read_text())['meson']
        self.assertGreater(validate_wheel(WHEEL, pin), 200)

    def test_changed_wheel_pin_rejected(self):
        pin = json.loads((ROOT / 'deploy/ubuntu-meson-recovery.lock.json').read_text())['meson']
        pin['sha256'] = '0' * 64
        with self.assertRaises(RuntimeError):
            validate_wheel(WHEEL, pin)

    def test_wheel_escaping_paths_rejected_even_when_hash_matches(self):
        with tempfile.TemporaryDirectory() as raw:
            p = Path(raw) / 'test.whl'
            with zipfile.ZipFile(p, 'w') as z:
                z.writestr('../escape', b'x')
            pin = {'bytes':p.stat().st_size, 'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
            with self.assertRaises(RuntimeError):
                validate_wheel(p, pin)

    def test_resume_preserves_suffix_and_skips_completed_stages(self):
        recipe, _ = adapt(SOURCE.read_text())
        result = resume_recipe(recipe)
        marker = 'mkdir ${DEPS}/harfbuzz\n'
        self.assertEqual(result[result.index(marker):], recipe[recipe.index(marker):])
        self.assertNotIn('mkdir ${DEPS}/zlib-ng\n', result)
        self.assertNotIn('mkdir ${DEPS}/archive\n', result)
        self.assertNotIn('build_freetype -Dharfbuzz=disabled\n', result)
        self.assertIn('build_freetype -Dharfbuzz=enabled\n', result)
        self.assertIn('CHROMAPATH_RESUME_REVIEWED', result)
        self.assertEqual(result.count('_build-meson-1.11.0'), 3)
        self.assertNotIn('rm -rf', result)

    def test_modified_checkpoint_anchors_refused(self):
        recipe, _ = adapt(SOURCE.read_text())
        with self.assertRaises(RuntimeError):
            resume_recipe(recipe.replace('mkdir ${DEPS}/fontconfig\n', 'changed\n'))

    def test_inventory_detects_existing_artifact_change(self):
        with tempfile.TemporaryDirectory() as raw:
            p = Path(raw)
            (p / 'archive.a').write_bytes(b'original')
            before = inventory(p)
            self.assertEqual(inventory(p), before)
            (p / 'archive.a').write_bytes(b'changed')
            self.assertNotEqual(inventory(p), before)


if __name__ == '__main__':
    unittest.main()
