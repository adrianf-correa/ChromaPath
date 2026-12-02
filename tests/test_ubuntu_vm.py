"""Portable preparation checks, not claims of Linux runtime/quality approval."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.ubuntu_vm.verify_bundle import verify
from tools.ubuntu_vm.runtime import ValidationRuntime
from tools.ubuntu_vm.worker import LinuxExecutor
from api.job_worker import LocalExecutor


class UbuntuPreparationTests(unittest.TestCase):
    def test_snapshot_verifies_bytes_and_rejects_changed_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "source.py").write_bytes(b"original")
            manifest = {"files": {"source.py": hashlib.sha256(b"original").hexdigest()}}
            (root / "ubuntu-bundle-manifest.json").write_text(json.dumps(manifest))
            verify(root)
            (root / "source.py").write_bytes(b"changed")
            with self.assertRaisesRegex(RuntimeError, "changed"):
                verify(root)

    def test_runtime_cannot_silently_validate_windows(self):
        with patch("tools.ubuntu_vm.runtime.sys.platform", "win32"):
            with self.assertRaisesRegex(RuntimeError, "real Linux"):
                ValidationRuntime(Path("missing"), "missing").verify()

    def test_worker_reuses_original_owned_process_supervisor(self):
        executor = LinuxExecutor(None, None, allow_oracle=True)
        job = {"profile": "frozen-oracle"}
        with patch.object(LocalExecutor, "run_process") as original:
            executor.run_process(job, Path("in.png"), Path("out.svg"), Path("scratch"))
        original.assert_called_once_with(job, Path("in.png"), Path("out.svg"), Path("scratch"))
        self.assertEqual(executor.command[-4:],
                         ["tools.ubuntu_vm.convert_job", "in.png", "out.svg", "frozen-oracle"])

    def test_http_launcher_changes_only_worker_module(self):
        from tools.ubuntu_vm.http_check import worker_command
        before = ["python", "-B", "-m", "api.job_worker", "--once", "--allow-oracle"]
        after = worker_command(before)
        self.assertEqual(before[3], "api.job_worker")
        self.assertEqual(after, before[:3] + ["tools.ubuntu_vm.worker"] + before[4:])
        self.assertEqual(worker_command(["node", "worker.cjs"]), ["node", "worker.cjs"])
