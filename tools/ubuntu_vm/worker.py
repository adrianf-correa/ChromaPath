"""Private VM worker: original serial supervisor with Linux runtime injection."""
import argparse
import sys
from unittest.mock import patch
from api import job_worker
from api.job_domain import Settings


class LinuxExecutor(job_worker.LocalExecutor):
    def run_process(self, job, input_path, output_path, work):
        self.command = [sys.executable, "-B", "-m", "tools.ubuntu_vm.convert_job",
                        str(input_path), str(output_path), job["profile"]]
        return super().run_process(job, input_path, output_path, work)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--allow-oracle", action="store_true")
    args = parser.parse_args()
    with patch.object(job_worker, "LocalExecutor", LinuxExecutor):
        job_worker.run_worker(Settings.environment(), args.once, args.allow_oracle)
