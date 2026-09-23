"""Trace only the two neck scales and the changed Mickey detail in the isolated backend."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

from tools.backend_probe.inspect import probe


CASES = (
    ('target', 'junction-tip-counterexamples', 'thin-neck-192-phase0.5'),
    ('other_size', 'junction-tip-counterexamples', 'thin-neck-384-phase0.5'),
    ('real_detail', 'junction-tip-regressions', 'Mickey_Mouse'),
)


def groups(events):
    result = []
    pending = []
    for event in events:
        kind = event.get('event')
        if kind == 'fit_polygon':
            group = dict(polygon=event, turns=[], fits=[], edits=[])
            result.append(group)
            pending.append(group)
        elif kind == 'fit_turn':
            result[-1]['turns'].append(event)
        elif kind == 'fit_path':
            result[-1]['smooth'] = event
        elif kind == 'fit_segment':
            result[-1]['fits'].append(event)
        elif kind == 'fit_support_edit':
            result[-1]['edits'].append(event)
        elif kind == 'output':
            for group in pending:
                group['output'] = {key:event[key] for key in ('id','color','area')}
            pending.clear()
    return result


def run(root, output, node, wasm, variant='junction-back', representation=None):
    output.mkdir(parents=True, exist_ok=False)
    result = {'wasm_sha256':hashlib.sha256(wasm.read_bytes()).hexdigest(),
              'representation':representation, 'cases':{}}
    for label,family,name in CASES:
        old=root/family/name
        prior=next(row for row in json.loads((root/family/'report.json').read_text())['rows'] if row['case']==name)
        if 'size' in prior:
            size=(prior['size'],prior['size'])
        else:
            with Image.open(old/'prepared.png') as image:
                size=image.size
        new=output/label
        new.mkdir()
        record=dict(name=name,size=size,preprocessing=prior['preprocessing'],runs={})
        for mode in ('previous',variant):
            stem=new/mode
            raw=probe(node,wasm,old/'input.rgba',size,prior['preprocessing']['filter_speckle'],stem,
                      patch='local-guard-contact-tip',watch=0,fit_trace=True,
                      contour_guard='hole-run-relative',curve_anchor=True,
                      fit_variant=mode if mode!='previous' else None,
                      fit_representation=representation)
            reference_root=root/('seam-contour-combined-controlled' if family=='junction-tip-counterexamples'
                                 else 'seam-contour-combined-real')
            reference=(reference_root/name/'contour-guard.svg') if family=='junction-tip-regressions' else \
                      (reference_root/family/name/'contour-guard.svg')
            candidate=(root/('neck-junction-full' if family=='junction-tip-counterexamples'
                             else 'neck-junction-real')/
                       (family if family=='junction-tip-counterexamples' else '')/name/'contour-guard.svg')
            expected=reference if mode=='previous' else candidate if variant=='junction-back' else None
            if expected is not None and representation in (None, 'forward:zero'):
                assert raw==expected.read_text(encoding='utf-8'), (name,mode)
            assert stem.with_suffix('.rgba').read_bytes()==(old/'contact-tip.rgba').read_bytes()
            events=[json.loads(line) for line in stem.with_suffix('.jsonl').read_text().splitlines()]
            parsed=groups(events)
            (new/f'{mode}-groups.json').write_text(json.dumps(parsed,indent=2),encoding='utf-8')
            record['runs'][mode]=dict(groups=len(parsed),edits=[dict(group=i,output=g.get('output'),**e)
                                            for i,g in enumerate(parsed) for e in g['edits']],
                                         raw_svg_matches_saved=(raw==expected.read_text(encoding='utf-8'))
                                         if expected is not None else None,
                                         segmentation_matches_saved=True)
        before=json.loads((new/'previous-groups.json').read_text())
        after=json.loads((new/f'{variant}-groups.json').read_text())
        assert len(before)==len(after)
        record['changed_groups']=[]
        for i,(a,b) in enumerate(zip(before,after)):
            if a['smooth']['cuts']==b['smooth']['cuts']:
                continue
            assert a['polygon']==b['polygon'] and a['smooth']['points']==b['smooth']['points']
            removed=[j for j,(x,y) in enumerate(zip(a['smooth']['cuts'],b['smooth']['cuts'])) if x and not y]
            added=[j for j,(x,y) in enumerate(zip(a['smooth']['cuts'],b['smooth']['cuts'])) if y and not x]
            changes=dict(group=i,output=b.get('output'),removed=removed,added=added,edits=b['edits'],
                         polygon_identical=True,smooth_identical=True,fit_count_before=len(a['fits']),
                         fit_count_after=len(b['fits']),sample_count=len(a['smooth']['points']))
            record['changed_groups'].append(changes)
        result['cases'][label]=record
        print(name,'groups',len(before),'changed',record['changed_groups'],flush=True)
    (output/'report.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--node',required=True)
    p.add_argument('--wasm',type=Path,required=True)
    p.add_argument('--variant',default='junction-back')
    p.add_argument('--representation')
    a=p.parse_args();run(a.root,a.output,a.node,a.wasm,a.variant,a.representation)
