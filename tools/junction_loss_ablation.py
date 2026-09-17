"""Isolate junction contact losses using single-operation whole-merge controls.

Numeric source IDs belong only to these recorded fixtures, never to a candidate.
Whole-merge controls change an operation and its downstream cascade, not one pixel.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from src.svg_postprocess import simplify_svg_colors
from tools.backend_probe.inspect import probe
from tools.geometry_experiment import read_labels, render
from tools.geometry_metrics import geometry_metrics
from tools.local_split_fixtures import GUARD_SCENES, SCENES
from tools.local_split_metrics import audit_split_events, topology


def run(root, output, node, wasm, reassignments=False, tip=False):
    output.mkdir(parents=True, exist_ok=False)
    rows, jobs = [], []
    cases = (
        ('stress', 'curved-stroke', (262, 552), 5883),
        ('counterexamples', 'triple-junction', (501,), 33003),
    )
    for kind, scene, sources, watch in cases:
        case = f'{scene}-192-phase0.5'
        previous = root / f'junction-{kind}' / case
        directory = output / case
        directory.mkdir()
        choices = [(name, mode, {}) for name, mode in (
            ('control', ''), ('union', 'union'), ('anchor', 'anchor'),
            ('contact-run', 'contact'))]
        if tip:
            choices.append(('contact-tip', 'contact-tip', {}))
        choices += [(f'contact-whole-{source}', 'contact', dict(skip_source=source)) for source in sources]
        if reassignments:
            pins = [(262, 5883, target) for target in (2, 323, 552)] if scene == 'curved-stroke' else [(501, 33004, 2)]
            choices += [(f'contact-tip-{pixel}-to-{target}', 'contact', dict(reassign_contact=(source, pixel, target)))
                        for source, pixel, target in pins]
        for name, mode, options in choices:
            stem = directory / name
            raw = probe(node, wasm, previous / 'input.rgba', (192, 192), 4,
                        stem, f'local-guard-{mode}' if mode else '', watch,
                        context=True, **options)
            if not options and name != 'contact-tip':
                for suffix in ('.svg', '.rgba'):
                    assert stem.with_suffix(suffix).read_bytes() == (previous / (name + suffix)).read_bytes()
            events = [json.loads(line) for line in stem.with_suffix('.jsonl').read_text().splitlines()]
            final, _ = simplify_svg_colors(raw)
            (directory / f'{name}-final.svg').write_text(final, encoding='utf-8')
            pixels = np.asarray(Image.frombytes('RGBA', (192, 192), stem.with_suffix('.rgba').read_bytes()))
            rows.append(dict(case=case, scene=scene, variant=name, requested=options,
                             input_sha256=hashlib.sha256((previous / 'input.rgba').read_bytes()).hexdigest(),
                             interventions=[e for e in events if e['event'] in ('context_intervention', 'contact_reassignment')],
                             decisions=[{k: v for k, v in e.items() if k not in ('points', 'witnesses')}
                                        for e in events if e['event'] in ('local_split', 'local_contact', 'contact_rejected')],
                             uncovered_raster_pixels=int(np.count_nonzero(pixels[:, :, 3] == 0)),
                             split_audit=audit_split_events(stem.with_suffix('.jsonl')),
                             equals_union={suffix: stem.with_suffix(suffix).read_bytes() ==
                                           (previous / ('union' + suffix)).read_bytes() for suffix in ('.svg', '.rgba')}))
            jobs.append(dict(input=str((directory / f'{name}-final.svg').resolve()),
                             output=str((directory / f'{name}-final.png').resolve()), scale=4))
    renderer = render(node, output, 'traces', jobs)
    for row in rows:
        kind = 'stress' if row['scene'] in GUARD_SCENES else 'counterexamples'
        reference = read_labels(root / f'junction-{kind}' / row['case'] / 'reference.png')
        actual = read_labels(output / row['case'] / f"{row['variant']}-final.png")
        if not row['requested'] and row['variant'] != 'contact-tip':
            assert np.array_equal(actual, read_labels(root / f'junction-{kind}' / row['case'] / f"{row['variant']}-final.png"))
        row.update(geometry_metrics(reference, actual, 4))
        row['rendered_topology'] = topology(actual)
        row['local'] = {}
        for name, box in (GUARD_SCENES | SCENES)[row['scene']]['regions'].items():
            left, top, right, bottom = [round((v + .5) * 4) for v in box]
            ref, act = reference[top:bottom, left:right], actual[top:bottom, left:right]
            row['local'][name] = dict(uncovered_area_px=float(np.count_nonzero((ref != 0) & (act == 0))) / 16,
                                     mismatch_area_px=float(np.count_nonzero(ref != act)) / 16)
        print(row['case'], row['variant'], row['local'], row['equals_union'], flush=True)
    result = dict(wasm_sha256=hashlib.sha256(wasm.read_bytes()).hexdigest(),
                  prior_controls_exact=True, renderer=renderer, rows=rows)
    (output / 'report.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('outputs/backend-investigation'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--node', required=True)
    parser.add_argument('--wasm', type=Path, required=True)
    parser.add_argument('--reassignments', action='store_true')
    parser.add_argument('--tip', action='store_true')
    args = parser.parse_args()
    run(args.root, args.output, args.node, args.wasm, args.reassignments, args.tip)
