"""Freeze source bytes for an isolated native experiment; never run upstream build."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile
import tomllib
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
COMMIT = "6e5971d333377743163edc3ad9e5d0b897abcbc9"
BASE = f"https://raw.githubusercontent.com/lovell/sharp-libvips/{COMMIT}/"
RECIPE = {
    "posix.sh": ("build/posix.sh", "230a0b344ba78116c8dd230383141b1d3498fceeb8f5320c0b573ebf67a61267"),
    "versions.properties": ("versions.properties", "02253a2d39a6b1cfd2c1deacb0947f7d2a3398a522236f7efc4d57e82cbfe980"),
    "Dockerfile": ("platforms/linux-x64/Dockerfile", "1e8bc3981c8f1718cd99ea4fcd6d2e511afb9969f2fe3e0d2dc1ebf5a338a6e3"),
    "Toolchain.cmake": ("platforms/linux-x64/Toolchain.cmake", "eaf601b65260c4ff1991063f248346d51fe6751e84f7dc83b7fcd3fd4658cad6"),
    "meson.ini": ("platforms/linux-x64/meson.ini", "0d85749d3921b1877e3d68615265a7f158856bf615ab56d6beb75d71a7fd0a41"),
    "x86_64-linux-gnu-pkgconf": ("platforms/linux-x64/x86_64-linux-gnu-pkgconf", "c256bf8fcad1bcee36872c22c007d41980ace7cfe74072af130d336ddd92f61e"),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "ChromaPath-source-audit/1"})
    with urllib.request.urlopen(request, timeout=60) as response:
        if not response.url.startswith("https://"):
            raise RuntimeError("Refusing non-HTTPS redirect")
        return response.read()


def exclusive(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise RuntimeError(f"Will not overwrite different artifact: {path}")
    else:
        with path.open("xb") as handle:
            handle.write(data)


def source_urls(recipe, versions):
    """Expand only the known upstream substitutions, never shell-evaluate text."""
    urls = []
    for template in re.findall(r"\$CURL(?: -O)? (https://[^\n]+?)(?: \||$)", recipe, re.M):
        if "proxy-libintl" in template:
            continue  # Not built for GNU Linux x64; libc supplies gettext.
        template = template.replace("/main/THIRD-PARTY-NOTICES", f"/{COMMIT}/THIRD-PARTY-NOTICES")
        for name, value in versions.items():
            template = template.replace("$(without_patch $" + name + ")", value.rsplit(".", 1)[0])
            template = template.replace("$(without_prerelease $" + name + ")", value)
            template = template.replace("${" + name + "//./-}", value.replace(".", "-"))
            template = template.replace("${" + name + "//./_}", value.replace(".", "_"))
            template = template.replace("${" + name + "}", value)
        if "$" in template or "`" in template:
            raise RuntimeError(f"Unknown source substitution: {template}")
        if template not in urls:
            urls.append(template)
    return urls


def collect(destination):
    destination.mkdir(parents=True, exist_ok=True)
    sources = destination / "sources"
    sources.mkdir(exist_ok=True)
    originals = {}
    rows = []
    for name, (suffix, expected) in RECIPE.items():
        data = get(BASE + suffix)
        if sha(data) != expected:
            raise RuntimeError(f"Pinned recipe changed: {name}")
        exclusive(sources / name, data)
        originals[name] = data
        rows.append({"url": BASE + suffix, "file": name, "bytes": len(data), "sha256": sha(data), "kind": "recipe"})
    versions = dict(re.findall(r"^(VERSION_\w+)=(\S+)$", originals["versions.properties"].decode(), re.M))
    if versions["VERSION_AOM"] != "3.15.0" or len(versions) != 28:
        raise RuntimeError("Unexpected upstream version dictionary")
    versions["VERSION_AOM"] = "3.14.1"
    frozen = json.loads((ROOT / "src/oracle/provenance.json").read_text())
    names = {name.removeprefix("VERSION_").lower().replace("_", "-"): value for name, value in versions.items()}
    if names != {key: value for key, value in frozen["renderer_versions"].items() if key != "sharp"}:
        raise RuntimeError("Would change another frozen native version")
    urls = source_urls(originals["posix.sh"].decode(), versions)
    inspected = json.loads((ROOT / "deploy/ubuntu-parity-sources.lock.json").read_text())
    expected = {row["url"]: row["sha256"] for row in inspected["sources"]}

    def download(item):
        index, url = item
        name = f"{index:02d}-" + url.rsplit("/", 1)[1]
        path = sources / name
        try:
            data = path.read_bytes() if path.exists() else get(url)
            if url in expected and sha(data) != expected[url]:
                raise RuntimeError("Previously inspected source hash differs")
            exclusive(path, data)
            row = {"url": url, "file": name, "bytes": len(data), "sha256": sha(data), "kind": "source-or-patch"}
            print(f"Frozen {name}: {len(data)} bytes", flush=True)
            return row
        except Exception as error:
            print(f"FAILED {name}: {error}", flush=True)
            return {"url": url, "file": name, "error": str(error)}

    with ThreadPoolExecutor(max_workers=4) as executor:
        rows += list(executor.map(download, enumerate(urls, 1)))
    failed = [row for row in rows if "error" in row]
    report = {"schema": 1, "status": "source-download-incomplete" if failed else "sources-frozen-not-a-build",
              "upstream_commit": COMMIT, "versions": versions, "sources": rows,
              "compiler_plan": "Rust 1.92 stable; upstream nightly-only flags require explicit review before build",
              "cargo_graph_frozen": False, "linux_build_executed": False, "oracle_parity_executed": False,
              "production_approved": False}
    # Each invocation writes a new report; never silently replaces prior evidence.
    index = 1
    while (destination / f"source-lock-{index}.json").exists():
        index += 1
    exclusive(destination / f"source-lock-{index}.json", (json.dumps(report, indent=2) + "\n").encode())
    print(json.dumps({"successful": len(rows) - len(failed), "failed": failed, "report": str(destination / f"source-lock-{index}.json")}, indent=2))
    return report


def freeze_cargo(destination):
    """Use checksums already shipped in librsvg, not today's dependency resolver."""
    source_lock = json.loads((destination / "source-lock-1.json").read_text())
    row = next(row for row in source_lock["sources"] if "librsvg-2.62.91.tar.xz" in row["file"])
    data = (destination / "sources" / row["file"]).read_bytes()
    if sha(data) != row["sha256"]:
        raise RuntimeError("librsvg tarball changed")
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        lock = archive.extractfile("librsvg-2.62.91/Cargo.lock").read()
    packages = tomllib.loads(lock.decode())["package"]
    registry = []
    for package in packages:
        if "source" not in package:
            continue
        if package["source"] != "registry+https://github.com/rust-lang/crates.io-index":
            raise RuntimeError("Unreviewed non-registry Cargo source")
        registry.append(package)
    destination.joinpath("crates").mkdir(exist_ok=True)
    exclusive(destination / "Cargo.lock.original", lock)

    def download(package):
        name, version = package["name"], package["version"]
        filename = f"{name}-{version}.crate"
        url = f"https://static.crates.io/crates/{name}/{filename}"
        path = destination / "crates" / filename
        data = path.read_bytes() if path.exists() else get(url)
        if sha(data) != package["checksum"]:
            raise RuntimeError(f"Cargo checksum mismatch: {filename}")
        exclusive(path, data)
        return {"name": name, "version": version, "file": filename, "url": url,
                "bytes": len(data), "sha256": sha(data)}

    with ThreadPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(download, registry))
    report = {"source": row["file"], "original_lock_sha256": sha(lock), "packages": rows,
              "new_version_resolution": False, "effective_feature_patched_lock": "must be generated offline and checked as a subset in Ubuntu",
              "windows_cargo_graph_available": False, "linux_build_executed": False, "production_approved": False}
    exclusive(destination / "cargo-sources.lock.json", (json.dumps(report, indent=2) + "\n").encode())
    print(json.dumps({"frozen_registry_crates": len(rows), "original_lock_sha256": sha(lock),
                      "compressed_crate_bytes": sum(row["bytes"] for row in rows)}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument("--cargo", action="store_true")
    args = parser.parse_args()
    if args.cargo:
        freeze_cargo(args.destination)
    else:
        collect(args.destination)
