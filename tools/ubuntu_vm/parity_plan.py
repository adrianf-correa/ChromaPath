"""Read-only Linux preflight for the two parity blockers; no installs or renders.

May run from a supplemental kit outside the protected Ubuntu snapshot.
Only an optional new JSON report is written, never source or runtime files.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys


def digest(data):
    return hashlib.sha256(data).hexdigest()


def version_tuple(text):
    match = re.search(r"\b(\d+)\.(\d+)\.(\d+)\b", text)
    return tuple(map(int, match.groups())) if match else None


def run_read_only(command, *, env=None):
    try:
        result = subprocess.run(command, env=env, capture_output=True, text=True,
                                timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"ok": False, "error": type(error).__name__}
    return {"ok": result.returncode == 0, "returncode": result.returncode,
            "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def verify_snapshot(root):
    manifest = json.loads((root / "ubuntu-bundle-manifest.json").read_text(encoding="utf-8"))
    for relative, expected in manifest["files"].items():
        target = (root / relative).resolve()
        if not target.is_relative_to(root):
            raise ValueError("Snapshot entry escapes the project")
        if digest(target.read_bytes()) != expected:
            raise ValueError(f"Protected snapshot changed: {relative}")
    return len(manifest["files"])


def inspect(root, lock):
    root = root.resolve(strict=True)
    if sys.platform != "linux" or platform.machine() != "x86_64":
        raise RuntimeError("Execute this preflight inside Ubuntu x86_64, not Windows.")
    if os.getuid() == 0:
        raise RuntimeError("Use the ordinary Ubuntu user, not sudo.")
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError("Use the existing .venv-linux/bin/python (3.12).")
    count = verify_snapshot(root)
    frozen = json.loads((root / "src/oracle/provenance.json").read_text(encoding="utf-8"))
    if frozen["candidate_sha256"] != lock["expected_candidate_sha256"]:
        raise ValueError("The plan is for a different frozen candidate")
    for key, wanted in (("aom", lock["aom_target"]), ("sharp", lock["sharp"]),
                        ("vips", lock["vips"])):
        if frozen["renderer_versions"][key] != wanted:
            raise ValueError(f"Plan disagrees with frozen provenance: {key}")
    node = root / ".linux-tools/node-v24.14.1-linux-x64/bin/node"
    runtime = root / "runtime/linux-validation"
    env = dict(os.environ, NODE_PATH=str(runtime / "node_modules"))
    call = run_read_only([str(node), "-e",
        "process.stdout.write(JSON.stringify(require('sharp').versions))"], env=env)
    if not call["ok"]:
        raise RuntimeError("Existing Sharp cannot be inspected; no installation attempted")
    versions = json.loads(call["stdout"])
    expected = frozen["renderer_versions"]
    differences = {key: {"windows": expected.get(key), "linux": versions.get(key)}
                   for key in sorted(expected.keys() | versions.keys())
                   if expected.get(key) != versions.get(key)}
    tools = {}
    for name in ("cmake", "nasm", "make", "cc", "c++", "perl", "meson", "ninja",
                 "pkgconf", "autoconf", "automake", "git", "gperf", "patch",
                 "cargo-cbuild"):
        located = shutil.which(name)
        tools[name] = {"present": located is not None}
        if located:
            tools[name]["version"] = run_read_only([located, "--version"])
    # `rustup run` on an already listed toolchain does not install or switch it.
    rustup = shutil.which("rustup")
    if not rustup:
        existing = Path.home() / ".cargo/bin/rustup"
        if existing.is_file():
            rustup = str(existing)
    listing = run_read_only([rustup, "toolchain", "list"]) if rustup else {"ok": False}
    installed = []
    if listing["ok"]:
        for line in listing["stdout"].splitlines():
            name = line.split()[0]
            observed = run_read_only([rustup, "run", name, "rustc", "--version"])
            value = version_tuple(observed.get("stdout", ""))
            installed.append({"toolchain": name, "version": observed,
                              "meets_librsvg_minimum": value is not None and
                              value >= version_tuple(lock["minimum_rust_for_frozen_librsvg"])})
    sufficient = any(row["meets_librsvg_minimum"] for row in installed)
    memory = {}
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        for line in meminfo.read_text().splitlines():
            if line.split(":", 1)[0] in ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree"):
                key, value = line.split(":", 1)
                memory[key + "_KiB"] = int(value.split()[0])
    return {
        "status": "source_alignment_pending_manual_review" if differences else
                  "versions_match_but_result_parity_not_yet_demonstrated",
        "linux_executed": True, "snapshot_files_verified": count,
        "renderer_differences": differences, "versions_only": True,
        "minimum_rust_for_full_bundle": lock["minimum_rust_for_frozen_librsvg"],
        "installed_rust": installed, "compatible_rust_already_installed": sufficient,
        "additional_toolchain_permission_needed_if_missing": not sufficient,
        "build_helpers": tools, "memory": memory,
        "free_disk_bytes": shutil.disk_usage(root).free,
        "build_resource_sufficiency": "not_measured_no_minimum_invented",
        "build_concurrency_if_authorized": 1,
        "toolchains_installed_or_changed": False, "source_or_runtime_changed": False,
        "oracle_parity_executed": False, "production_approved": False,
        "next_action": "Review this report before any build. AOM-only install is not a Sharp fix."
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--lock", type=Path,
        default=Path(__file__).resolve().parents[2] / "deploy/ubuntu-parity-sources.lock.json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    kit = Path(__file__).resolve().parents[2]
    manifest = kit / "kit-manifest.json"
    if manifest.exists():
        for relative, expected in json.loads(manifest.read_text())["files"].items():
            target = (kit / relative).resolve()
            if not target.is_relative_to(kit) or digest(target.read_bytes()) != expected:
                raise ValueError("Supplemental kit differs: " + relative)
    lock = json.loads(args.lock.read_text(encoding="utf-8"))
    report = inspect(args.project, lock)
    payload = (json.dumps(report, indent=2, ensure_ascii=True) + "\n").encode()
    if args.output:
        # The only optional write is a NEW report below validation-results.
        output = args.output.resolve()
        allowed = (args.project / "validation-results").resolve()
        if not output.is_relative_to(allowed):
            raise ValueError("Output must stay inside validation-results")
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as stream:
            stream.write(payload)
    print(payload.decode(), end="")


if __name__ == "__main__":
    main()
