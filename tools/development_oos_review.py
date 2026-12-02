"""Independent review of the frozen OOS results; never changes a candidate.

Real-image label/boundary/contact/topology measures are explicitly raster
proxies in a fixed emitted palette, not unknown ideal vector ground truth.
"""
import json
import argparse
from pathlib import Path
import xml.etree.ElementTree as ET
import cv2
import numpy as np
from tools.development_oos_audit import (OUT, NODE, ORDER, save, verify_corpus, check_protection,
    mapped_trace, physical_arc, geometric_vertices, endpoint_tangents, length_data,
    backend_retract, replace_command, rgb, sha, render, sampling_svg, integrate_cells, mse, rankings)
from tools.geometry_metrics import mask_metrics
from tools.splice_composite_context_audit import values


def nearest_colors(image, palette):
    colors=np.asarray(palette,dtype=np.float64);flat=np.asarray(image,dtype=np.float64).reshape(-1,3)
    out=np.empty(len(flat),dtype=np.int32)
    for i in range(0,len(flat),16384):
        x=flat[i:i+16384]
        distances=(x*x).sum(axis=1)[:,None]+(colors*colors).sum(axis=1)[None,:]-2*x@colors.T
        out[i:i+16384]=distances.argmin(axis=1)
    return out.reshape(image.shape[:2])


