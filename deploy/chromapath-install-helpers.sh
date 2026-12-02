#!/usr/bin/env bash
# Only the 15 helper packages approved by the user's Ubuntu simulation.
# No renderer build, Rust/default change, OS upgrade, or automatic confirmation.
set -euo pipefail
if [[ "$(uname -s)" != Linux || "$(uname -m)" != x86_64 || "$(id -u)" == 0 ]]; then
  echo "Execute dentro do Ubuntu x86_64 como usuario normal: bash ~/chromapath-install-helpers.sh"
  exit 2
fi
task_packages=(
  cmake=4.2.3-2ubuntu2
  nasm=3.01-1
  meson=1.10.1-1ubuntu2
  ninja-build=1.13.2-1
  pkgconf=2.5.1-4
  autoconf=2.72-3.1ubuntu2
  automake=1:1.18.1-3build1
  gperf=3.3-1
  m4=1.4.21-1
  autotools-dev=20240727.1build1
  cmake-data=4.2.3-2ubuntu2
  libjsoncpp26=1.9.6-5
  librhash1=1.4.6-1.1
  libpkgconf7=2.5.1-4
  pkgconf-bin=2.5.1-4
)
task_missing=false
for task_item in "${task_packages[@]}"; do
  task_name="${task_item%%=*}"
  task_expected="${task_item#*=}"
  task_observed="$(dpkg-query -W -f='${Status}|${Version}' "$task_name" 2>/dev/null || true)"
  if [[ "$task_observed" == "install ok installed|$task_expected" ]]; then
    continue
  fi
  if [[ "$task_observed" == "install ok installed|"* ]]; then
    echo "Versao existente diferente em $task_name. Pare e envie a saida; nao substituiremos pacotes."
    exit 2
  fi
  task_missing=true
done
if [[ "$task_missing" == false ]]; then
  echo "As 15 versoes ja estao instaladas. Nenhuma instalacao sera repetida."
  exit 0
fi
echo "Confira o plano do apt antes de confirmar. Nenhum pacote existente deve ser atualizado ou removido."
echo "Se o plano mudar ou der erro, cancele e envie a saida. Nao inicie a build do renderer."
sudo apt-get --no-upgrade --no-remove install "${task_packages[@]}"
