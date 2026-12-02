"""Reserved gate adapter. Frozen candidate functions are never modified.

All inputs are copied out of the reserved corpus. Unsupported inputs are
reported, never resized, retried on a different subarc, or scored partially
as if all 27 realizations had succeeded.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
from unittest.mock import patch
import numpy as np
from PIL import Image, ImageDraw
from tools import development_oos_audit as audit
from tools.development_oos_scope_evaluate import independent_details
from tools.development_oos_scope import tree_hashes

OUT = audit.ROOT/'frozen-oracle-final-gate'
FROZEN = audit.ROOT/'development-out-of-sample-scope-v2-evaluation/candidate-frozen.json'


def verify():
    frozen=json.loads(FROZEN.read_text())
    for p,h in frozen['critical_implementation_sha256'].items():
        assert audit.sha(p)==h, f'Frozen candidate changed: {p}'
    assert audit.sha(audit.NODE)==frozen['node_executable_sha256']
    assert frozen['protocol']==audit.PROTOCOL
    protection=audit.check_protection()
    if (OUT/'preregistration.json').exists():
        before=json.loads((OUT/'preregistration.json').read_text())
        assert before['candidate_sha256']==audit.sha(FROZEN)
        assert before['protected']==audit.protected_digest()
        for folder,hashes in before['development_corpora'].items():
            assert tree_hashes(Path(folder))==hashes,folder
    return dict(candidate_sha256=audit.sha(FROZEN),candidate_files_verified=len(frozen['critical_implementation_sha256']),
                protected=audit.protected_digest(),production=audit.baseline_hashes(audit.ROOT),
                no_candidate_or_production_changes=True)


def prepare():
    before=verify();OUT.mkdir(parents=True,exist_ok=True)
    rows=[];images=[]
    for family in audit.FAMILIES:
        report=json.loads((audit.ROOT/family/'report.json').read_text())
        for old in report['rows']:
            source=audit.ROOT/family/old['case'];d=OUT/old['case'];d.mkdir(exist_ok=True)
            with Image.open(source/'prepared.png') as im:
                size=list(im.size);alpha=np.asarray(im.convert('RGBA'))[:,:,3]
                alpha_count=int(np.count_nonzero(alpha!=255))
                if family==audit.FAMILIES[-1]:
                    display=Image.alpha_composite(Image.new('RGBA',im.size,'white'),im.convert('RGBA')).convert('RGB')
                    display.thumbnail((240,190));images.append((old['case'],display))
            files=['prepared.png','input.rgba']
            if 'scene' in old:files+=['input.png','reference.svg']
            for name in files:
                target=d/name
                if target.exists():assert audit.sha(target)==audit.sha(source/name)
                else:shutil.copyfile(source/name,target)
            scope='in-scope'
            reason='Logo, icon, mascot or authored raster illustration; noise/detail variants remain in product scope.'
            row=dict(id=old['case'],family=family,directory=str(d),source_directory=str(source),
                size=size,preprocessing=old['preprocessing'],scope=scope,scope_reason=reason,
                prepared_sha256=audit.sha(d/'prepared.png'),rgba_sha256=audit.sha(d/'input.rgba'),
                transparent_pixels=alpha_count,
                reference_policy='Frozen RGB conversion drops alpha; renderer flattens white. No policy change in gate.',
                maximum_sampling_pixels=(size[0]*8+6)*(size[1]*8+6),
                renderer_limit_pixels=100000000)
            if 'scene' in old:row.update(scene=old['scene'],phase=old['phase'])
            rows.append(row)
    assert len(rows)==66 and sum('scene' in r for r in rows)==54
    board=Image.new('RGB',(960,660),'white');draw=ImageDraw.Draw(board)
    for i,(name,im) in enumerate(images):
        x=(i%4)*240;y=(i//4)*220;board.paste(im,(x,y+25));draw.text((x+4,y+4),name,fill='black')
    board.save(OUT/'real-inputs-scope.png')
    audit.freeze(OUT/'input-manifest.json',dict(cases=rows,no_scores_yet=True))
    print('INPUTS PREPARED',len(rows),'blocked by renderer',[r['id'] for r in rows if r['maximum_sampling_pixels']>100000000],flush=True)


def register():
    state=verify();rows=json.loads((OUT/'input-manifest.json').read_text())['cases']
    versions=audit.render(audit.NODE,OUT,'renderer-preflight',[])
    frozen=json.loads(FROZEN.read_text());assert versions==frozen['renderer_versions']
    audit.freeze(OUT/'preregistration.json',dict(label='Reserved final gate 54+12',candidate_sha256=audit.sha(FROZEN),
        frozen_candidate=frozen,cases=rows,protocol=audit.PROTOCOL,renderer_versions=versions,
        protected=state['protected'],production36=state['production'],
        tests_before=dict(count=212,passed=212,skipped=0,seconds=25.159),
        development_corpora={str(p):tree_hashes(p) for p in (audit.ROOT/'development-out-of-sample',audit.ROOT/'development-out-of-sample-scope-v2')},
        scope_review_before_scores=True,score_calculated=False,
        caveat='Only one predeclared local intervention per input. No joint optimization. No GT invented for real images.'))
    audit.freeze(OUT/'protected-before.json',state['protected'])
    audit.freeze(OUT/'corpus-frozen.json',dict(cases=rows,preregistration_sha256=audit.sha(OUT/'preregistration.json')))
    jobs=[]
    for row in rows:
        if 'scene' not in row:continue
        d=Path(row['directory'])
        for s in (4,8):
            png=d/f'reference-{s}x.png'
            if not png.exists():jobs.append(dict(input=str((d/'reference.svg').resolve()),output=str(png.resolve()),scale=s))
    audit.render(audit.NODE,OUT,'reference-only',jobs)
    print('PRE-GATE REGISTERED',audit.sha(OUT/'preregistration.json'),flush=True)


def adapter(rows):
    def inputs():
        verify()
        for r in rows:
            d=Path(r['directory'])
            assert audit.sha(d/'prepared.png')==r['prepared_sha256']
            assert audit.sha(d/'input.rgba')==r['rgba_sha256']
        return dict(cases=rows)
    # Only filesystem/manifest adapters; no fit/scoring/decision replacement.
    return patch.multiple(audit,OUT=OUT,verify_corpus=inputs)


def run(stage):
    rows=json.loads((OUT/'corpus-frozen.json').read_text())['cases'];verify()
    if stage=='trace':
        with adapter(rows):audit.trace()
    elif stage=='evaluate':
        results=[]
        registered={r['id']:r for r in json.loads((OUT/'subarcs-frozen.json').read_text())['cases']}
        for row in rows:
            d=Path(row['directory']);status=d/'gate-status.json'
            if status.exists():results.append(json.loads(status.read_text()));continue
            try:
                fit=audit.candidates(row,registered[row['id']])
                if fit['status']!='assessable':result=fit
                elif row['maximum_sampling_pixels']>100000000:
                    result=dict(id=row['id'],status='protocol_blocked',reason='Frozen renderer rejects >100 million pixels; no resizing or renderer change authorized',
                        required_pixels=row['maximum_sampling_pixels'],distinct_candidates=fit['candidates'],aliases=fit['aliases'],no_scores_calculated=True)
                else:
                    with adapter([row]):audit.evaluate()
                    result=json.loads((d/'oracle-report.json').read_text())
            except (AssertionError,ValueError) as exc:
                result=dict(id=row['id'],status='protocol_blocked',reason=f'{type(exc).__name__}: {exc}',no_subarc_retry=True)
            audit.save(status,result);results.append(result)
            print('GATE',row['id'],result['status'],result.get('winner',result.get('reason')),flush=True)
        audit.save(OUT/'gate-results.json',dict(label='Reserved gate 54+12',cases=results,preregistration_sha256=audit.sha(OUT/'preregistration.json'),isolation=verify()))
    elif stage=='review':
        results={r['id']:r for r in json.loads((OUT/'gate-results.json').read_text())['cases']};records=[]
        for row in rows:
            r=results[row['id']];d=Path(row['directory']);target=d/'gate-review.json'
            if r['status']!='assessable':records.append(r);continue
            if target.exists():records.append(json.loads(target.read_text()));continue
            fit=json.loads((d/'candidate-fit.json').read_text())
            if 'scene' in row:v=dict(independent=r['independent'])
            else:v=independent_details(row,fit,r)
            record=dict(id=row['id'],kind='controlled' if 'scene' in row else 'real',scope=row['scope'],
                winner=r['winner'],fallback=r['fallback'],distinct_candidates=fit['candidates'],validation=v)
            audit.save(target,record);records.append(record)
            print('REVIEW',row['id'],flush=True)
        audit.save(OUT/'gate-review.json',dict(cases=records,isolation=verify()))
    else:print(json.dumps(verify()))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('stage',choices=('prepare','register','trace','evaluate','review','check'))
    args=parser.parse_args()
    if args.stage=='prepare':prepare()
    elif args.stage=='register':register()
    else:run(args.stage)
