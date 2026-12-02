"""New preparation-only checks; no renderer/fitter/oracle invocation."""
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from tools.ubuntu_vm.native_inputs import source_urls
from tools.ubuntu_vm.native_prepare import archive_members, check_graph, verify_files, vendor_crates
from tools.ubuntu_vm.native_recipe import adapt

ROOT = Path(__file__).resolve().parents[1]


def archive_with(name, link=None):
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w") as out:
        info = tarfile.TarInfo(name)
        if link is not None:
            info.type = tarfile.SYMTYPE
            info.linkname = link
        out.addfile(info)
    raw.seek(0)
    return tarfile.open(fileobj=raw)


def cargo_lock(version="1.0.0", checksum="a" * 64, include=True):
    return ('version = 4\n' + ('[[package]]\nname = "sample"\nversion = ' + json.dumps(version) +
            '\nsource = "registry+https://github.com/rust-lang/crates.io-index"\nchecksum = ' +
            json.dumps(checksum) + '\n' if include else '[[package]]\nname = "workspace"\nversion = "1.0.0"\n'))


class NativePreparationTests(unittest.TestCase):
    def test_source_expansion_pins_only_intended_versions_and_notices(self):
        script = ('$CURL https://example.test/glib/$(without_patch $VERSION_GLIB)/glib-${VERSION_GLIB}.tar.xz | tar xJ\n'
                  '$CURL https://example.test/aom-${VERSION_AOM}.tar.gz | tar xz\n'
                  '$CURL https://example.test/VER-${VERSION_FREETYPE//./-}.tar.gz | tar xz\n'
                  '$CURL -O https://raw.githubusercontent.com/lovell/sharp-libvips/main/THIRD-PARTY-NOTICES.md\n')
        result = source_urls(script, {"VERSION_GLIB": "2.89.4", "VERSION_AOM": "3.14.1", "VERSION_FREETYPE": "2.14.3"})
        self.assertEqual(result[:3], ["https://example.test/glib/2.89/glib-2.89.4.tar.xz",
                                     "https://example.test/aom-3.14.1.tar.gz", "https://example.test/VER-2-14-3.tar.gz"])
        self.assertNotIn("/main/", result[3])

    def test_unknown_shell_expression_never_evaluated(self):
        with self.assertRaises(RuntimeError):
            source_urls('$CURL https://example.test/$(touch forbidden).tar.gz | tar xz', {})

    def test_archive_escape_absolute_and_external_link_refused(self):
        for name, link in [("../file", None), ("/file", None), ("root/link", "../../file"), ("root/link", "/etc/file")]:
            with self.subTest(name=name, link=link), archive_with(name, link) as archive:
                with self.assertRaises(RuntimeError):
                    archive_members(archive)

    def test_archive_regular_and_internal_link_allowed(self):
        with archive_with("root/file") as archive:
            self.assertEqual(len(archive_members(archive)), 1)
        with archive_with("root/sub/link", "../file") as archive:
            self.assertEqual(len(archive_members(archive)), 1)

    def test_effective_cargo_lock_subset_allowed_update_refused(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            before, after = directory / "original.lock", directory / "effective.lock"
            before.write_text(cargo_lock())
            after.write_text(cargo_lock(include=False))
            self.assertEqual(check_graph(before, after)["added_or_updated_packages"], 0)
            for data in (cargo_lock(version="1.0.1"), cargo_lock(checksum="b" * 64)):
                after.write_text(data)
                with self.assertRaises(RuntimeError):
                    check_graph(before, after)

    def test_manifest_path_escape_and_hash_mismatch_refused(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            path = directory / "file"
            path.write_bytes(b"fixed")
            verify_files(directory, {"file": hashlib.sha256(b"fixed").hexdigest()})
            for files in ({"../file": "a" * 64}, {"file": "a" * 64}):
                with self.assertRaises(RuntimeError):
                    verify_files(directory, files)

    def test_vendor_metadata_matches_archive_and_files(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            kit, scratch = directory / "kit", directory / "scratch"
            kit.mkdir(); scratch.mkdir(); (kit / "crates").mkdir()
            source = kit / "crates/sample-1.0.0.crate"
            with tarfile.open(source, "w:gz") as archive:
                data = b"fixed source"
                info = tarfile.TarInfo("sample-1.0.0/src/lib.rs")
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
            checksum = hashlib.sha256(source.read_bytes()).hexdigest()
            lock = {"packages": [{"name": "sample", "version": "1.0.0", "file": source.name, "sha256": checksum}]}
            vendor = vendor_crates(kit, scratch, lock)
            recorded = json.loads((vendor / "sample-1.0.0/.cargo-checksum.json").read_text())
            self.assertEqual(recorded, {"files": {"src/lib.rs": hashlib.sha256(data).hexdigest()}, "package": checksum})

    def test_actual_recipe_retains_options_and_blocks_execution(self):
        source = ROOT / "outputs/backend-investigation/ubuntu-vm/native-alignment-20261014/sources/posix.sh"
        if not source.exists():
            self.skipTest("Pinned source artifact absent; this optional audit does not download it")
        recipe = source.read_text()
        draft, operations = adapt(recipe)
        self.assertIn('CHROMAPATH_RECIPE_REVIEWED', draft)
        self.assertNotIn('rm -rf', draft)
        self.assertNotIn('cargo update --workspace', draft)
        self.assertNotIn('-j$(nproc)', draft)
        self.assertIn('-DCONFIG_AV1_HIGHBITDEPTH=1 -DCONFIG_WEBM_IO=0', draft)
        self.assertIn('-DUHDR_MAX_DIMENSION=65500', draft)
        self.assertIn('-Dauto_features=enabled', draft)
        original_options = [line.strip() for line in recipe.splitlines() if line.lstrip().startswith('-D')]
        normalized = draft.replace(' -Wl,-Map=${CHROMAPATH_BUILD_ROOT}/vips-link.map', '')
        draft_options = [line.strip() for line in normalized.splitlines() if line.lstrip().startswith('-D')]
        self.assertEqual(original_options, draft_options)
        self.assertEqual(len(operations), 17)


if __name__ == "__main__":
    unittest.main()
