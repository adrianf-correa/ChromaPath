"""Bounded causal junction experiment; operation IDs are diagnostics only."""
import argparse
import hashlib
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from PIL import Image

from src.svg_postprocess import simplify_svg_colors
from tools.backend_probe.inspect import probe
from tools.geometry_experiment import read_labels, render
from tools.geometry_fixtures import PALETTE
from tools.geometry_metrics import geometry_metrics, palette_labels
from tools.local_split_metrics import audit_split_events, topology
from tools.local_split_fixtures import SCENES


def run(root, output, node, wasm, contacts=False):
    output.mkdir(parents=True, exist_ok=False)
    source = root/'continuity-counterexamples/triple-junction-192-phase0.5'
    size, phase, watch = 192, .5, 140*192+172
    choices = [(mode,mode,{}) for mode in ('control','barrier','ribbon','support','union')]
    for count in range(1,4):
        for ids in combinations((500,272,739),count):
            choices.append(('without-'+'-'.join(map(str,ids)), 'ribbon',dict(bypass_veto_sources=ids)))
    for mode in ('support','union'):
        for origin in (272,739,501):
            choices.append((f'{mode}-whole-{origin}',mode,dict(skip_source=origin)))
        if contacts:
            choices.append((f'{mode}-pin-tip',mode,dict(pin_contact=(501,171*192+171,424))))
    rows, jobs = [], []
    for name, mode, options in choices:
        stem = output/name
        raw = probe(node,wasm,source/'input.rgba',(size,size),4,stem,
                    '' if mode=='control' else f'local-guard-{mode}',watch,context=True,**options)
        if not options:
            assert stem.with_suffix('.svg').read_bytes()==(source/f'{mode}.svg').read_bytes()
            assert stem.with_suffix('.rgba').read_bytes()==(source/f'{mode}.rgba').read_bytes()
        final,_ = simplify_svg_colors(raw)
        (output/f'{name}-final.svg').write_text(final,encoding='utf-8')
        pixels = np.asarray(Image.frombytes('RGBA',(size,size),stem.with_suffix('.rgba').read_bytes()))
        labels = palette_labels(pixels[:,:,:3],PALETTE)
        events = [json.loads(line) for line in stem.with_suffix('.jsonl').read_text().splitlines()]
        rows.append(dict(variant=name,mode=mode,requested=options,
                         interventions=[e for e in events if e['event'] in ('veto_intervention','context_intervention','contact_intervention')],
                         watch_pixel=pixels[140,172].tolist(),segmented_topology=topology(labels),
                         uncovered_raster_pixels=int(np.count_nonzero(pixels[:,:,3]==0)),
                         split_audit=audit_split_events(stem.with_suffix('.jsonl'))))
        jobs.append(dict(input=str((output/f'{name}-final.svg').resolve()),
                         output=str((output/f'{name}-final.png').resolve()),scale=4))
    renderer = render(node,output,'traces',jobs)
    reference = read_labels(source/'reference.png')
    for row in rows:
        actual = read_labels(output/f"{row['variant']}-final.png")
        row.update(geometry_metrics(reference,actual,4))
        row['rendered_topology'] = topology(actual)
        row['local'] = {}
        for name, box in SCENES['triple-junction']['regions'].items():
            left,top,right,bottom = [round((v+phase)*4) for v in box]
            ref, act = reference[top:bottom,left:right],actual[top:bottom,left:right]
            row['local'][name] = dict(uncovered_area_px=float(np.count_nonzero((ref!=0)&(act==0))/16),
                                     mismatch_area_px=float(np.count_nonzero(ref!=act)/16))
        print(row['variant'],'diagonal',row['local']['diagonal']['uncovered_area_px'],
              'components',row['rendered_topology']['1']['components'],flush=True)
    result = dict(case=source.name,wasm_sha256=hashlib.sha256(wasm.read_bytes()).hexdigest(),
                  input_sha256=hashlib.sha256((source/'input.rgba').read_bytes()).hexdigest(),
                  previous_controls_exact=True,renderer=renderer,rows=rows)
    (output/'report.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--node',required=True)
    parser.add_argument('--wasm',type=Path,required=True)
    parser.add_argument('--contacts',action='store_true')
    args=parser.parse_args()
    run(args.root,args.output,args.node,args.wasm,args.contacts)
