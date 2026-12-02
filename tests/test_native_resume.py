"""Only new one-shot resume guards and AOM evidence checks; no old suites or native build."""
from pathlib import Path
import tempfile
import unittest

from tools.ubuntu_vm.native_resume import require_fresh_outputs, check_aom_probe, check_aom_link, resume


class NativeResumeTests(unittest.TestCase):
    def test_empty_resume_folder_allowed_existing_marker_or_log_refused(self):
        for name in ('resume-started.json', 'resume-build-report.json', 'resume-build.log', 'aom-resume-probe.c', 'aom-resume-probe'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as raw:
                p = Path(raw)
                require_fresh_outputs(p)
                original = b'preserve this evidence'
                (p / name).write_bytes(original)
                with self.assertRaises(RuntimeError):
                    require_fresh_outputs(p)
                self.assertEqual((p / name).read_bytes(), original)

    def test_aom_exact_version_bits_and_string_required(self):
        exact = str(3 << 16 | 14 << 8 | 1) + ' v3.14.1\n'
        self.assertEqual(check_aom_probe(exact), exact.strip())
        for actual in (str(3 << 16 | 15 << 8) + ' v3.15.0', str(3 << 16 | 14 << 8 | 1) + ' v3.15.0'):
            with self.assertRaises(RuntimeError):
                check_aom_probe(actual)

    def test_actual_aom_archive_participation_required_not_metadata_only(self):
        archive = Path('/private/target/lib/libaom.a')
        check_aom_link(str(archive) + '(aom_codec.c.o) aom_codec_version', archive)
        for text in ('AOM 3.14.1', 'aom_codec_version', str(archive) + ' not linked'):
            with self.assertRaises(RuntimeError):
                check_aom_link(text, archive)

    def test_both_authorizations_required_before_any_execution(self):
        for authorized, diagnostics in ((False, False), (True, False), (False, True)):
            with self.assertRaises(RuntimeError):
                resume(Path('/not-used'), authorized, diagnostics)


if __name__ == '__main__':
    unittest.main()