def mask_topology(mask):
    mask=np.asarray(mask,dtype=np.uint8)
    contours,h=cv2.findContours(mask,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
    return dict(components4=cv2.connectedComponents(mask,connectivity=4)[0]-1,
                components8=cv2.connectedComponents(mask,connectivity=8)[0]-1,
                holes=0 if h is None else int(np.count_nonzero(h[0,:,3]>=0)))


def contacts(labels, target, scale):
    counts={}
    for a,b in ((labels[:,:-1],labels[:,1:]),(labels[:-1],labels[1:])):
        others=np.concatenate([b[(a==target)&(b!=target)],a[(b==target)&(a!=target)]])
        keys,n=np.unique(others,return_counts=True)
        for k,v in zip(keys,n):counts[str(int(k))]=counts.get(str(int(k)),0)+int(v)/scale
    return counts


def real_validation(row, fit, result):
    d=Path(row['directory']);groups,paths,parts,mapping=mapped_trace(d/'backend')
    selected_path=parts[fit['selected']['part']][0]
    elements=[p for p in ET.fromstring((d/'normal.svg').read_text()) if p.tag.endswith('path')]
    fill=elements[selected_path].get('fill')
    fills=sorted({p.get('fill') for p in elements})
    assert all(c.startswith('#') and len(c)==7 for c in fills)
    palette=[tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in fills];target=fills.index(fill)
    native=nearest_colors(rgb(d/'prepared.png'),palette);validations={}
    for s in (4,8):
        reference=np.repeat(np.repeat(native,s,axis=0),s,axis=1);records={}
        for n in fit['candidates']:
            actual=nearest_colors(rgb(d/f'{n}-{s}x.png'),palette)
            records[n]=dict(mismatch_area_px2=float(np.count_nonzero(reference!=actual)/s**2),
                target_missing_px2=float(np.count_nonzero((reference==target)&(actual!=target))/s**2),
                target_added_px2=float(np.count_nonzero((reference!=target)&(actual==target))/s**2),
                target_boundary=mask_metrics(reference==target,actual==target,s),
                target_topology=mask_topology(actual==target),target_contact=contacts(actual,target,s),
                reference_topology=mask_topology(reference==target),reference_contact=contacts(reference,target,s))
        pick=result['winner'];areas={n:r['mismatch_area_px2'] for n,r in records.items()}
        validations[str(s)]=dict(records=records,areas=areas,regret=areas[pick]-min(areas.values()),
            winner_minus_normal=areas[pick]-areas['normal'])
    return dict(method='Fixed normal emitted palette; nearest RGB class of native prepared; native labels repeated only for independent 4/8x proxy. No vector truth assumed.',
        fixed_palette=fills,target_fill=fill,scales=validations)


def representation_review(row, fit, result):
    """Real contour reindexing and direction check; small reversed render audit."""
    d=Path(row['directory']);g,paths,parts,mapping=mapped_trace(d/'backend')
    sel=fit['selected'];segments=g[sel['contour']]['fits']
    for i,f in enumerate(segments):
        np.testing.assert_array_equal(f['points'][-1],segments[(i+1)%len(segments)]['points'][0])
    cycle=np.vstack([np.asarray(f['points'])[:-1] for f in segments]);points=np.asarray(sel['points'])
    arc,_=length_data(points);witness=np.column_stack([np.interp(arc[-1]*np.array([1/3,2/3]),arc,points[:,k]) for k in (0,1)])
    checks=[]
    for shift in (0,1,len(cycle)//2):
        for reverse in (False,True):
            seq=np.roll(cycle,-shift,axis=0)
            if reverse:seq=seq[::-1]
            start,end=points[[-1,0]] if reverse else points[[0,-1]]
            physical=physical_arc(seq,start,end,witness)
            if reverse:physical=physical[::-1]
            assert np.array_equal(physical,points)
            checks.append(dict(shift=shift,reversed=reverse,physical_points_bit_exact=True))
    source=(d/'backend.svg').read_text();part=parts[sel['part']]
    offset=values(part[2][sel['segment']].group())[:2]-np.asarray(segments[sel['segment']]['controls'])[1]
    reduced=points[sel['indices']]
    from tools.splice_pre_gap_fit_audit import observe
    observations=fit['observations']
    reverse=observe(Path('outputs/backend-investigation/target-fit-terms/debug/chromapath-fit-terms-probe.exe'),
        {n:(reduced[::-1],np.asarray(observations[n]['tangents'])[::-1],1-np.asarray(observations[n]['t'])[::-1]) for n in fit['candidates']})
    from src.svg_postprocess import simplify_svg_colors
    jobs=[];catalog={}
    for n,o in reverse.items():
        controls=backend_retract(np.asarray(o['initial_controls'])[::-1])
        final=simplify_svg_colors(replace_command(source,paths,part,sel['segment'],controls,offset))[0]
        for s,phase in ((2,(.5,.5)),(8,(0.,0.))):
            p=d/f'reversal-{n}-{s}.svg';png=p.with_suffix('.png')
            p.write_text(sampling_svg(final,s,phase),encoding='utf-8');catalog[(n,s)]=png
            if not png.exists():jobs.append(dict(input=str(p.resolve()),output=str(png.resolve()),scale=s))
    if jobs:render(NODE,d,'reversal',jobs)
    tests=[];prepared=rgb(d/'prepared.png');h,w=prepared.shape[:2]
    for s,phase in ((2,(.5,.5)),(8,(0.,0.))):
        scores={};same={}
        for n in fit['candidates']:
            native=d/f'{n}-grid-{s}-{phase[0]}-{phase[1]}-1.png'
            same[n]=bool(np.array_equal(rgb(native),rgb(catalog[(n,s)])))
            scores[n]=mse(prepared,integrate_cells(rgb(catalog[(n,s)]),s,w,h,phase))
        prior=next(r for r in result['realizations'] if r['scale']==s and r['phase']==list(phase) and r['padding']==1)
        tests.append(dict(scale=s,phase=list(phase),render_equal=same,
            ranking_equal=rankings(scores)==prior['ranking'],scores=scores))
    return dict(actual_closed_contour_checks=checks,reversed_controls_delta_px=result['reversed_control_delta_px'],
        reversed_render_checks=tests,all_renders_exact=all(all(t['render_equal'].values()) for t in tests),
        scope='Physical subarc/end tangents only. Native splice reselection is deliberately not invoked.')


def run():
    corpus=verify_corpus();report=json.loads((OUT/'oracle-report.json').read_text());cases=[]
    metadata={c['id']:c for c in corpus['cases']}
    for result in report['cases']:
        if result['status']!='assessable':cases.append(result);continue
        row=metadata[result['id']];fit=json.loads((Path(row['directory'])/'candidate-fit.json').read_text())
        record=dict(id=row['id'],winner=result['winner'],fallback=result['fallback'],
            candidates=len(fit['candidates']),kind=result['kind'],
            representation=representation_review(row,fit,result),independent=result['independent'])
        if result['kind']=='local-real':record['real_raster_proxy']=real_validation(row,fit,result)
        cases.append(record);print('REVIEWED',row['id'],flush=True)
    save(OUT/'independent-review.json',dict(cases=cases,protection=check_protection(),
        no_candidate_adjustments=True,corpus_sha256=sha(OUT/'corpus-frozen.json')))


def visible_fill_diagnostic(case_id):
    """Distinguish palette-class fragments from the actual painter fill mask."""
    verify_corpus();d=OUT/case_id;fit=json.loads((d/'candidate-fit.json').read_text())
    report=json.loads((d/'oracle-report.json').read_text())
    review=json.loads((OUT/'independent-review.json').read_text())
    row=next(r for r in review['cases'] if r['id']==case_id)
    target=row['real_raster_proxy']['target_fill'];jobs=[];files={}
    for n in fit['candidates']:
        root=ET.fromstring((d/f'{n}.svg').read_text())
        for element in root:
            if element.tag.endswith('path'):
                element.set('fill','#000000' if element.get('fill')==target else '#FFFFFF')
        p=d/f'{n}-visible-fill-mask.svg';p.write_text(ET.tostring(root,encoding='unicode'),encoding='utf-8')
        for s in (4,8):
            png=d/f'{n}-visible-fill-mask-{s}x.png';files[(n,s)]=png
            if not png.exists():jobs.append(dict(input=str(p.resolve()),output=str(png.resolve()),scale=s))
    if jobs:render(NODE,d,'visible-fill-diagnostic',jobs)
    results={}
    for s in (4,8):
        masks={n:rgb(files[(n,s)]).mean(axis=2)<127.5 for n in fit['candidates']}
        normal=masks['normal'];results[str(s)]={}
        for n,m in masks.items():
            results[str(s)][n]=dict(topology=mask_topology(m),
                added_against_normal_px2=float(np.count_nonzero(m&~normal)/s**2),
                lost_against_normal_px2=float(np.count_nonzero(normal&~m)/s**2))
    save(d/'visible-fill-diagnostic.json',dict(id=case_id,target_fill=target,scales=results,
        method='Diagnostic recolouring: same target-colour paths black, every other path white; painter order/geometry intact. Half coverage raster mask, not a vector topology certificate.',
        candidate_modified=False,protection=check_protection()))
    print(json.dumps(results,indent=2))


def summarize():
    """Descriptive review criteria, not a score or a production selection rule."""
    verify_corpus();report=json.loads((OUT/'oracle-report.json').read_text())
    review=json.loads((OUT/'independent-review.json').read_text());by_id={c['id']:c for c in review['cases']}
    cases=[]
    for c in report['cases']:
        r=by_id[c['id']]
        primary=c['independent'] if c['kind']=='controlled' else r['real_raster_proxy']['scales']
        regrets={s:x['regret'] for s,x in primary.items()}
        cases.append(dict(id=c['id'],kind=c['kind'],winner=c['winner'],fallback=c['fallback'],
            distinct_candidates=len(set(c['aliases'].values())),primary_independent_regret=regrets,
            primary_area_compatible=all(v==0 for v in regrets.values()),
            secondary_real_proxy_regret={s:x['regret'] for s,x in c['independent'].items()} if c['kind']=='local-real' else None,
            physical_representation_renders_exact=r['representation']['all_renders_exact']))
    result=dict(label='development-out-of-sample',decision='B - partially generalizes; do not freeze for final gate yet',
        controlled_area_compatible=sum(c['kind']=='controlled' and c['primary_area_compatible'] for c in cases),
        controlled_area_counterexamples=sum(c['kind']=='controlled' and not c['primary_area_compatible'] for c in cases),
        real_primary_proxy_compatible=sum(c['kind']=='local-real' and c['primary_area_compatible'] for c in cases),
        real_primary_proxy_counterexamples=sum(c['kind']=='local-real' and not c['primary_area_compatible'] for c in cases),
        distinct_candidates=sum(c['distinct_candidates'] for c in cases),
        stable_preferences=sum(not c['fallback'] for c in cases),
        exact_alias_controls=sum(c['distinct_candidates']==1 for c in cases),
        fallback_with_distinct_geometry=sum(c['fallback'] and c['distinct_candidates']>1 for c in cases),
        cases=cases,no_candidate_tuning=True,no_production_policy=True,
        next='Only diagnose why a stable RGB gain in a soft multi-colour composite increases independently classified colour area. No threshold or policy change authorised.',
        topology_limit='Real raster-proxy fragmentation is not a proved vector disconnection; visible-fill topology changes sign with 4x/8x.',
        protection=check_protection())
    save(OUT/'decision.json',result)
    lines=['# development-out-of-sample — fixed paired oracle','',
        'B: no final gate yet. Real measures are raster proxies, not ideal vector truth.','',
        '| Input | Unique candidates | Stable / fallback | Pick | Independent area regret 4x / 8x |',
        '| --- | ---: | --- | --- | ---: |']
    for c in cases:
        regret=c['primary_independent_regret']
        lines.append(f"| {c['id']} | {c['distinct_candidates']} | {'fallback' if c['fallback'] else 'stable'} | {c['winner']} | {regret['4']} / {regret['8']} |")
    (OUT/'tables.md').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='cases'},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--contact-case');p.add_argument('--summary',action='store_true');args=p.parse_args()
    if args.summary:summarize()
    elif args.contact_case:visible_fill_diagnostic(args.contact_case)
    else:run()
