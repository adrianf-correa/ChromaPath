#!/usr/bin/env bash
# Execute manually INSIDE the Ubuntu VM. No production activation/deploy.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ "$(uname -s)" != "Linux" || "$(uname -m)" != "x86_64" ]]; then
  echo "Required: Ubuntu Linux x86_64. Send the inventory before continuing."; exit 2
fi
if [[ "$(id -u)" == "0" ]]; then
  echo "Run as the regular Ubuntu user, not root."; exit 2
fi
if ! command -v python3.12 >/dev/null; then
  echo "Python 3.12 is missing. Do not replace it with another version; send the inventory."; exit 2
fi
mkdir -p .linux-tools runtime/linux-validation validation-results
python3.12 -m venv .venv-linux
source .venv-linux/bin/activate
python -m tools.ubuntu_vm.verify_bundle
python -m pip install --require-hashes -r deploy/requirements-linux.lock
python -m pip check

# Same Node release, official Linux x64 binary, checksum fetched/verified on Windows.
task_archive=.linux-tools/node-v24.14.1-linux-x64.tar.xz
if [[ ! -f "$task_archive" ]]; then
  curl --fail --location --proto '=https' --tlsv1.2 \
    https://nodejs.org/dist/v24.14.1/node-v24.14.1-linux-x64.tar.xz -o "$task_archive"
fi
printf '%s  %s\n' \
  84d38715d449447117d05c3e71acd78daa49d5b1bfa8aacf610303920c3322be "$task_archive" | sha256sum --check -
tar -xJf "$task_archive" -C .linux-tools
export PATH="$PWD/.linux-tools/node-v24.14.1-linux-x64/bin:$PATH"
node --version
npm --version
cp validation-assets/package.json validation-assets/package-lock.json runtime/linux-validation/
(cd runtime/linux-validation && SHARP_IGNORE_GLOBAL_LIBVIPS=1 npm ci --include=optional)

# Rust installer is local-user only. Read the official script before running it.
if ! command -v rustup >/dev/null; then
  curl --fail --proto '=https' --tlsv1.2 https://sh.rustup.rs -o .linux-tools/rustup-init.sh
  echo "Rustup is missing. Inspect .linux-tools/rustup-init.sh, then run:"
  echo "sh .linux-tools/rustup-init.sh -y --profile minimal --default-toolchain 1.90.0"
  echo "source \"$HOME/.cargo/env\""
  echo "bash deploy/ubuntu-vm-setup.sh"
  exit 2
fi
rustup toolchain install 1.90.0 --profile minimal
rustc +1.90.0 --version
cargo +1.90.0 --version
cargo +1.90.0 build --locked --manifest-path tools/fit_terms_probe/Cargo.toml \
  --target-dir .linux-tools/fitter-target
cp .linux-tools/fitter-target/debug/chromapath-fit-terms-probe runtime/linux-validation/fitter.exe
chmod 700 runtime/linux-validation/fitter.exe
cp validation-assets/backend.wasm runtime/linux-validation/backend.wasm
python -m tools.ubuntu_vm.check
echo "Runtime checks passed; still experimental. Run the validation steps in the guide."
