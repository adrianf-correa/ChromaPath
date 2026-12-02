"""Package frozen sources for manual OFFLINE Ubuntu preparation; no build here."""
import hashlib
import json
from pathlib import Path
import zipfile

from tools.ubuntu_vm.native_prepare import digest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/backend-investigation/ubuntu-vm/native-alignment-20261014"


def export():
    native = json.loads((OUT / "source-lock-1.json").read_text())
    cargo = json.loads((OUT / "cargo-sources.lock.json").read_text())
    if native["status"] != "sources-frozen-not-a-build" or len(cargo["packages"]) != 350:
        raise RuntimeError("Incomplete source freeze")
    paths = {}
    for name in ("sources", "crates"):
        for path in (OUT / name).iterdir():
            if not path.is_file():
                raise RuntimeError("Unexpected source entry")
            paths[path.relative_to(OUT).as_posix()] = path
    for row in native["sources"]:
        if digest(paths["sources/" + row["file"]]) != row["sha256"]:
            raise RuntimeError("Native input changed before packaging")
    for row in cargo["packages"]:
        if digest(paths["crates/" + row["file"]]) != row["sha256"]:
            raise RuntimeError("Cargo input changed before packaging")
    small = {"native-sources.lock.json": (OUT / "source-lock-1.json").read_bytes(),
             "cargo-sources.lock.json": (OUT / "cargo-sources.lock.json").read_bytes(),
             "Cargo.lock.original": (OUT / "Cargo.lock.original").read_bytes(),
             "build-tools.lock.json": (ROOT / "deploy/ubuntu-build-tools.lock.json").read_bytes(),
             "README.md": (ROOT / "docs/ubuntu-native-alignment.md").read_bytes()}
    for name, source in {"native_prepare.py": "tools/ubuntu_vm/native_prepare.py",
                         "native_recipe.py": "tools/ubuntu_vm/native_recipe.py",
                         "native_fetch.py": "tools/ubuntu_vm/native_fetch.py",
                         "native_build.py": "tools/ubuntu_vm/native_build.py",
                         "check-effective-lock.py": "tools/ubuntu_vm/native_check_lock.py",
                         "prepare.sh": "deploy/chromapath-prepare-native.sh"}.items():
        small[name] = (ROOT / source).read_bytes().replace(b"\r\n", b"\n")
    hashes = {name: digest(path) for name, path in paths.items()}
    hashes.update({name: hashlib.sha256(data).hexdigest() for name, data in small.items()})
    manifest = {"files": hashes, "native_source_items": len(native["sources"]),
                "cargo_archive_items": len(cargo["packages"]), "native_build_executed": False,
                "runtime_activation_included": False, "oracle_parity_executed": False, "production_approved": False}
    small["kit-manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    target = OUT / "ChromaPath-native-inputs.zip"
    # Tarballs/crates are already compressed. STORE avoids unnecessary CPU/RAM.
    with zipfile.ZipFile(target, "x", zipfile.ZIP_STORED, allowZip64=True) as archive:
        for name in sorted(paths.keys() | small.keys()):
            info = zipfile.ZipInfo(name, (2026, 10, 14, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            with archive.open(info, "w") as out:
                if name in small:
                    out.write(small[name])
                else:
                    with paths[name].open("rb") as stream:
                        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                            out.write(chunk)
    checksum = digest(target)
    with target.with_suffix(".zip.sha256").open("xb") as out:
        out.write((checksum + "  " + target.name + "\n").encode())
    report = dict(manifest, archive=str(target), bytes=target.stat().st_size, sha256=checksum,
                  entry_count=len(paths) + len(small), windows_new_scientific_renders_or_fits=0)
    with (OUT / "export-report.json").open("xb") as out:
        out.write((json.dumps(report, indent=2) + "\n").encode())
    print(json.dumps({key: value for key, value in report.items() if key != "files"}, indent=2))


if __name__ == "__main__":
    export()
