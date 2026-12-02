"""Staged, frozen development-out-of-sample audit; never scores the 54+12.

Only the existing four single-cubic interventions are evaluated. Ineligible
or recursive fits are reported, not replaced by favourable fallback cases.
"""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import cv2
import numpy as np
from PIL import Image
from src.preprocess import preprocess_colors
from src.vectorize import preprocess_image
from src.svg_postprocess import simplify_svg_colors
from tools.backend_probe.inspect import probe
from tools.development_oos_fixtures import SCENES, SIZES, REAL_SOURCES, reference_svg
from tools.geometry_experiment import render
from tools.geometry_fixtures import PALETTE
from tools.geometry_metrics import palette_labels, geometry_metrics, mask_metrics
from tools.local_split_metrics import topology
from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_composite_context_audit import trace_groups, svg_parts, values, replace_command, backend_retract
from tools.splice_event_budget_audit import describe_events
from tools.splice_joint_event_audit import selected_indices
from tools.splice_pre_gap_fit_audit import observe
from tools.splice_resampling_audit import length_data
from tools.splice_tangent_oracle_audit import tangent_choice, label_metrics, physical_arc, endpoint_tangents
from tools.splice_raster_oracle_audit import sha, rgb, ORDER
from tools.splice_raster_sampling_audit import SCALES, PHASES, sampling_svg, integrate_cells, comparisons, PROTOCOL
from tools.splice_raster_stability_audit import mse, rankings
from tools.splice_pair_algebra_audit import baseline_hashes

ROOT = Path('outputs/backend-investigation')
OUT = ROOT/'development-out-of-sample'
FAMILIES = ('junction-tip-geometry','junction-tip-counterexamples','junction-tip-stress','junction-tip-regressions')
NODE = 'C:/Program Files/nodejs/node.exe'
WASM = ROOT/'target-junction-representation-final/wasm32-wasip1/release/chromapath-backend-probe.wasm'
OBSERVER = ROOT/'target-fit-terms/debug/chromapath-fit-terms-probe.exe'


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=True), encoding='utf-8')


def freeze(path, data):
    if path.exists():
        assert json.loads(path.read_text()) == data, f'Frozen definition changed: {path}'
    else:
        save(path, data)


def protected_digest():
    hashes = {str(p):sha(p) for family in FAMILIES for p in (ROOT/family).rglob('*') if p.is_file()}
    return dict(files=len(hashes), sha256=hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest())


def check_protection():
    assert protected_digest() == json.loads((OUT/'protected-before.json').read_text())
    return dict(protected=protected_digest(), production=baseline_hashes(ROOT)['count'], new_gate_scores=0)


