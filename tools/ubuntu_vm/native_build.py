"""Conditional manual native experiment. Never activates or runs the oracle."""
import argparse
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import subprocess
import sys
import time

from native_prepare import KIT, TOOLCHAIN, digest, json_new, owned_environment, verify_files, write_new


def build(work, allow_stable_diagnostics):
    if not allow_stable_diagnostics:
        raise RuntimeError("STOP: recipe review/explicit stable diagnostic flag acceptance required")
    if sys.platform != "linux" or platform.machine() != "x86_64" or os.getuid() == 0:
        raise RuntimeError("Use Ubuntu x86_64 as normal user, never sudo")
    work = work.resolve(strict=True)
    home = Path.home().resolve(strict=True)
    if not work.is_relative_to(home) or work == home or work.is_symlink():
        raise RuntimeError("Build must stay in its prepared private scratch")
    prepared = json.loads((work / "prepare-report.json").read_text())
    if prepared["status"] != "inputs_prepared_build_not_started" or prepared["scratch"] != str(work):
        raise RuntimeError("Valid manual preparation receipt required")
    for name in ("deps", "target", "native-build-report.json", "native-build.log"):
        if (work / name).exists():
            raise RuntimeError(f"Will not overwrite or resume an existing build: {name}")
    verify_files(KIT, json.loads((KIT / "kit-manifest.json").read_text())["files"])
    project = Path(prepared["project"]).resolve(strict=True)
    if work.is_relative_to(project) or project.is_relative_to(work):
        raise RuntimeError("Build and protected project must be separate")
    snapshot = json.loads((project / "ubuntu-bundle-manifest.json").read_text())
    verify_files(project, snapshot["files"])
    original_runtime = project / "runtime/linux-validation"
    original_build = json.loads((original_runtime / "linux-build.json").read_text())
    verify_files(original_runtime, original_build["artifacts"])
    if digest(work / "recipe-draft.sh") != prepared["recipe_draft_sha256"]:
        raise RuntimeError("Draft changed after preparation")
    if digest(work / "prepared-inputs-manifest.json") != prepared["prepared_inputs_manifest_sha256"]:
        raise RuntimeError("Prepared input manifest changed")
    verify_files(work, json.loads((work / "prepared-inputs-manifest.json").read_text())["files"])
    if digest(work / "packaging/Cargo.lock.aligned") != prepared["cargo_graph"]["effective_lock_sha256"]:
        raise RuntimeError("Cargo graph changed after preparation")
    cpu = Path("/proc/cpuinfo").read_text()
    if "sse4_2" not in cpu or "popcnt" not in cpu:
        raise RuntimeError("CPU lacks upstream -march=nehalem requirements; do not change renderer flags")
    env = owned_environment(work)
    cargo_c = home / "chromapath-build-tools/cargo-c-0.10.10"
    tools = json.loads((KIT / "build-tools.lock.json").read_text())
    verify_files(cargo_c, tools["cargo_c"]["members"])
    env["PATH"] = str(cargo_c) + os.pathsep + str(work / "recipe-root") + os.pathsep + env["PATH"]
    env.update(CHROMAPATH_BUILD_ROOT=str(work), CHROMAPATH_KIT=str(KIT),
               CHROMAPATH_PYTHON=sys.executable, CHROMAPATH_RECIPE_REVIEWED="yes",
               PLATFORM="linux-x64", CHOST="x86_64-linux-gnu", FLAGS="-march=nehalem",
               RUSTFLAGS="", PKG_CONFIG=str(work / "recipe-root/x86_64-linux-gnu-pkgconf") + " --static",
               MESON="--cross-file=" + str(work / "recipe-root/meson.ini"),
               MAKEFLAGS="-j1", CMAKE_BUILD_PARALLEL_LEVEL="1", CARGO_BUILD_JOBS="1",
               DARWIN="", WITHOUT_NEON="", WITHOUT_HIGHWAY="", RUST_TARGET="")
    report = {"status": "building", "linux_executed": True, "production_approved": False,
              "native_build_executed": True, "oracle_parity_executed": False,
              "existing_runtime_changed": False, "candidate_changed": False, "serialization_changed": False,
              "build_jobs": 1, "rust_toolchain": TOOLCHAIN, "source_lock_sha256": digest(KIT / "native-sources.lock.json"),
              "effective_cargo_lock_sha256": digest(work / "packaging/Cargo.lock.aligned"),
              "upstream_flags_omitted": ["-Zlocation-detail=none", "-Zfmt-debug=none"],
              "compiler_and_host_differ_from_official_Rocky8_bundle": True,
              "not_a_Render_deploy_artifact": True, "free_disk_bytes_before_build": shutil.disk_usage(work).free}
    started = time.monotonic()
    try:
        report["cc_version"] = subprocess.check_output(["cc", "--version"], text=True).splitlines()[0]
        report["cxx_version"] = subprocess.check_output(["c++", "--version"], text=True).splitlines()[0]
        report["glibc"] = platform.libc_ver()
        report["rust_version"] = subprocess.check_output([str(home / ".cargo/bin/rustc"), "--version"], env=env, text=True).strip()
        command = ["bash", str(work / "recipe-draft.sh")]
        if Path("/usr/bin/time").is_file():
            command = ["/usr/bin/time", "-v", *command]
            report["GNU_time_verbose_in_log"] = True
        with (work / "native-build.log").open("xb") as log:
            # No shell interpolation of external values; full stdout/stderr retained.
            print('Compilando em pasta privada, um job por vez. Log: ' + str(work / 'native-build.log'), flush=True)
            subprocess.run(command, cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        library = work / "target/lib/libvips-cpp.so.8.18.6"
        if library.read_bytes()[:4] != b"\x7fELF":
            raise RuntimeError("Native libvips ELF not produced")
        linked = work / "vips-link.map"
        link_text = linked.read_text(errors="strict")
        aom_path = str(work / "target/lib/libaom.a")
        if aom_path + "(" not in link_text or "aom_codec" not in link_text:
            raise RuntimeError("STOP: no evidence compiled AOM participated in libvips link")
        # Metadata alone is NOT evidence of replacing the static AOM implementation.
        probe = work / "aom-probe.c"
        write_new(probe, b'#include <stdio.h>\n#include <aom/aom_codec.h>\nint main(void) { printf("%d %s\\n", aom_codec_version(), aom_codec_version_str()); return 0; }\n')
        probe_binary = work / "aom-probe"
        subprocess.run(["cc", "-I" + str(work / "target/include"), str(probe),
                        str(work / "target/lib-unfiltered/libaom.a"), "-lm", "-lpthread", "-o", str(probe_binary)], check=True)
        actual = subprocess.check_output([str(probe_binary)], text=True).strip()
        integer, version = actual.split(" ", 1)
        if int(integer) != (3 << 16 | 14 << 8 | 1) or not version.startswith("v3.14.1"):
            raise RuntimeError("STOP: compiled AOM does not identify itself as 3.14.1")
        native_versions = json.loads((work / "target/versions.json").read_text())
        frozen = json.loads((project / "src/oracle/provenance.json").read_text())
        if native_versions != {key: value for key, value in frozen["renderer_versions"].items() if key != "sharp"}:
            raise RuntimeError("STOP: generated native version dictionary differs")
        verify_files(project, snapshot["files"])
        verify_files(original_runtime, original_build["artifacts"])
        report.update(status="native_bundle_built_runtime_not_activated",
                      compiled_aom_probe=actual, compiled_aom_archive_sha256=digest(work / "target/lib-unfiltered/libaom.a"),
                      cpp_library_sha256=digest(library), link_map_sha256=digest(linked), native_versions=native_versions,
                      bundle=str(work / "packaging/sharp-libvips-linux-x64.tar.gz"),
                      bundle_sha256=digest(work / "packaging/sharp-libvips-linux-x64.tar.gz"),
                      next_action="Send native-build-report.json; do not replace old runtime or run oracle yet")
    except Exception as error:
        report.update(status="native_build_stopped", error=str(error),
                      next_action="Send native-build-report.json and log tail; do not delete scratch, loosen flags or change versions")
        raise
    finally:
        report.update(seconds=time.monotonic() - started, free_disk_bytes_after_build=shutil.disk_usage(work).free,
                      max_child_process_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                      rss_caveat="Maximum child RSS, not total concurrent tree RAM; GNU time details in log when available")
        json_new(work / "native-build-report.json", report)
        print(json.dumps({"status": report["status"], "report": str(work / "native-build-report.json"),
                          "existing_runtime_changed": False, "oracle_parity_executed": False}, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path.home() / "chromapath-native-alignment-20261014")
    parser.add_argument("--allow-stable-diagnostic-flags", action="store_true")
    args = parser.parse_args()
    build(args.work, args.allow_stable_diagnostic_flags)
