#!/usr/bin/env bash
set -euo pipefail
task_kit_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
task_project="$HOME/chromapath-vm/ChromaPath-validation"
task_python="$task_project/.venv-linux/bin/python"
if [ "$(id -u)" = 0 ]; then
  printf '%s\n' 'Execute como usuário normal, sem sudo.' >&2
  exit 2
fi
if [ ! -x "$task_python" ]; then
  printf '%s\n' 'Python existente não encontrado. Não reinstale: envie esta mensagem.' >&2
  exit 2
fi
exec "$task_python" -B "$task_kit_dir/native_prepare.py"