def definition():
    return dict(label='development-out-of-sample', not_final_gate=True,
        scenes=SCENES, sizes=list(SIZES), input_phase='No phase transformation; new authored scenes',
        controlled=[dict(id=f'{s}-{w}',scene=s,width=w,height=w*3//4) for s in SCENES for w in SIZES],
        real=[dict(id=n,source=p,source_sha256=sha(p),max_dimension=256,
                   licence='Local system asset; not licensed here for redistribution') for n,p in REAL_SOURCES if Path(p).exists()],
        segment_selection='Before fits/scores: longest physical noncollinear eligible 3..100 point segment, >=3 peaks_contact retained points; tie by contour/segment index. One segment per input. No retry after fit failure.',
        candidate_concepts=list(ORDER), sampling=PROTOCOL,
        scope='One predeclared subarc intervention in full painter context, not simultaneous optimisation of all subarcs',
        source_sha256={str(p):sha(p) for p in (Path(__file__),Path('tools/development_oos_fixtures.py'))},
        geometry_provenance='Original 240x180 authored paths. No protected fixture body/contour/phase/transform reused; same diagnostic palette only.',
        real_validation='No ideal vector truth; raster proxy only, not proof of ideal topology or subpixel geometry')


def corpus():
    OUT.mkdir(parents=True, exist_ok=True)
    freeze(OUT/'protected-before.json', protected_digest())
    if (OUT/'corpus-frozen.json').exists():
        verify_corpus();print('Previously frozen corpus verified; no regeneration');return
    current=definition()
    if (OUT/'preregistration.json').exists():
        original=json.loads((OUT/'preregistration.json').read_text())
        for k in ('controlled','real','sizes','segment_selection','candidate_concepts','sampling'):
            assert original[k]==current[k],k
        assert {k:v['body'] for k,v in original['scenes'].items()}=={k:v['body'] for k,v in SCENES.items()}
    else:freeze(OUT/'preregistration.json',current)
    # Reference-only validation found occlusion splits a blue sliver and
    # creates scale-dependent antialias components. Do not invent a known
    # raster topology or alter the scene to make it pass. No scores yet.
    freeze(OUT/'preregistration-validated.json',current)
    jobs=[]
    for row in definition()['controlled']:
        d=OUT/row['id'];d.mkdir(exist_ok=True)
        text=reference_svg(row['scene'],row['width']);p=d/'reference.svg'
        if p.exists(): assert p.read_text()==text
        else:p.write_text(text,encoding='utf-8')
        for s in (1,4,8):
            png=d/f'reference-{s}x.png'
            if not png.exists():jobs.append(dict(input=str(p.resolve()),output=str(png.resolve()),scale=s))
    renderer=render(NODE,OUT,'references',jobs) if jobs else None
    rows=[]
    for row in definition()['controlled']+definition()['real']:
        d=OUT/row['id'];d.mkdir(exist_ok=True)
        if 'scene' in row:source=d/'reference-1x.png'
        else:
            source=d/'input.png'
            with Image.open(row['source']) as im:
                im=im.convert('RGB');im.thumbnail((256,256),Image.Resampling.LANCZOS);im.save(source)
        prep=preprocess_colors(source,d/'prepared.png');im=preprocess_image(d/'prepared.png')
        (d/'input.rgba').write_bytes(im.tobytes())
        assert np.asarray(Image.open(d/'prepared.png').convert('RGBA')).tobytes()==im.tobytes()
        top=None
        if 'scene' in row:
            expected=SCENES[row['scene']]['topology'];top={}
            for s in (1,4,8):
                t=topology(palette_labels(rgb(d/f'reference-{s}x.png'),PALETTE));top[str(s)]=t
                measured=tuple(t[c][k] for c in ('1','2') for k in ('components','holes'))
                if expected is not None:assert measured==tuple(expected),(row['id'],s,measured,expected)
        rows.append(dict(**row,directory=str(d),size=list(im.size),preprocessing=prep,
            prepared_sha256=sha(d/'prepared.png'),rgba_sha256=sha(d/'input.rgba'),
            reference_sha256=sha(d/'reference.svg') if 'scene' in row else None,reference_topology=top))
    protected_inputs={sha(p) for f in FAMILIES for p in (ROOT/f).rglob('input.rgba')}
    protected_prepared={sha(p) for f in FAMILIES for p in (ROOT/f).rglob('prepared.png')}
    assert all(r['rgba_sha256'] not in protected_inputs and r['prepared_sha256'] not in protected_prepared for r in rows)
    assert len({r['rgba_sha256'] for r in rows})==len(rows)
    # All artifacts in this manifest are generated and validated before fits/scores.
    artifact_hashes={str(p):sha(p) for r in rows for p in Path(r['directory']).iterdir() if p.is_file()}
    result=dict(label='development-out-of-sample',cases=rows,renderer=renderer,
        preregistration_sha256=sha(OUT/'preregistration.json'),artifacts=artifact_hashes,
        input_duplicate_count=0,known_controlled_topology_verified=True,
        topology_uncertain_scenes=['occluded-comb'],
        reference_validation_note='Occluded comb has visible blue sliver and antialias fragments; initial one-component expectation was wrong, not a candidate regression. Geometry and parameters unchanged.',
        no_fits_or_scores_yet=True,protection=check_protection())
    freeze(OUT/'corpus-frozen.json',result)
    print('CORPUS FROZEN',len(rows),'inputs, topology and hashes verified',flush=True)


def verify_corpus():
    data=json.loads((OUT/'corpus-frozen.json').read_text())
    assert sha(OUT/'preregistration.json')==data['preregistration_sha256']
    for p,h in data['artifacts'].items():assert sha(p)==h,p
    check_protection()
    return data


def mapped_trace(stem):
    """Account for un-emitted two-point and untraced degenerate contours.

    These are existing backend emission decisions, not selected candidates.
    Keep original group indexes for cross-contour contact detection.
    """
    groups=trace_groups(stem.with_suffix('.jsonl'))
    paths,parts=svg_parts(stem.with_suffix('.svg').read_text())
    mapping={};pi=0
    for gi,g in enumerate(groups):
        if not g['fits'] and len(g['polygon']['points'])==2:continue
        assert pi<len(parts)
        if g['fits']:assert len(g['fits'])==len(parts[pi][2]),(gi,pi)
        else:assert len(g['polygon']['points'])==3 and len(parts[pi][2])==1
        mapping[gi]=pi;pi+=1
    assert pi==len(parts)
    return groups,paths,parts,mapping


def trace():
    data=verify_corpus();records=[]
    for row in data['cases']:
        d=Path(row['directory']);stem=d/'backend'
        if not stem.with_suffix('.svg').exists():
            probe(NODE,WASM,d/'input.rgba',row['size'],row['preprocessing']['filter_speckle'],stem,
                patch='local-guard-contact-tip',watch=0,fit_trace=True,contour_guard='hole-run-relative',
                curve_anchor=True,fit_variant='curvature-back',fit_representation='forward:zero')
        source=stem.with_suffix('.svg').read_text();groups,paths,parts,mapping=mapped_trace(stem)
        contours=[np.asarray(g['polygon']['points']) for g in groups];eligible=[]
        for gi,g in enumerate(groups):
            if not g['fits']:continue
            for si,fit in enumerate(g['fits']):
                points=geometric_vertices(np.asarray(fit['points']))
                if not 3<=len(points)<=100:continue
                events=describe_events(points,contours,gi)
                indices=sorted(set([0,len(points)-1,*selected_indices(events,'peaks_contact')]))
                if len(indices)<3:continue
                arc,_=length_data(points)
                eligible.append(dict(contour=gi,part=mapping[gi],segment=si,points=points.tolist(),indices=indices,length=float(arc[-1])))
        eligible.sort(key=lambda x:(-x['length'],x['contour'],x['segment']))
        records.append(dict(id=row['id'],source_sha256=sha(stem.with_suffix('.svg')),
            trace_sha256=sha(stem.with_suffix('.jsonl')),eligible_count=len(eligible),
            selected=eligible[0] if eligible else None))
        print('REGISTERED',row['id'],'eligible',len(eligible),flush=True)
    freeze(OUT/'subarcs-frozen.json',dict(preregistration_sha256=sha(OUT/'preregistration.json'),
        wasm_sha256=sha(WASM),observer_sha256=sha(OBSERVER),cases=records,oracle_scores_calculated=False))


def representation_check(points, reduced, native, original):
    # Physical tangent-origin check, not a rerun of native splice decisions.
    checks=[];arc,_=length_data(points)
    witnesses=np.column_stack([np.interp(arc[-1]*np.array([1/3,2/3]),arc,points[:,k]) for k in (0,1)])
    for shift in (0,1,len(points)//2):
        for reverse in (False,True):
            seq=np.roll(points,-shift,axis=0)
            if reverse:seq=seq[::-1]
            start,end=points[[-1,0]] if reverse else points[[0,-1]]
            physical=physical_arc(seq,start,end,witnesses)
            np.testing.assert_allclose(physical,points[::-1] if reverse else points,atol=1e-9,rtol=0)
            t=endpoint_tangents(physical)
            np.testing.assert_allclose(t,original['tangents'][::-1] if reverse else original['tangents'],atol=1e-9,rtol=0)
            checks.append(dict(shift=shift,reversed=reverse,physical_arc_equal=True))
    return checks


def candidates(row, registered):
    d=Path(row['directory']);frozen=d/'candidate-fit.json'
    if frozen.exists():return json.loads(frozen.read_text())
    sel=registered['selected']
    if sel is None:
        result=dict(id=row['id'],status='not_assessable',reason='No eligible segment under predeclared single-cubic protocol')
        save(frozen,result);return result
    points=np.asarray(sel['points']);reduced=points[sel['indices']]
    base=observe(OBSERVER,{'old':(points,None,None),'normal':(reduced,None,None)})
    queries={n:(reduced,tangent_choice(base['old']['tangents'],base['normal']['tangents'],n),base['normal']['t']) for n in ORDER[1:]}
    observations={'normal':base['normal'],**observe(OBSERVER,queries)}
    if any(o['would_split_after_initial'] for o in [base['old'],*observations.values()]):
        result=dict(id=row['id'],status='not_assessable',reason='Existing helper requires recursive/reparameterized fit; no new candidate concept introduced',observations=observations)
        save(frozen,result);return result
    source=(d/'backend.svg').read_text();groups,paths,parts,mapping=mapped_trace(d/'backend')
    part=parts[sel['part']];fit=groups[sel['contour']]['fits'][sel['segment']]
    np.testing.assert_allclose(base['old']['initial_controls'],fit['raw_controls'],atol=1e-5,rtol=0)
    offset=values(part[2][sel['segment']].group())[:2]-np.asarray(fit['controls'])[1]
    emitted={n:backend_retract(o['initial_controls']) for n,o in observations.items()}
    groups_alias={};sources={}
    for n in ORDER:
        raw=replace_command(source,paths,part,sel['segment'],emitted[n],offset)
        final=simplify_svg_colors(raw)[0]
        # Controls and full composed SVG must both be exactly equal to alias.
        representative=next((k for k in sources if final==sources[k] and np.array_equal(emitted[n],emitted[k])),n)
        groups_alias[n]=representative
        if representative==n:
            sources[n]=final;(d/f'{n}.svg').write_text(final,encoding='utf-8')
    reps=representation_check(points,reduced,base['normal'],base['old'])
    # Direct reversal queries check controls, not only the number of samples.
    reversed_jobs={n:(reduced[::-1],np.asarray(o['tangents'])[::-1],1-np.asarray(o['t'])[::-1]) for n,o in observations.items()}
    reverse=observe(OBSERVER,reversed_jobs)
    max_delta=max(float(np.max(abs(np.asarray(reverse[n]['initial_controls'])[::-1]-observations[n]['initial_controls']))) for n in ORDER)
    result=dict(id=row['id'],status='assessable',selected=sel,observations=observations,
        emitted_controls={n:c.tolist() for n,c in emitted.items()},aliases=groups_alias,
        candidates=list(sources),representation_checks=reps,reversed_control_delta_px=max_delta,
        source_sha256=sha(d/'backend.svg'),candidate_sha256={n:sha(d/f'{n}.svg') for n in sources})
    save(frozen,result);return result


def evaluate():
    data=verify_corpus();registered=json.loads((OUT/'subarcs-frozen.json').read_text());reg={r['id']:r for r in registered['cases']}
    results=[]
    for row in data['cases']:
        d=Path(row['directory']);target=d/'oracle-report.json'
        if target.exists():results.append(json.loads(target.read_text()));continue
        fit=candidates(row,reg[row['id']])
        if fit['status']!='assessable':results.append(fit);continue
        jobs=[];catalog={}
        for n in fit['candidates']:
            catalog[n]={}
            for s in SCALES:
                for phase,pad in [*( (p,1) for p in PHASES),((.5,.5),3)]:
                    tag=f'{s}-{phase[0]}-{phase[1]}-{pad}';p=d/f'{n}-grid-{tag}.svg';png=p.with_suffix('.png')
                    p.write_text(sampling_svg((d/f'{n}.svg').read_text(),s,phase,pad),encoding='utf-8')
                    catalog[n][tag]=png
                    if not png.exists():jobs.append(dict(input=str(p.resolve()),output=str(png.resolve()),scale=s))
            for s in (4,8):
                png=d/f'{n}-{s}x.png'
                if not png.exists():jobs.append(dict(input=str((d/f'{n}.svg').resolve()),output=str(png.resolve()),scale=s))
        render(NODE,d,'candidates',jobs)
        prepared=rgb(d/'prepared.png');h,w=prepared.shape[:2];reals=[]
        for s in SCALES:
            for phase,pad in [*((p,1) for p in PHASES),((.5,.5),3)]:
                scores={n:mse(prepared,integrate_cells(rgb(catalog[n][f'{s}-{phase[0]}-{phase[1]}-{pad}']),s,w,h,phase,pad)) for n in catalog}
                reals.append(dict(scale=s,phase=list(phase),padding=pad,scores=scores,ranking=rankings(scores)))
        comp=comparisons(reals,list(catalog));winner=comp['paired_dominant_candidate'] or 'normal'
        independent={}
        for s in (4,8):
            if 'scene' in row:reference=palette_labels(rgb(d/f'reference-{s}x.png'),PALETTE)
            else:reference=None
            records={}
            for n in catalog:
                im=rgb(d/f'{n}-{s}x.png')
                if reference is not None:
                    labels=palette_labels(im,PALETTE)
                    records[n]=dict(geometry=geometry_metrics(reference,labels,s),full=label_metrics(reference,labels,s))
                else:
                    # Independent real proxy: per-native-pixel maximum-channel error
                    # area at existing tolerance 8, not an ideal vector boundary.
                    from tools.splice_raster_stability_audit import block_mean
                    integrated=block_mean(im,s);delta=np.max(abs(integrated-prepared),axis=2)
                    records[n]=dict(raster_proxy_incorrect_native_area_px2=float(np.count_nonzero(delta>8)),
                        vector_ground_truth_available=False)
            metric='mismatch_area_px' if reference is not None else 'raster_proxy_incorrect_native_area_px2'
            areas={n:r['geometry'][metric] if reference is not None else r[metric] for n,r in records.items()}
            independent[str(s)]=dict(records=records,areas=areas,best_available=min(areas.values()),
                regret=areas[winner]-min(areas.values()),winner_minus_normal=areas[winner]-areas['normal'])
        pairs={}
        for a in catalog:
            for b in catalog:
                if list(catalog).index(b)<=list(catalog).index(a):continue
                delta=[r['scores'][a]-r['scores'][b] for r in reals];sign=np.sign(delta).astype(int).tolist()
                pairs[f'{a} minus {b}']=dict(delta=delta,signs=sign,min=min(delta),max=max(delta),
                    zeros=sign.count(0),positive=sign.count(1),negative=sign.count(-1),
                    adjacent_nonzero_sign_changes=sum(x!=y for x,y in zip([x for x in sign if x],[x for x in sign if x][1:])))
        result=dict(id=row['id'],status='assessable',kind='controlled' if 'scene' in row else 'local-real',
            aliases=fit['aliases'],realizations=reals,comparisons=comp,pairs=pairs,
            winner=winner,fallback=comp['paired_dominant_candidate'] is None,independent=independent,
            representation_checks=fit['representation_checks'],reversed_control_delta_px=fit['reversed_control_delta_px'])
        save(target,result);results.append(result)
        print('ORACLE',row['id'],winner,'regret4/8',[independent[str(s)]['regret'] for s in (4,8)],flush=True)
    save(OUT/'oracle-report.json',dict(label='development-out-of-sample',cases=results,
        frozen_corpus_sha256=sha(OUT/'corpus-frozen.json'),frozen_subarcs_sha256=sha(OUT/'subarcs-frozen.json'),
        protocol=PROTOCOL,protection=check_protection(),no_candidate_tuning=True))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=('corpus','trace','evaluate','check'))
    args=p.parse_args()
    if args.stage=='corpus':corpus()
    elif args.stage=='trace':trace()
    elif args.stage=='evaluate':evaluate()
    else:print(json.dumps(check_protection()))
