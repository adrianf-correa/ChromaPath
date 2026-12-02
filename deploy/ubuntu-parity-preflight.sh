#!/usr/bin/env bash
# Packaged as run-preflight.sh at the supplemental kit root. NO INSTALL/BUILD.
set -euo pipefail
task_kit="$(cd -- "$(dirname -- "$0")" && pwd -P)"
task_project="$HOME/chromapath-vm/ChromaPath-validation"
task_python="$task_project/.venv-linux/bin/python"
if [[ ! -x "$task_python" ]]; then
  echo "Existing Ubuntu venv not found at $task_python. Do not reinstall; report this path."
  exit 2
fi
exec "$task_python" -B "$task_kit/tools/ubuntu_vm/parity_plan.py" \
  --project "$task_project" \
  --output "$task_project/validation-results/parity-preflight-20261014.json"
