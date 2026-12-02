"""Manual preparation only. No native compilation, runtime activation or oracle run."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import posixpath
import shutil
import subprocess
import sys
import tarfile
import tomllib

KIT = Path(__file__).resolve().parent
TOOLCHAIN = "1.92.0-x86_64-unknown-linux-gnu"


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def write_new(path, data):
    with Path(path).open("xb") as stream:
        stream.write(data)


def json_new(path, data):
    write_new(path, (json.dumps(data, indent=2) + "\n").encode())


def verify_files(root, files):
    for name, expected in files.items():
        parts = PurePosixPath(name)
        if parts.is_absolute() or ".." in parts.parts or "\\" in name:
            raise RuntimeError(f"Unsafe manifest path: {name}")
        target = root.joinpath(*parts.parts)
        if not target.resolve(strict=True).is_relative_to(root.resolve(strict=True)):
            raise RuntimeError(f"File escapes manifest root: {name}")
        if digest(target) != expected:
            raise RuntimeError(f"File changed: {name}")


def archive_members(archive):
    """Reject escape paths, special files, and links outside the single root."""
    members = archive.getmembers()
    roots = set()
    for member in members:
        path = PurePosixPath(member.name)
        if path.is_absolute() or ".." in path.parts or "\\" in member.name or not path.parts:
            raise RuntimeError(f"Unsafe archive member: {member.name}")
        roots.add(path.parts[0])
        if not (member.isdir() or member.isfile() or member.issym() or member.islnk()):
            raise RuntimeError(f"Unsupported archive member: {member.name}")
        if member.issym() or member.islnk():
            if PurePosixPath(member.linkname).is_absolute() or "\\" in member.linkname:
                raise RuntimeError(f"Absolute/foreign archive link: {member.name}")
            base = path.parent.as_posix() if member.issym() else "."
            linked = PurePosixPath(posixpath.normpath(posixpath.join(base, member.linkname)))
            if not linked.parts or linked.parts[0] != path.parts[0] or ".." in linked.parts:
                raise RuntimeError(f"Archive link escapes its root: {member.name}")
    if len(roots) != 1:
        raise RuntimeError("Source archive has more than one root")
    return members


def extract_owned(source, target):
    # target must be a newly created, owned scratch directory, never the project.
    if target.exists():
        raise RuntimeError(f"Extraction target already exists: {target}")
    target.mkdir()
    with tarfile.open(source) as archive:
        archive.extractall(target, members=archive_members(archive), filter="data")
    return next(target.iterdir())


def cargo_registry(lock):
    result = {}
    for item in tomllib.loads(Path(lock).read_text())["package"]:
        if "source" not in item:
            continue
        if item["source"] != "registry+https://github.com/rust-lang/crates.io-index":
            raise RuntimeError("Unexpected Cargo source")
        result[item["name"], item["version"]] = item["checksum"]
    return result


def check_graph(original, effective):
    before, after = cargo_registry(original), cargo_registry(effective)
    for key, checksum in after.items():
        if before.get(key) != checksum:
            raise RuntimeError(f"STOP: Cargo added/updated a dependency: {key}")
    return {"original_registry_packages": len(before), "effective_registry_packages": len(after),
            "added_or_updated_packages": 0, "effective_lock_sha256": digest(effective)}


def vendor_crates(kit, scratch, lock):
    vendor = scratch / "vendor"
    vendor.mkdir()
    # All vendored bytes were checked against the upstream Cargo.lock.
    for item in lock["packages"]:
        source = kit / "crates" / item["file"]
        if digest(source) != item["sha256"]:
            raise RuntimeError(f"Changed Cargo archive: {item['file']}")
        with tarfile.open(source) as archive:
            members = archive_members(archive)
            # Registry crates may not introduce links or special files into vendor.
            if any(member.issym() or member.islnk() for member in members):
                raise RuntimeError(f"Unexpected Cargo archive link: {item['file']}")
            archive.extractall(vendor, members=members, filter="data")
        directory = vendor / (item["name"] + "-" + item["version"])
        if not directory.is_dir():
            raise RuntimeError("Unexpected Cargo archive root")
        checksums = {p.relative_to(directory).as_posix(): digest(p)
                     for p in directory.rglob("*") if p.is_file() and p.name != ".cargo-checksum.json"}
        # Mechanical generation of cargo-vendor's checksum metadata, not source edits.
        json_new(directory / ".cargo-checksum.json", {"files": checksums, "package": item["sha256"]})
    return vendor


def owned_environment(work):
    env = dict(os.environ)
    for key in list(env):
        if key.startswith(("CARGO_", "RUST", "CHROMAPATH_")) or key in ("CC", "CXX", "CFLAGS", "CXXFLAGS", "CPPFLAGS", "LDFLAGS", "LD_LIBRARY_PATH", "PKG_CONFIG_PATH", "PKG_CONFIG_LIBDIR", "PKG_CONFIG"):
            env.pop(key, None)
    # No persistent default, rustup configuration or shell profile changes.
    env.update(RUSTUP_TOOLCHAIN=TOOLCHAIN, CARGO_HOME=str(work / "cargo-home"),
               CARGO_NET_OFFLINE="true", CARGO_BUILD_JOBS="1")
    env["PATH"] = str(Path.home() / ".cargo/bin") + os.pathsep + env.get("PATH", "")
    return env


def prepare(project, work):
    if sys.platform != "linux" or platform.machine() != "x86_64" or os.getuid() == 0:
        raise RuntimeError("Run inside Ubuntu x86_64 as your normal user, without sudo")
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError("Use the existing .venv-linux Python 3.12")
    project = project.resolve(strict=True)
    work = work.absolute()
    home = Path.home().resolve(strict=True)
    if not work.parent.resolve(strict=True).is_relative_to(home) or work == home:
        raise RuntimeError("Build scratch must be a NEW directory under your home")
    if work.exists() or work.is_symlink():
        raise RuntimeError(f"Scratch already exists; it will NOT be overwritten: {work}")
    if work.is_relative_to(project) or project.is_relative_to(work):
        raise RuntimeError("Scratch must be outside the protected project")
    if any(c.isspace() for c in str(work)) or "'" in str(work):
        raise RuntimeError("Use a scratch path without spaces or single quotes")
    verify_files(KIT, json.loads((KIT / "kit-manifest.json").read_text())["files"])
    snapshot = json.loads((project / "ubuntu-bundle-manifest.json").read_text())
    verify_files(project, snapshot["files"])
    tools = json.loads((KIT / "build-tools.lock.json").read_text())
    cargo_dir = home / tools["cargo_c"]["isolated_prefix_relative_to_user_home"]
    verify_files(cargo_dir, tools["cargo_c"]["members"])
    # No re-installation and no repeat of old test suites or conversions.
    required = ("cmake", "nasm", "meson", "ninja", "pkgconf", "autoconf", "automake", "gperf", "make", "cc", "c++", "patch", "tar", "readelf", "strip", "c++filt")
    missing = [name for name in required if shutil.which(name) is None]
    if missing:
        raise RuntimeError("STOP: no automatic installation; missing tools: " + ", ".join(missing))
    rustup = home / ".cargo/bin/rustup"
    toolchains = subprocess.check_output([str(rustup), "toolchain", "list"], text=True)
    if TOOLCHAIN not in toolchains or "1.90.0-x86_64-unknown-linux-gnu" not in toolchains:
        raise RuntimeError("Expected existing Rust toolchains missing; no automatic installation")
    original_runtime = project / "runtime/linux-validation"
    original_build = json.loads((original_runtime / "linux-build.json").read_text())
    verify_files(original_runtime, original_build["artifacts"])
    node = project / original_build["node_relative"]
    if digest(node) != original_build["node_sha256"]:
        raise RuntimeError("Existing Linux Node differs from its validated receipt")
    work.mkdir(mode=0o700)
    report = {"status": "preparing", "linux_executed": True, "uid": os.getuid(),
              "project": str(project), "scratch": str(work), "snapshot_files_verified": len(snapshot["files"]),
              "build_jobs": 1, "toolchains": toolchains, "toolchains_installed_or_changed": False,
              "source_or_runtime_changed": False, "native_build_executed": False, "oracle_parity_executed": False,
              "production_approved": False}
    try:
        sources = json.loads((KIT / "native-sources.lock.json").read_text())
        cargo = json.loads((KIT / "cargo-sources.lock.json").read_text())
        if sources["status"] != "sources-frozen-not-a-build":
            raise RuntimeError("Incomplete native source lock")
        frozen = json.loads((project / "src/oracle/provenance.json").read_text())
        actual_versions = {name.removeprefix("VERSION_").lower().replace("_", "-"): value
                           for name, value in sources["versions"].items()}
        if actual_versions != {key: value for key, value in frozen["renderer_versions"].items() if key != "sharp"}:
            raise RuntimeError("STOP: source plan changes another frozen library")
        # Validate ALL source archive paths before an eventual shell extraction.
        count = 0
        for item in sources["sources"]:
            if item["file"].endswith((".tar.gz", ".tar.xz")):
                with tarfile.open(KIT / "sources" / item["file"]) as archive:
                    archive_members(archive)
                count += 1
        report["native_archive_paths_verified"] = count
        vendor = vendor_crates(KIT, work, cargo)
        package_inventory = {}
        for name, expected_version in tools["ubuntu_package_versions"].items():
            actual = subprocess.check_output(["dpkg-query", "-W", "-f=${Version}", name], text=True).strip()
            if actual != expected_version:
                raise RuntimeError(f"STOP: helper version differs: {name}: {actual} != {expected_version}")
            package_inventory[name] = actual
        report["ubuntu_package_versions_verified"] = package_inventory
        cargo_home = work / "cargo-home"
        cargo_home.mkdir()
        config = '[source.crates-io]\nreplace-with = "vendored-sources"\n\n[source.vendored-sources]\ndirectory = ' + json.dumps(str(vendor)) + '\n'
        write_new(cargo_home / "config.toml", config.encode())
        packaging = work / "packaging"
        packaging.mkdir()
        write_new(packaging / "versions.properties",
                  ("\n".join(f"{name}={version}" for name, version in sources["versions"].items()) + "\n").encode())
        source_root = next(item for item in sources["sources"] if "librsvg-2.62.91.tar.xz" in item["file"])
        rsvg = extract_owned(KIT / "sources" / source_root["file"], work / "lock-preparation")
        if digest(rsvg / "Cargo.lock") != cargo["original_lock_sha256"]:
            raise RuntimeError("Unexpected librsvg source lock")
        # Exact feature/path patches already present in the pinned upstream recipe.
        # They do not touch the candidate, renderer JS, metric, sampling or HTTP.
        lines = [line for line in (KIT / "sources/posix.sh").read_text().splitlines()
                 if line.startswith("sed -i'.bak'") and ("rsvg/Cargo.toml" in line or "{librsvg-c,rsvg}/Cargo.toml" in line or "host_system in" in line)]
        if len(lines) != 3:
            raise RuntimeError("Upstream librsvg patches changed")
        env = owned_environment(work)
        with (work / "prepare-cargo.log").open("xb") as log:
            subprocess.run(["bash", "-eo", "pipefail", "-c", "\n".join(lines)], cwd=rsvg, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
            # The resolver can ONLY see the original vendored versions; additions refused.
            subprocess.run([str(home / ".cargo/bin/cargo"), "update", "--workspace", "--offline"],
                           cwd=rsvg, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        graph = check_graph(KIT / "Cargo.lock.original", rsvg / "Cargo.lock")
        write_new(packaging / "Cargo.lock.aligned", (rsvg / "Cargo.lock").read_bytes())
        recipe_root = work / "recipe-root"
        recipe_root.mkdir()
        for name in ("Toolchain.cmake", "x86_64-linux-gnu-pkgconf"):
            write_new(recipe_root / name, (KIT / "sources" / name).read_bytes())
        (recipe_root / "x86_64-linux-gnu-pkgconf").chmod(0o755)
        meson = (KIT / "sources/meson.ini").read_text()
        for before, after in (("'/usr/share'", "'share'"), ("'/usr/share/locale'", "'share/locale'"),
                              ("'/etc'", "'etc'"), ("'/var'", "'var'")):
            if meson.count(before) != 1:
                raise RuntimeError("Meson install path context changed")
            meson = meson.replace(before, after)
        write_new(recipe_root / "meson.ini", meson.encode())
        fetch_launcher = '#!/usr/bin/env bash\nset -euo pipefail\nexec "$CHROMAPATH_PYTHON" "$CHROMAPATH_KIT/native_fetch.py" "$@"\n'
        write_new(recipe_root / "fetch", fetch_launcher.encode())
        (recipe_root / "fetch").chmod(0o755)
        from native_recipe import adapt
        adapted, adjustments = adapt((KIT / "sources/posix.sh").read_text())
        draft = work / "recipe-draft.sh"
        write_new(draft, adapted.encode())
        subprocess.run(["bash", "-n", str(draft)], check=True)
        prepared_files = {"recipe-draft.sh": digest(draft), "cargo-home/config.toml": digest(cargo_home / "config.toml")}
        for directory in (vendor, recipe_root, packaging):
            prepared_files.update({path.relative_to(work).as_posix(): digest(path)
                                   for path in directory.rglob("*") if path.is_file()})
        json_new(work / "prepared-inputs-manifest.json", {"files": prepared_files})
        report.update(status="inputs_prepared_build_not_started", cargo_graph=graph,
                      meson_paths="share/locale/etc/var under private target prefix, not system directories",
                      cargo_archives_verified=len(cargo["packages"]), native_sources_verified=len(sources["sources"]),
                      effective_versions=sources["versions"], recipe_draft_sha256=digest(draft),
                      prepared_inputs_manifest_sha256=digest(work / "prepared-inputs-manifest.json"),
                      recipe_adjustments=adjustments, rust_for_native_build=TOOLCHAIN,
                      inherited_toolchain_default_unchanged=True,
                      flags_review_before_build="Stable Rust omits only upstream nightly diagnostic flags -Zlocation-detail=none and -Zfmt-debug=none; no rendering features changed. Draft must be reviewed before build.",
                      next_action="Send prepare-report.json; do not execute recipe-draft.sh")
        report["free_disk_bytes_after_prepare"] = shutil.disk_usage(work).free
        report["memory_kib_after_prepare"] = {line.split(":", 1)[0]: int(line.split()[1])
            for line in Path("/proc/meminfo").read_text().splitlines()
            if line.startswith(("MemTotal:", "MemAvailable:", "SwapTotal:", "SwapFree:"))}
        report["build_resource_sufficiency"] = "not_measured_no_minimum_invented"
        verify_files(project, snapshot["files"])
        verify_files(original_runtime, original_build["artifacts"])
    except Exception as error:
        report.update(status="preparation_stopped", error=str(error),
                      next_action="Send prepare-report.json and prepare-cargo.log if present; preserve scratch")
        raise
    finally:
        json_new(work / "prepare-report.json", report)
        print(json.dumps({"status": report["status"], "report": str(work / "prepare-report.json"),
                          "native_build_executed": False, "production_approved": False}, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.home() / "chromapath-vm/ChromaPath-validation")
    parser.add_argument("--work", type=Path, default=Path.home() / "chromapath-native-alignment-20261014")
    args = parser.parse_args()
    prepare(args.project, args.work)
