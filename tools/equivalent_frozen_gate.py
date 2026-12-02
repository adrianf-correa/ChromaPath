"""Clean complete reserved gate with proven-equivalent infrastructure only."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from unittest.mock import patch
import numpy as np
from tools import frozen_oracle_final_gate as old_gate
from tools import gate_strip_infrastructure as infra
from tools.gate_large_validation import independent,nearest_colors_bands
from tools.development_oos_review import nearest_colors
from tools.geometry_metrics import palette_labels,geometry_metrics
from tools.geometry_fixtures import PALETTE
from tools.splice_tangent_oracle_audit import label_metrics
from tools.splice_raster_sampling_audit import sampling_svg,comparisons
from tools.splice_raster_stability_audit import mse,rankings,block_mean
from tools.development_oos_scope import tree_hashes

OUT=infra.OUT
OLD=old_gate.OUT
AUDIT=old_gate.audit
INFRA_FILES=(Path(__file__),Path('tools/gate_strip_infrastructure.py'),Path('tools/render_gate_strips.cjs'),Path('tools/gate_large_validation.py'))


def state():
    result=old_gate.verify()
    if (OUT/'preregistration.json').exists():
        registered=json.loads((OUT/'preregistration.json').read_text())
        assert registered['candidate_sha256']==result['candidate_sha256']
        for p,h in registered['infrastructure_sha256'].items():assert AUDIT.sha(p)==h,p
        assert tree_hashes(OLD)==registered['previous_gate_artifacts'], 'Previous gate artifacts changed'
    return result


def conditions():
    return [(s,phase,pad) for s in AUDIT.SCALES for phase,pad in [*((p,1) for p in AUDIT.PHASES),((.5,.5),3)]]


def prepare():
    isolation=state();proof=json.loads((OUT/'equivalence-proof.json').read_text())
    for p,h in proof['infrastructure_sha256'].items():assert AUDIT.sha(p)==h
    assert proof['native_max_error']==proof['mse_max_error']==proof['rgb_pixel_difference']==0
    # Exact class-proxy allocation equivalence on an already-completed real.
    d=OLD/'Mickey_Mouse';v=json.loads((d/'gate-review.json').read_text())['validation']['proxy']
    palette=[tuple(int(f[i:i+2],16) for i in (1,3,5)) for f in v['fixed_palette']]
    labels=[]
    for scale in (4,8):
        rgb=AUDIT.rgb(d/f'normal-{scale}x.png')
        np.testing.assert_array_equal(nearest_colors_bands(rgb,palette),nearest_colors(rgb,palette))
        labels.append(dict(scale=scale,labels_exact=True))
    rows=[];subarcs=json.loads((OLD/'subarcs-frozen.json').read_text());source_rows=json.loads((OLD/'corpus-frozen.json').read_text())['cases']
    for r in source_rows:
        source=Path(r['directory']);directory=OUT/r['id'];directory.mkdir(exist_ok=True)
        fit=json.loads((source/'candidate-fit.json').read_text())
        files=['prepared.png','input.rgba','backend.svg','backend.jsonl','candidate-fit.json']
        if 'scene' in r:files+=['reference.svg','reference-4x.png','reference-8x.png']
        files+= [f'{name}.svg' for name in fit.get('candidates',[])]
        for name in files:
            dst=directory/name
            if dst.exists():assert AUDIT.sha(dst)==AUDIT.sha(source/name)
            else:shutil.copyfile(source/name,dst)
        selected=next(s for s in subarcs['cases'] if s['id']==r['id'])
        assert AUDIT.sha(directory/'backend.svg')==selected['source_sha256']
        assert AUDIT.sha(directory/'backend.jsonl')==selected['trace_sha256']
        for name,h in fit.get('candidate_sha256',{}).items():assert AUDIT.sha(directory/f'{name}.svg')==h
        rows.append(dict(**{k:v for k,v in r.items() if k!='directory'},directory=str(directory),
            applicability='not-applicable / no eligible segment' if selected['selected'] is None else 'applicable',
            input_candidate_artifact_sha256={name:AUDIT.sha(directory/name) for name in files}))
    assert len(rows)==66 and sum(r['applicability'].startswith('not-applicable') for r in rows)==6
    # Re-confirm no eligibility using the exact existing selector, without fits.
    for r in rows:
        if r['applicability']=='applicable':continue
        groups,_,_,_=AUDIT.mapped_trace(Path(r['directory'])/'backend');contours=[np.asarray(g['polygon']['points']) for g in groups];eligible=0
        for gi,g in enumerate(groups):
            for fit in g['fits']:
                points=AUDIT.geometric_vertices(np.asarray(fit['points']))
                if not 3<=len(points)<=100:continue
                ev=AUDIT.describe_events(points,contours,gi)
                indices=sorted(set([0,len(points)-1,*AUDIT.selected_indices(ev,'peaks_contact')]))
                eligible+=len(indices)>=3
        assert eligible==0,r['id']
    AUDIT.freeze(OUT/'preregistration.json',dict(label='Reserved gate 54+12, equivalent execution v1',
        candidate_sha256=isolation['candidate_sha256'],frozen_candidate=json.loads(old_gate.FROZEN.read_text()),
        cases=rows,protected=isolation['protected'],production36=isolation['production'],
        logical_protocol=AUDIT.PROTOCOL,conditions=[dict(scale=s,phase=list(p),padding=pad) for s,p,pad in conditions()],
        renderer='Same Node/sharp/libvips/librsvg/cairo, full SVG canvas; downstream extract RGB bands to owned temporary raw file. Header guard disabled only in new versioned infrastructure.',
        integration='Exact same sum/correction/division operations; 64-native-row bands plus fractional vertical halo; existing MSE/paired functions unchanged',
        resource_note='RGB output/integration do not allocate a full high-res application buffer; no claim that renderer internals never retain raster caches',
        no_new_candidates_or_metrics_or_thresholds=True,score_calculated=False,
        previous_gate_artifacts=tree_hashes(OLD),equivalence_sha256=AUDIT.sha(OUT/'equivalence-proof.json'),
        class_proxy_allocation_equivalence=labels,infrastructure_sha256={str(p):AUDIT.sha(p) for p in INFRA_FILES}))
    AUDIT.freeze(OUT/'corpus-frozen.json',dict(cases=rows,preregistration_sha256=AUDIT.sha(OUT/'preregistration.json')))
    AUDIT.freeze(OUT/'subarcs-frozen.json',subarcs)
    AUDIT.freeze(OUT/'protected-before.json',isolation['protected'])
    print('NEW EXECUTION REGISTERED 66 inputs, 60 applicable, 6 N/A',flush=True)


def score_case(row):
    d=Path(row['directory']);fit=json.loads((d/'candidate-fit.json').read_text());target=d/'gate-status.json'
    if target.exists():return json.loads(target.read_text())
    if row['applicability'].startswith('not-applicable'):
        result=dict(id=row['id'],status='not-applicable',reason='no eligible segment',winner=None,fallback=False,regret=None)
        AUDIT.save(target,result);return result
    assert fit['status']=='assessable', 'Do not silently change candidate or retry fit'
    prepared=AUDIT.rgb(d/'prepared.png');width,height=row['size'];samples=[];renders=[]
    for s,phase,pad in conditions():
        scores={}
        for name in fit['candidates']:
            tag=f'{name}-grid-{s}-{phase[0]}-{phase[1]}-{pad}';svg=d/f'{tag}.svg';text=sampling_svg((d/f'{name}.svg').read_text(),s,phase,pad)
            if svg.exists():assert svg.read_text()==text
            else:svg.write_text(text,encoding='utf-8')
            meta_path=d/f'{tag}-render.json';native_path=d/f'{tag}-native.npy'
            if native_path.exists() and meta_path.exists():
                meta=json.loads(meta_path.read_text());assert AUDIT.sha(native_path)==meta['native_sha256'];native=np.load(native_path)
            else:
                native,meta=infra.integrated_render(svg,d,s,phase,pad,width,height,tag);AUDIT.save(meta_path,meta)
            scores[name]=mse(prepared,native);renders.append(dict(candidate=name,scale=s,phase=list(phase),padding=pad,**meta))
        samples.append(dict(scale=s,phase=list(phase),padding=pad,scores=scores,ranking=rankings(scores)))
    paired=comparisons(samples,fit['candidates']);winner=paired['paired_dominant_candidate'] or 'normal'
    # Independent renders are the same full-canvas PNG pipeline, guard only off.
    jobs=[dict(input=str((d/f'{n}.svg').resolve()),output=str((d/f'{n}-{s}x.png').resolve()),scale=s,format='png')
        for n in fit['candidates'] for s in (4,8) if not (d/f'{n}-{s}x.png').exists()]
    renderer=infra.render_jobs(d,'independent',jobs) if jobs else None
    independent_metrics={}
    for s in (4,8):
        reference=palette_labels(AUDIT.rgb(d/f'reference-{s}x.png'),PALETTE) if 'scene' in row else None
        records={}
        for n in fit['candidates']:
            im=AUDIT.rgb(d/f'{n}-{s}x.png')
            if reference is not None:
                labels=palette_labels(im,PALETTE);records[n]=dict(geometry=geometry_metrics(reference,labels,s),full=label_metrics(reference,labels,s))
            else:
                averaged=block_mean(im,s);delta=np.max(abs(averaged-prepared),axis=2)
                records[n]=dict(raster_proxy_incorrect_native_area_px2=float(np.count_nonzero(delta>8)),vector_ground_truth_available=False)
        areas={n:v['geometry']['mismatch_area_px'] if reference is not None else v['raster_proxy_incorrect_native_area_px2'] for n,v in records.items()}
        independent_metrics[str(s)]=dict(records=records,areas=areas,best_available=min(areas.values()),regret=areas[winner]-min(areas.values()),winner_minus_normal=areas[winner]-areas['normal'])
    result=dict(id=row['id'],status='assessable',kind='controlled' if 'scene' in row else 'local-real',aliases=fit['aliases'],
        realizations=samples,comparisons=paired,winner=winner,fallback=paired['paired_dominant_candidate'] is None,
        independent=independent_metrics,renders=renders,renderer=renderer,representation_checks=fit['representation_checks'],
        reversed_control_delta_px=fit['reversed_control_delta_px'],clean_score_execution=True)
    AUDIT.save(d/'oracle-report.json',result);AUDIT.save(target,result)
    print('CLEAN GATE',row['id'],winner,'secondary regret4/8',[independent_metrics[str(s)]['regret'] for s in (4,8)],flush=True)
    return result


def run(stage):
    state();rows=json.loads((OUT/'corpus-frozen.json').read_text())['cases']
    if stage=='evaluate':
        records=[]
        for row in rows:
            for name,h in row['input_candidate_artifact_sha256'].items():assert AUDIT.sha(Path(row['directory'])/name)==h
            records.append(score_case(row))
        AUDIT.save(OUT/'gate-results.json',dict(cases=records,applicable=60,not_applicable=6,all_66_processed=True,
            preregistration_sha256=AUDIT.sha(OUT/'preregistration.json'),preservation=state()))
    elif stage=='review':
        results={r['id']:r for r in json.loads((OUT/'gate-results.json').read_text())['cases']};records=[]
        for row in rows:
            r=results[row['id']];d=Path(row['directory']);target=d/'gate-review.json'
            if r['status']=='not-applicable':records.append(r);continue
            if target.exists():records.append(json.loads(target.read_text()));continue
            fit=json.loads((d/'candidate-fit.json').read_text())
            validation=dict(independent=r['independent']) if 'scene' in row else independent(row,fit,r)
            record=dict(id=row['id'],kind='controlled' if 'scene' in row else 'real',winner=r['winner'],scope=row['scope'],
                fallback=r['fallback'],distinct_candidates=fit['candidates'],validation=validation)
            AUDIT.save(target,record);records.append(record);print('CLEAN REVIEW',row['id'],flush=True)
        AUDIT.save(OUT/'gate-review.json',dict(cases=records,preservation=state()))
    else:print(json.dumps(state()))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=('prepare','evaluate','review','check'));a=p.parse_args()
    prepare() if a.stage=='prepare' else run(a.stage)
