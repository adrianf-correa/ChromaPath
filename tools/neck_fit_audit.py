"""Localized diagnostic gate for thin-neck; never part of production.

Fixture coordinates below describe measurement ROIs, NOT backend decisions.
All backend candidates receive only the contour, without fixture identifiers.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from src.svg_postprocess import simplify_svg_colors
from tools.backend_probe.inspect import probe
from tools.geometry_experiment import read_labels, render
from tools.geometry_metrics import geometry_metrics, mask_metrics, path_complexity
from tools.local_split_metrics import topology
from tools.residual_boundary_audit import extremum


def group_trace(events):
    groups = []
    for event in events:
        if event['event'] == 'fit_polygon':
            groups.append(dict(polygon=event, turns=[], segments=[]))
        elif event['event'] == 'fit_turn':
            groups[-1]['turns'].append(event)
        elif event['event'] == 'fit_path':
            groups[-1]['smooth'] = event
        elif event['event'] == 'fit_segment':
            points = np.asarray(event['points'], dtype=float)
            start, end = points[1] - points[0], points[-2] - points[-1]
            event['endpoint_tangents'] = [
                (v / np.linalg.norm(v)).tolist() for v in (start, end)]
            groups[-1]['segments'].append(event)
    return groups


def run(root, output, node, wasm, variants):
    output.mkdir(parents=True, exist_ok=False)
    case = 'thin-neck-192-phase0.5'
    old = root / 'junction-tip-counterexamples' / case
    record = next(r for r in json.loads((old.parent / 'report.json').read_text())['rows']
                  if r['case'] == case)
    ownership = next(r for r in json.loads((root / 'residual-ownership-audit/report.json').read_text())['rows']
                     if r['case'] == case)
    tips = [p['pixel'] for p in ownership['source_pixel_values'] if p['before'] != p['after']]
    # Diagnostic ablation selected by geometric side, never a repair rule.
    right_tip = max(tips, key=lambda p: p % record['size'])
    configs = [('control', '', None, None), ('contact-tip', 'local-guard-contact-tip', None, None),
               ('return-right', 'local-guard-contact-tip', None,
                (ownership['causal_source'], right_tip, ownership['context']['accepted']['whole_target']))]
    configs += [(v, 'local-guard-contact-tip', v, None) for v in variants]
    rows, jobs = [], []
    for name, mode, variant, reassign in configs:
        stem = output / name
        raw = probe(node, wasm, old / 'input.rgba', (record['size'], record['size']),
                    record['preprocessing']['filter_speckle'], stem, mode, watch=0,
                    context=True, fit_trace=True, fit_variant=variant, reassign_contact=reassign)
        final = simplify_svg_colors(raw)[0]
        final_path = output / f'{name}-final.svg'
        final_path.write_text(final, encoding='utf-8')
        jobs.append(dict(input=str(final_path.resolve()), output=str((output / f'{name}-final.png').resolve()), scale=4))
        events = [json.loads(line) for line in stem.with_suffix('.jsonl').read_text().splitlines()]
        trace = group_trace(events)
        (output / f'{name}-fit.json').write_text(json.dumps(trace, indent=2), encoding='utf-8')
        row = dict(name=name, complexity=path_complexity(raw), fit_curves=sum(len(g['segments']) for g in trace),
                   sha256=hashlib.sha256(raw.encode()).hexdigest())
        if name in ('control', 'contact-tip'):
            row['saved_svg_identical'] = raw == (old / f'{name}.svg').read_text(encoding='utf-8')
            row['saved_segmentation_identical'] = stem.with_suffix('.rgba').read_bytes() == (old / f'{name}.rgba').read_bytes()
            assert row['saved_svg_identical'] and row['saved_segmentation_identical']
        rows.append(row)
    renderer = render(node, output, 'fit', jobs)
    reference = read_labels(old / 'reference.png')
    for row in rows:
        name = row['name']
        actual = read_labels(output / f'{name}-final.png')
        row.update(geometry_metrics(reference, actual, 4))
        row['topology'] = topology(actual)
        row['extrema'] = extremum(reference, actual)
        # Half-plane separating the circles, kept away from triangle.
        row['right_circle'] = mask_metrics(reference[:420, 440:] == 1, actual[:420, 440:] == 1, 4)
        row['neck'] = {}
        for label, box in [('bridge', (75.5, 65.5, 117.5, 75.5)), ('right_junction', (117, 63, 128, 79))]:
            l,t,r,b = [round(v*4) for v in box]
            a, c = reference[t:b,l:r], actual[t:b,l:r]
            row['neck'][label] = dict(uncovered_area_px=float(np.count_nonzero((a != 0) & (c == 0))/16),
                                     mismatch_area_px=float(np.count_nonzero(a != c)/16))
        row['segmentation_equals_tip'] = (output / f'{name}.rgba').read_bytes() == (output / 'contact-tip.rgba').read_bytes()
        print(name, 'max', row['silhouette']['boundary_max_px'], 'circle', row['right_circle'],
              'neck', row['neck'], 'topology', {k:(v['components'],v['holes']) for k,v in row['topology'].items()}, flush=True)
    report = dict(case=case, wasm_sha256=hashlib.sha256(wasm.read_bytes()).hexdigest(), renderer=renderer, rows=rows)
    (output / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('outputs/backend-investigation'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--node', required=True)
    parser.add_argument('--wasm', type=Path, required=True)
    parser.add_argument('--variants', nargs='*', default=[])
    args = parser.parse_args()
    run(args.root, args.output, args.node, args.wasm, args.variants)
