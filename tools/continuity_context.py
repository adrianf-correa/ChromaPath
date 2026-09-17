"""Read-only support geometry for a positive case, a regression and the cow.

Recorded inputs are reused and SVG/RGBA must match the unobserved complete run.
The snapshots are diagnostics, never candidate-specific coordinate rules.
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

from tools.backend_probe.inspect import probe
from tools.continuity_ablation import support_geometry


def run(root, output, node, wasm):
    output.mkdir(parents=True, exist_ok=False)
    cases = ('continuity-geometry/seam-192-phase0.5',
             'continuity-counterexamples/triple-junction-192-phase0.5',
             'continuity-regressions/vaca')
    rows = []
    for relative in cases:
        source = root / relative
        directory = output / source.name
        directory.mkdir()
        with Image.open(source/'prepared.png') as image:
            size = image.size
        variants = {}
        for mode in ('ribbon','support','union'):
            stem = directory / mode
            probe(node,wasm,source/'input.rgba',size,4,stem,f'local-guard-{mode}',0,context=True)
            for suffix in ('.svg','.rgba'):
                assert stem.with_suffix(suffix).read_bytes() == (source/(mode+suffix)).read_bytes()
            events = [json.loads(line) for line in stem.with_suffix('.jsonl').read_text().splitlines()]
            geometry = []
            for event in events:
                if event['event']=='support_context':
                    geometry.append(dict(**support_geometry(event), compatible=event['compatible']))
            variants[mode] = dict(supports=geometry, svg_rgba_equal_unobserved=True)
        rows.append(dict(case=source.name,size=size,variants=variants))
        print('Observed',source.name,flush=True)
    result = dict(wasm_sha256=hashlib.sha256(wasm.read_bytes()).hexdigest(),rows=rows)
    (output/'report.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--node',required=True)
    parser.add_argument('--wasm',type=Path,required=True)
    args = parser.parse_args()
    run(args.root,args.output,args.node,args.wasm)
