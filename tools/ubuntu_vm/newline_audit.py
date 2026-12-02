"""Diagnose only EOL using received bytes, XML and the same verified renderer.

Does not regenerate any conversion, calculate oracle scores or rewrite SVGs.
The render proof is SAME ENGINE, not a cross-platform renderer approval.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def normalize_eol(data):
    # Do not strip whitespace, reformat XML, reorder attrs or touch coordinates.
    return data.replace(b"\r\n", b"\n")


def xml_shape(data):
    tree = ET.fromstring(data)
    return [(node.tag, sorted(node.attrib.items()), node.text, node.tail)
            for node in tree.iter()]


def compare(left, right):
    normalized_left, normalized_right = normalize_eol(left), normalize_eol(right)
    structure_equal = xml_shape(left) == xml_shape(right)
    return {"windows_bytes": len(left), "linux_bytes": len(right),
            "windows_sha256": sha(left), "linux_sha256": sha(right),
            "windows_crlf": left.count(b"\r\n"), "linux_crlf": right.count(b"\r\n"),
            "byte_exact": left == right,
            "normalized_bytes_equal": normalized_left == normalized_right,
            "normalized_windows_sha256": sha(normalized_left),
            "normalized_linux_sha256": sha(normalized_right),
            "xml_structure_and_all_attributes_equal": structure_equal,
            "geometry_style_transform_attributes_equal": structure_equal,
            "only_crlf_lf": left != right and normalized_left == normalized_right}


def render_same_engine(left, right):
    from src.oracle.pipeline import Runtime
    runtime = Runtime.configured()  # Existing frozen Node/artifact checks remain.
    expected = runtime.verify()["renderer_versions"]
    script = """
const fs=require('node:fs'), crypto=require('node:crypto'), sharp=require('sharp');
(async()=>{
  const records=[];
  for(const scale of [1,4,8]) {
    const pair=[];
    for(const file of process.argv.slice(1)) {
      const {data,info}=await sharp(fs.readFileSync(file),{density:72*scale,limitInputPixels:false})
        .flatten({background:'#ffffff'}).removeAlpha().raw().toBuffer({resolveWithObject:true});
      pair.push({width:info.width,height:info.height,channels:info.channels,
                 sha256:crypto.createHash('sha256').update(data).digest('hex')});
    }
    records.push({scale,pair,equal:JSON.stringify(pair[0])===JSON.stringify(pair[1])});
  }
  console.log(JSON.stringify({versions:sharp.versions,records}));
})().catch(e=>{console.error(e);process.exitCode=1});
"""
    with tempfile.TemporaryDirectory(prefix="newline-only-") as scratch:
        paths = [Path(scratch) / name for name in ("windows.svg", "linux.svg")]
        for path, data in zip(paths, (left, right)):
            path.write_bytes(data)  # Owned temporary copies only.
        call = subprocess.run([runtime.node, "-e", script, *map(str, paths)],
            env=runtime.environment(), capture_output=True, text=True, check=True)
        report = json.loads(call.stdout)
    if report["versions"] != expected:
        raise RuntimeError("Newline render check must use the existing frozen Windows renderer")
    report.update(same_engine_only=True, cross_platform_render_not_proven=True,
                  geometry_or_score_not_changed=True)
    return report


def baseline_inventory():
    manifest = json.loads((ROOT / "outputs/geometry-baseline-20260908/baseline.json").read_text())["reports"]
    prior = json.loads((ROOT / "outputs/backend-investigation/splice-factorial-production-audit/report.json").read_text())
    rows = []
    for row in prior["rows"]:
        filename = manifest[row["input"]][row["stage"]]["path"]
        original = (ROOT / Path(filename)).read_bytes()
        if sha(original) != row["baseline_sha256"]:
            raise ValueError("Historical baseline changed before newline audit")
        hypothetical = normalize_eol(original)
        rows.append({"input": row["input"], "stage": row["stage"],
                     "historical_sha256": sha(original),
                     "hypothetical_lf_sha256": sha(hypothetical),
                     "would_change_hash": original != hypothetical,
                     "crlf_count": original.count(b"\r\n")})
    if len(rows) != 36:
        raise ValueError("Expected the existing 36 historical SVGs")
    return {"count": len(rows), "unchanged_verified": len(rows),
            "hypothetical_lf_changed_hashes": sum(r["would_change_hash"] for r in rows),
            "original_files_written": False, "new_production_execution": False, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    archive_data = args.archive.read_bytes()
    with tarfile.open(args.archive, "r:gz") as archive:
        member = archive.getmember("validation-results/legacy-simple/selected.svg")
        if not member.isfile() or member.size > 1024 * 1024:
            raise ValueError("Unexpected received SVG member")
        received = archive.extractfile(member).read()  # No tar extraction.
    reference = (ROOT / "outputs/backend-investigation/linux-pilot-preflight/references/legacy-simple.svg").read_bytes()
    result = {"archive_sha256": sha(archive_data), "legacy": compare(reference, received),
              "render": render_same_engine(reference, received),
              "historical_36": baseline_inventory(),
              "serialization": {"site": "src/vectorize.py:39 and :56",
                 "origin": "Path.write_text(..., encoding='utf-8') uses newline=None; TextIOWrapper translates LF to os.linesep on write",
                 "minimal_proposal_not_applied": "Pass newline='\\n' at both public SVG write_text calls",
                 "historical_svg_files_not_rewritten": True},
              "oracle_cross_platform_parity": "pending_library_alignment_and_new_Linux_evidence",
              "production_approved": False, "serialization_changed": False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as stream:
        stream.write((json.dumps(result, indent=2) + "\n").encode())
    print(json.dumps({"legacy": result["legacy"],
        "same_engine_render_equal": all(row["equal"] for row in result["render"]["records"]),
        "baseline_unchanged": result["historical_36"]["unchanged_verified"],
        "hypothetical_lf_changed_hashes": result["historical_36"]["hypothetical_lf_changed_hashes"],
        "serialization_changed": False}, indent=2))


if __name__ == "__main__":
    main()
