"""Fetch SHA-pinned sources into ignored outputs; never install a Python package.

Requires Python >=3.12 and git. Run from the repository root. Existing extracted
directories are refused rather than overwritten. --cache supports offline reuse.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import urllib.request
import zipfile


def prepare(root, cache, alpha=False, offline=False, local=False, guards=False, open_strokes=False,
            continuity=False, junctions=False, contact_loss=False, contact_tip=False,
            seam_contours=False, residual_audit=False, neck_fit=False,
            junction_stability=False, junction_representation=False, circular_splice=False):
    junction_representation = junction_representation or circular_splice
    junction_stability = junction_stability or junction_representation
    neck_fit = neck_fit or junction_stability
    residual_audit = residual_audit or neck_fit
    seam_contours = seam_contours or residual_audit
    contact_tip = contact_tip or seam_contours
    contact_loss = contact_loss or contact_tip
    junctions = junctions or contact_loss
    continuity = continuity or junctions
    root = root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    cache = cache.resolve() if cache else root
    cache.mkdir(parents=True, exist_ok=True)
    sources = json.loads(Path(__file__).with_name("sources.json").read_text())
    sources = {n: s for n, s in sources.items() if alpha or not s.get("alpha")}
    for spec in sources.values():
        if (root / spec["directory"]).exists():
            raise FileExistsError(f"Refusing to overwrite {root / spec['directory']}")
    for name, spec in sources.items():
        archive = cache / name
        if not archive.exists():
            if offline:
                raise FileNotFoundError(archive)
            with urllib.request.urlopen(spec["url"], timeout=60) as response:
                archive.write_bytes(response.read())
        if hashlib.sha256(archive.read_bytes()).hexdigest() != spec["sha256"]:
            raise ValueError(f"Archive hash mismatch: {archive}")
        if name.endswith(".whl"):
            destination = root / spec["directory"]
            with zipfile.ZipFile(archive) as source:
                for entry in source.namelist():
                    if not (destination / entry).resolve().is_relative_to(destination):
                        raise ValueError(f"Unsafe wheel member: {entry}")
                source.extractall(destination)
        else:
            with tarfile.open(archive) as source:
                if any(Path(member.name).parts[0] != spec["directory"] for member in source.getmembers()):
                    raise ValueError(f"Unexpected source archive layout: {name}")
                source.extractall(root, filter="data")
        print("Verified and extracted", name)
    upstream = root / "visioncortex-0.8.10"
    patch = Path(__file__).with_name("visioncortex-0.8.10-experiment.patch").resolve()
    # --no-index lets the same small patch work outside a git worktree.
    for extra in (["--check"], []):
        subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
    print("Applied isolated instrumentation and two rejected experimental candidates")
    if local or guards or open_strokes or continuity:
        patch = Path(__file__).with_name("visioncortex-0.8.10-local-split.patch").resolve()
        for extra in (["--check"], []):
            subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
        print("Applied isolated local partition experiment")
    if guards or open_strokes or continuity:
        patch = Path(__file__).with_name("visioncortex-0.8.10-stroke-guard.patch").resolve()
        for extra in (["--check"], []):
            subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
        print("Applied isolated stroke veto candidates (not production)")
    if open_strokes or continuity:
        patch = Path(__file__).with_name("visioncortex-0.8.10-open-strokes.patch").resolve()
        for extra in (["--check"], []):
            subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
        print("Applied isolated open-stroke context and candidates")
    if continuity:
        patch = Path(__file__).with_name("visioncortex-0.8.10-continuity.patch").resolve()
        for extra in (["--check"], []):
            subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
        print("Applied isolated continuity ablation and geometry candidates")
    if junctions:
        patch = Path(__file__).with_name("visioncortex-0.8.10-junction.patch").resolve()
        for extra in (["--check"], []):
            subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
        print("Applied isolated junction contact ablation and candidates")
    if contact_loss:
        patch = Path(__file__).with_name("visioncortex-0.8.10-contact-loss.patch").resolve()
        for extra in (["--check"], []):
            subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
        print("Applied diagnostic final-contact reassignment (not a candidate)")
    if contact_tip:
        patch = Path(__file__).with_name("visioncortex-0.8.10-contact-tip.patch").resolve()
        for extra in (["--check"], []):
            subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
        print("Applied isolated singleton-tip comparison (not production)")
    if seam_contours:
        patch = Path(__file__).with_name("visioncortex-0.8.10-seam-contours.patch").resolve()
        for extra in (["--check"], []):
            subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
        print("Applied isolated contour-stage audit and two candidate rules (not production)")
    if residual_audit:
        patch = Path(__file__).with_name("visioncortex-0.8.10-residual-audit.patch").resolve()
        for extra in (["--check"], []):
            subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
        print("Applied isolated residual ownership audit and color hypothesis (not production)")
    if neck_fit:
        patch = Path(__file__).with_name("visioncortex-0.8.10-neck-fit.patch").resolve()
        for extra in (["--check"], []):
            subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
        print("Applied isolated junction fit trace and support candidates (not production)")
    if junction_stability:
        patch = Path(__file__).with_name("visioncortex-0.8.10-junction-stability.patch").resolve()
        for extra in (["--check"], []):
            subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
        print("Applied isolated curvature-guarded junction candidate (not production)")
    if junction_representation:
        patch = Path(__file__).with_name("visioncortex-0.8.10-junction-representation.patch").resolve()
        for extra in (["--check"], []):
            subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
        print("Applied isolated contour representation audit (not production)")
    if circular_splice:
        patch = Path(__file__).with_name("visioncortex-0.8.10-circular-splice.patch").resolve()
        for extra in (["--check"], []):
            subprocess.run(["git", "apply", "--no-index", *extra, str(patch)], cwd=upstream, check=True)
        print("Applied isolated circular splice candidates (not production)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--alpha", action="store_true")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--local", action="store_true")
    parser.add_argument("--guards", action="store_true")
    parser.add_argument("--open-strokes", action="store_true")
    parser.add_argument("--continuity", action="store_true")
    parser.add_argument("--junctions", action="store_true")
    parser.add_argument("--contact-loss", action="store_true")
    parser.add_argument("--contact-tip", action="store_true")
    parser.add_argument("--seam-contours", action="store_true")
    parser.add_argument("--residual-audit", action="store_true")
    parser.add_argument("--neck-fit", action="store_true")
    parser.add_argument("--junction-stability", action="store_true")
    parser.add_argument("--junction-representation", action="store_true")
    parser.add_argument("--circular-splice", action="store_true")
    args = parser.parse_args()
    prepare(args.root, args.cache, args.alpha, args.offline, args.local, args.guards, args.open_strokes,
            args.continuity, args.junctions, args.contact_loss, args.contact_tip, args.seam_contours,
            args.residual_audit, args.neck_fit, args.junction_stability,
            args.junction_representation, args.circular_splice)
