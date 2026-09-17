"""Diagnostic factorial ablation of three observed ribbon vetoes, not a rule.

Reuses the recorded seam fixture; IDs must never be used in a general candidate.
Disables ONLY elongated-support vetoes, keeping all other partition safeguards.
"""
import argparse
import hashlib
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from PIL import Image

from src.svg_postprocess import simplify_svg_colors
from tools.backend_probe.inspect import probe
from tools.fringe_experiment import fringe_metrics
from tools.geometry_experiment import read_labels, render
from tools.geometry_fixtures import PALETTE
from tools.geometry_metrics import geometry_metrics, palette_labels
from tools.local_split_metrics import audit_split_events, topology


def moments(points, width):
    """Independent diagnostic PCA on unique coordinates (not a backend rule)."""
    points = sorted(set(points))
    xy = np.array([(p % width, p // width) for p in points], dtype=float)
    centered = xy - xy.mean(axis=0)
    values, vectors = np.linalg.eigh(centered.T @ centered / len(points))
    return dict(area=len(points), bbox=[*xy.min(axis=0).tolist(), *xy.max(axis=0).tolist()],
                ratio=None if values[0] <= 1e-12 else float(np.sqrt(values[1]/values[0])),
                elongated4=bool(values[1] > 0 and values[1] >= 16*max(values[0], 0)),
                axis=vectors[:,1].tolist())


def support_geometry(event):
    if not (event['source_complete'] and event['target_complete']):
        return dict(source=event['source'], target=event['target'], complete=False)
    source, target = event['source_points'], event['target_points']
    a, b = moments(source, event['width']), moments(target, event['width'])
    angle = np.degrees(np.arccos(np.clip(abs(np.dot(a['axis'], b['axis'])), 0, 1)))
    return dict(source=event['source'], target=event['target'], complete=True,
                source_geometry=a, target_geometry=b,
                union_geometry=moments(source+target, event['width']),
                alignment_degrees=float(angle), overlap=len(set(source)&set(target)))


def run(root, output, node, wasm):
    output.mkdir(parents=True, exist_ok=False)
    source = root / 'ribbon-geometry/seam-192-phase0.5'
    size, phase, watch = 192, .5, 40*192+20
    rgba = source / 'input.rgba'
    assert len(rgba.read_bytes()) == size*size*4
    choices = [('control', '', ()), ('barrier', 'local-guard-barrier', ())]
    observed_ids = (196, 273, 1024)  # Fixed-fixture diagnostics only.
    for count in range(4):
        for subset in combinations(observed_ids, count):
            name = 'without-'+'-'.join(map(str, subset)) if subset else 'ribbon'
            choices.append((name, 'local-guard-ribbon', subset))
    jobs, rows = [], []
    for name, mode, subset in choices:
        stem = output / name
        raw = probe(node, wasm, rgba, (size,size), 4, stem, mode, watch,
                    context=True, bypass_veto_sources=subset)
        if name in ('control', 'barrier', 'ribbon'):
            assert stem.with_suffix('.svg').read_bytes() == (source/f'{name}.svg').read_bytes(), name
        final, delta = simplify_svg_colors(raw)
        (output/f'{name}-final.svg').write_text(final, encoding='utf-8')
        pixels = np.asarray(Image.frombytes('RGBA', (size,size), stem.with_suffix('.rgba').read_bytes()))
        segmented = palette_labels(pixels[:,:,:3], PALETTE)
        Image.fromarray(pixels).save(output/f'{name}-segmented.png')
        events = [json.loads(line) for line in stem.with_suffix('.jsonl').read_text().splitlines()]
        interventions = [e for e in events if e['event']=='veto_intervention']
        assert {e['source'] for e in interventions} == set(subset), (name, interventions)
        rows.append(dict(variant=name, bypass_sources=subset, interventions=interventions,
                         segmented_fringe=fringe_metrics(segmented,size,phase,1),
                         segmented_topology=topology(segmented),
                         uncovered_raster_pixels=int(np.count_nonzero(pixels[:,:,3]==0)),
                         support_geometry=[support_geometry(e) for e in events if e['event']=='support_context'],
                         split_audit=audit_split_events(stem.with_suffix('.jsonl')), delta_e=delta))
        jobs.append(dict(input=str((output/f'{name}-final.svg').resolve()),
                         output=str((output/f'{name}-final.png').resolve()),scale=4))
    renderer = render(node, output, 'traces', jobs)
    reference = read_labels(source/'reference.png')
    for row in rows:
        actual = read_labels(output/f"{row['variant']}-final.png")
        row.update(geometry_metrics(reference,actual,4))
        row['rendered_topology'] = topology(actual)
        row['fringe'] = fringe_metrics(actual,size,phase,4)
        print(row['variant'], 'max', row['silhouette']['boundary_max_px'],
              'fringe', sum(v['foreign_area_px'] for v in row['fringe'].values()), flush=True)
    result = dict(case=source.name, wasm_sha256=hashlib.sha256(wasm.read_bytes()).hexdigest(),
                  input_sha256=hashlib.sha256(rgba.read_bytes()).hexdigest(),
                  previous_controls_exact=True, renderer=renderer, rows=rows,
                  note='Factorial diagnostic IDs are never a candidate algorithm.')
    (output/'report.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('outputs/backend-investigation'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--node', required=True)
    parser.add_argument('--wasm', type=Path, required=True)
    args = parser.parse_args()
    run(args.root,args.output,args.node,args.wasm)
