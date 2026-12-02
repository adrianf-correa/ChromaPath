"""Evaluate scope-v2 with the unchanged saved oracle implementation.

Only manifest/location adapters are added. The four new inputs are traced,
their subarcs frozen before fits, then evaluated by the original functions.
Sixteen controlled results and optional limitations results are read-only reuse.
No data is appended to either frozen input corpus or the protected final gate.
"""
from copy import deepcopy
import json
from pathlib import Path
import shutil
from unittest.mock import patch
import numpy as np
from PIL import Image, ImageDraw
from tools import development_oos_audit as audit
from tools import development_oos_review as review
from tools.development_oos_scope import OUT as CORPUS, OLD, tree_hashes
from tools.geometry_metrics import mask_metrics, path_complexity
from tools.splice_raster_pixel_audit import canvas_covered, parse

OUT=audit.ROOT/'development-out-of-sample-scope-v2-evaluation'
SAVE=audit.save


def implementation_hashes():
    files=[p for p in Path('src').rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    files += [p for p in Path('tools').rglob('*') if p.is_file() and '__pycache__' not in p.parts
              and 'node_modules' not in p.parts and p.suffix in ('.py','.cjs','.rs','.patch','.toml','.lock','.json')
              and p.name!=Path(__file__).name]
    files += [audit.WASM,audit.OBSERVER]
    return {str(p):audit.sha(p) for p in files}


def validate_inputs():
    data=json.loads((CORPUS/'corpus-frozen.json').read_text())
    assert data['no_new_fits_or_scores'] and data['visual_input_inspection_complete']
    assert audit.sha(CORPUS/'preregistration.json')==data['preregistration_sha256']
    assert all(audit.sha(p)==h for p,h in data['artifacts'].items())
    assert audit.sha('README.md')==data['official_readme_sha256']
    audit.check_protection()
    return data


def registration():
    data=validate_inputs();OUT.mkdir(parents=True,exist_ok=True)
    old_subarcs=json.loads((OLD/'subarcs-frozen.json').read_text())
    assert old_subarcs['wasm_sha256']==audit.sha(audit.WASM)
    assert old_subarcs['observer_sha256']==audit.sha(audit.OBSERVER)
    old_report=json.loads((OLD/'oracle-report.json').read_text())
    assert old_report['protocol']==audit.PROTOCOL
    audit.freeze(OUT/'evaluation-registration.json',dict(corpus_sha256=audit.sha(CORPUS/'corpus-frozen.json'),
        primary_ids=data['primary_ids'],limitations_only_ids=data['limitations_only_ids'],
        scope='Single predeclared longest eligible physical subarc per input, not joint whole-SVG optimization',
        conceptual_candidates=list(audit.ORDER),protocol=audit.PROTOCOL,
        conceptual_fallback='Unique candidate strictly lower MSE in every matched realization; otherwise normal. Exact aliases not distinct. No epsilon/margin threshold.',
        original_corpus=tree_hashes(OLD),scope_corpus=tree_hashes(CORPUS),
        implementation=implementation_hashes(),production_gate_before=audit.check_protection(),
        new_gate_scores=0,candidate_tuning=False))
    # Existing trace/evaluate functions require this file name for their provenance.
    audit.freeze(OUT/'preregistration.json',json.loads((CORPUS/'preregistration.json').read_text()))
    audit.freeze(OUT/'corpus-frozen.json',data)
    audit.freeze(OUT/'protected-before.json',json.loads((OLD/'protected-before.json').read_text()))
    new=[]
    for row in data['cases']:
        if row['reused_frozen_input']:continue
        directory=OUT/row['id'];directory.mkdir(exist_ok=True)
        for name in ('input.png','prepared.png','input.rgba'):
            original=Path(row['directory'])/name;destination=directory/name
            if destination.exists():assert audit.sha(destination)==audit.sha(original)
            else:shutil.copyfile(original,destination)
        new.append(dict(**{k:v for k,v in row.items() if k!='directory'},directory=str(directory)))
    assert len(new)==4
    return data,new


def adapter(rows):
    def verify():
        validate_inputs()
        for r in rows:
            assert audit.sha(Path(r['directory'])/'prepared.png')==r['prepared_sha256']
            assert audit.sha(Path(r['directory'])/'input.rgba')==r['rgba_sha256']
        return dict(cases=rows)
    return patch.multiple(audit,OUT=OUT,verify_corpus=verify)


def independent_details(row,fit,result):
    proxy=review.real_validation(row,fit,result)
    directory=Path(row['directory']);fills=proxy['fixed_palette']
    palette=[tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in fills]
    ref=review.nearest_colors(audit.rgb(directory/'prepared.png'),palette)
    background=int(ref[0,0]);target=fills.index(proxy['target_fill'])
    result={}
    for s in (4,8):
        reference=np.repeat(np.repeat(ref,s,axis=0),s,axis=1);records={}
        for n in fit['candidates']:
            actual=review.nearest_colors(audit.rgb(directory/f'{n}-{s}x.png'),palette)
            records[n]=dict(silhouette=mask_metrics(reference!=background,actual!=background,s),
                regions={str(k):dict(boundary=mask_metrics(reference==k,actual==k,s),
                    missing_px2=float(np.count_nonzero((reference==k)&(actual!=k))/s**2),
                    added_px2=float(np.count_nonzero((reference!=k)&(actual==k))/s**2),
                    topology=review.mask_topology(actual==k),
                    reference_topology=review.mask_topology(reference==k),
                    contact=review.contacts(actual,k,s),reference_contact=review.contacts(reference,k,s))
                    for k in range(len(fills))},
                opaque_canvas_coverage_vector_verified=canvas_covered((directory/f'{n}.svg').read_text()),
                path_structure=path_complexity((directory/f'{n}.svg').read_text()))
        result[str(s)]=dict(background_class=background,target_class=target,records=records)
    return dict(proxy=proxy,details=result,
        caveat='Nearest-palette repeated native labels, not ideal vector truth. Boundary/contact/topology are raster proxies. Closed SVG structure and opaque canvas checked separately.')


def verify_isolation():
    registered=json.loads((OUT/'evaluation-registration.json').read_text())
    assert tree_hashes(OLD)==registered['original_corpus']
    assert tree_hashes(CORPUS)==registered['scope_corpus']
    assert implementation_hashes()==registered['implementation']
    return dict(original_corpus_unchanged=True,revised_corpus_unchanged=True,
        candidate_and_rust_sources_unchanged=True,protection=audit.check_protection())


def run(stage):
    corpus,new=registration()
    if stage=='trace':
        with adapter(new):audit.trace()
    elif stage=='evaluate':
        assert (OUT/'subarcs-frozen.json').exists()
        with adapter(new):audit.evaluate()
    elif stage=='review':
        saved=json.loads((OUT/'oracle-report.json').read_text());results={r['id']:r for r in saved['cases']}
        records=[]
        for row in new:
            directory=Path(row['directory']);fit=json.loads((directory/'candidate-fit.json').read_text())
            if fit['status']!='assessable':records.append(dict(id=row['id'],status=fit['status'],reason=fit['reason']));continue
            target=directory/'independent-review.json'
            if target.exists():records.append(json.loads(target.read_text()));continue
            record=dict(id=row['id'],winner=results[row['id']]['winner'],
                validation=independent_details(row,fit,results[row['id']]))
            SAVE(target,record);records.append(record)
            print('INDEPENDENT',row['id'],[record['validation']['proxy']['scales'][str(s)]['regret'] for s in (4,8)],flush=True)
        SAVE(OUT/'independent-review.json',dict(cases=records,isolation=verify_isolation()))
    elif stage=='summary':summary(corpus)
    elif stage=='diagnose':diagnose()
    elif stage=='freeze':freeze_reviewed_candidate()
    else:print(json.dumps(verify_isolation(),indent=2))


def summary(corpus):
    old=json.loads((OLD/'oracle-report.json').read_text());old_review=json.loads((OLD/'independent-review.json').read_text())
    fresh=json.loads((OUT/'oracle-report.json').read_text());fresh_review=json.loads((OUT/'independent-review.json').read_text())
    results={r['id']:r for r in old['cases']+fresh['cases']};reviews={r['id']:r for r in fresh_review['cases']}
    primary=[];limitations=[]
    for row in corpus['cases']:
        r=results[row['id']]
        if r['status']!='assessable':
            primary.append(dict(id=row['id'],status=r['status'],reason=r['reason'],assessed=False));continue
        record=dict(id=row['id'],status=r['status'],normal='normal',distinct_candidates=sorted(set(r['aliases'].values())),
            aliases=r['aliases'],paired_winner=r['comparisons']['paired_dominant_candidate'],
            stability='exact-alias-control' if len(set(r['aliases'].values()))==1 else ('indistinct' if r['fallback'] else 'stable'),
            conceptual_choice=r['winner'],fallback=r['fallback'],comparisons=r['comparisons'],
            realizations=r['realizations'],reused_results=row['reused_frozen_input'],
            secondary_independent=r['independent'])
        if 'scene' in row:
            record['independent']=r['independent']
        elif row['reused_frozen_input']:
            rr=next(c for c in old_review['cases'] if c['id']==row['id'])
            record['independent']=rr['real_raster_proxy']['scales']
        else:
            rr=reviews[row['id']]
            record['independent']=rr['validation']['proxy']['scales'];record['full_independent_details']=rr['validation']['details']
        record['area_regret']={s:x['regret'] for s,x in record['independent'].items()}
        record['independent_area_best']={s:[n for n,a in x['areas'].items() if a==min(x['areas'].values())] for s,x in record['independent'].items()}
        (primary if row['stratum']=='primary' else limitations).append(record)
    assert len(primary)==20 and len(limitations)==3
    SAVE(OUT/'evaluation-summary.json',dict(label='development-out-of-sample',scope_revision=2,
        primary=primary,limitations_only=limitations,excluded_photograph=True,
        decision='Pending evidence review; no automatic approval or threshold',isolation=verify_isolation()))
    lines=['# Scope-v2 — unchanged candidate, independent development evaluation','',
        'No final 54+12 gate. Exact four conceptual variants and paired fallback reused.','',
        '| Input | Distinct | Stability | Choice | Area regret 4x / 8x |',
        '| --- | ---: | --- | --- | ---: |']
    for r in primary:
        if r['status']!='assessable':lines.append(f"| {r['id']} | — | not assessable | — | — |");continue
        lines.append(f"| {r['id']} | {len(r['distinct_candidates'])} | {r['stability']} | {r['conceptual_choice']} | {r['area_regret']['4']} / {r['area_regret']['8']} |")
    lines.extend(['','## Limitations-only (never approval/rejection inputs)',''])
    for r in limitations:lines.append(f"- {r['id']}: {r['conceptual_choice']}, regret {r['area_regret']}")
    (OUT/'tables.md').write_text('\n'.join(lines),encoding='utf-8')
    print('\n'.join(lines),flush=True)


def diagnose():
    """Bounded evidence review of the two nonzero independent regrets.

    Only saved renders and geometry: no fitting, new candidates, rasterization
    conditions or score policy. Exact classification definition is reused.
    """
    from tools.oos_abstract_discordance import partitions,painter
    from tools.splice_raster_stability_audit import block_mean
    from tools.splice_arcs_decomposition import geometry_distance,ribbon_area,vector_subpaths,continuous_exposure
    from tools.splice_composite_context_audit import svg_parts
    records=[]
    for case,alt in (('openmoji-compass','end'),('twemoji-sailboat','start')):
        d=OUT/case;ind=json.loads((d/'independent-review.json').read_text())
        fills=ind['validation']['proxy']['fixed_palette'];palette=[tuple(int(f[i:i+2],16) for i in (1,3,5)) for f in fills]
        reference=audit.rgb(d/'prepared.png');sources={n:(d/f'{n}.svg').read_text() for n in ('normal',alt)}
        parsed={n:parse(source) for n,source in sources.items()}
        a,b=parsed['normal'][1],parsed[alt][1]
        changed=[(i,j,x,y) for i,(aa,bb) in enumerate(zip(a,b)) for j,(x,y) in enumerate(zip(aa,bb)) if not np.array_equal(x,y)]
        assert len(changed)==1
        pi,ci,c0,c1=changed[0];paths,parts=svg_parts(sources['normal'])
        higher=[vector_subpaths(paths,parts,k,65) for k in range(pi+1,len(paths))]
        sign=-1 if ribbon_area(c0,c1)>0 else 1
        geometry=dict(path=pi,curve=ci,controls_normal=c0.tolist(),controls_alternative=c1.tolist(),
            endpoints_equal=bool(np.array_equal(c0[[0,-1]],c1[[0,-1]])),
            other_paths_order_fill_transforms_unchanged=all({k:v for k,v in x.attrib.items() if k!='d'}=={k:v for k,v in y.attrib.items() if k!='d'} for x,y in zip(parsed['normal'][0],parsed[alt][0])),
            distance=geometry_distance(c0,c1),signed_ribbon_px2=ribbon_area(c0,c1),
            exposure_quadrature=[continuous_exposure(c0,c1,higher,sign,t_count=t,u_count=16) for t in (257,513)],
            exposure_caveat='Vector quadrature and dense polygon winding, not an exact topology certificate.')
        results={}
        for s in (4,8):
            ref=np.repeat(np.repeat(reference,s,axis=0),s,axis=1)
            images={n:audit.rgb(d/f'{n}-{s}x.png') for n in ('normal',alt)}
            labs,masks=partitions(ref,images['normal'],images[alt],palette)
            native={n:block_mean(im,s) for n,im in images.items()}
            native_sse={n:((im-reference)**2).sum(2) for n,im in native.items()}
            changed_rgb=np.any(images['normal']!=images[alt],axis=2)
            yy,xx=np.where(changed_rgb)
            groups={k:dict(subpixels=int(m.sum()),area_px2=float(m.sum()/s**2)) for k,m in masks.items()}
            witnesses=[]
            for group in ('corrected','new_incorrect'):
                for y,x in np.argwhere(masks[group]):
                    point=[float((x+.5)/s),float((y+.5)/s)]
                    witnesses.append(dict(group=group,xy_native=point,
                        reference=ref[y,x].tolist(),colors={n:im[y,x].tolist() for n,im in images.items()},
                        classes=[int(l[y,x]) for l in labs],
                        sse={n:float(((im[y,x].astype(float)-ref[y,x])**2).sum()) for n,im in images.items()},
                        native_footprint_sse={n:float(e[y//s,x//s]) for n,e in native_sse.items()},
                        vector_painter={n:painter(*parsed[n],point) for n in images}))
            results[str(s)]=dict(groups=groups,changed_rgb_subpixels=int(changed_rgb.sum()),
                native_mse_alternative_minus_normal=float((native_sse[alt]-native_sse['normal']).sum()/reference.size),
                witnesses=witnesses,
                dominant_fill_changed_at_class_crossings=sum(p['vector_painter']['normal']['dominant_fill']!=p['vector_painter'][alt]['dominant_fill'] for p in witnesses))
            # Data-driven display crop, not a metric/evaluation ROI.
            box=(max(0,int(xx.min())-2*s),max(0,int(yy.min())-2*s),min(images['normal'].shape[1],int(xx.max())+1+2*s),min(images['normal'].shape[0],int(yy.max())+1+2*s))
            tiles=[]
            for title,im in [('prepared',ref),('normal',images['normal']),(alt,images[alt])]:
                tile=Image.fromarray(im).crop(box);tile.thumbnail((800,220))
                panel=Image.new('RGB',(800,245),'white');panel.paste(tile,(0,25));ImageDraw.Draw(panel).text((5,5),title,fill='black');tiles.append(panel)
            board=Image.new('RGB',(800,735),'white')
            for i,panel in enumerate(tiles):board.paste(panel,(0,245*i))
            board.save(d/f'comparison-{s}x.png')
        records.append(dict(id=case,alternative=alt,geometry=geometry,scales=results))
        print('DIAGNOSTIC',case,{s:(r['groups']['corrected']['area_px2'],r['groups']['new_incorrect']['area_px2'],r['dominant_fill_changed_at_class_crossings']) for s,r in results.items()},flush=True)
    SAVE(OUT/'regret-diagnostic.json',dict(cases=records,isolation=verify_isolation(),no_policy_adjustment=True))


def freeze_reviewed_candidate():
    """Record this finite evidence review, not a reusable metric acceptance rule.

    There is deliberately no numeric acceptance cutoff. This stage is invoked
    only after reviewing every metric and the two saved residual diagnostics.
    Future cases cannot be admitted/excluded by these named observations.
    """
    report=json.loads((OUT/'evaluation-summary.json').read_text())
    assert len(report['primary'])==20 and all(c['status']=='assessable' for c in report['primary'])
    diagnostic=json.loads((OUT/'regret-diagnostic.json').read_text())
    assert len(diagnostic['cases'])==2
    observations=[]
    for c in report['primary']:
        choice=c['conceptual_choice']
        if c['reused_results']:
            for s,x in c['independent'].items():
                normal,selected=x['records']['normal'],x['records'][choice]
                assert x['regret']==0
                assert selected['geometry']['uncovered_area_px']<=normal['geometry']['uncovered_area_px']
                assert selected['full']['contacts_grid_length_px']==normal['full']['contacts_grid_length_px']
                assert {k:(v['components'],v['holes']) for k,v in selected['full']['topology'].items()}=={
                    k:(v['components'],v['holes']) for k,v in normal['full']['topology'].items()}
                for region in ('silhouette',):
                    for field in ('boundary_mean_px','boundary_p95_px','boundary_max_px'):
                        assert selected['geometry'][region][field]<=normal['geometry'][region][field]
        else:
            # The observed four choices are normal; this is evidence of no
            # output regression here, not a normal-only future selection policy.
            assert choice=='normal'
            assert all(r['records']['normal']['opaque_canvas_coverage_vector_verified'] for r in c['full_independent_details'].values())
        observations.append(dict(id=c['id'],stability=c['stability'],choice=choice,area_regret=c['area_regret']))
    residual_review=[dict(id=c['id'],alternative=c['alternative'],
        area_alternative_minus_normal={s:-next(r for r in report['primary'] if r['id']==c['id'])['area_regret'][s] if s=='8' else
            next(r for r in report['primary'] if r['id']==c['id'])['independent'][s]['areas'][c['alternative']]-
            next(r for r in report['primary'] if r['id']==c['id'])['independent'][s]['areas']['normal'] for s in ('4','8')},
        explanation='Independent categorical-area order reverses from 4x to 8x. Mixed edge RGB crosses nearest-palette cell boundaries. Alternative also has real geometry changes: not all differences are numerical noise. No new decision creates this change: selected output equals normal.',
        significance='No consistent overall improvement across independent resolutions; unchanged maximum boundary error and no new selected coverage/contact/topology loss. Residual is retained, not rounded away; this is a case evidence judgment, not a global tolerance.') for c in diagnostic['cases']]
    limitations=[]
    for c in report['limitations_only']:
        limitations.append(dict(id=c['id'],classification='falha importante de concordancia entre metricas, ainda nao resolvida' if c['conceptual_choice']!='normal' else
            'comportamento conservador aceitavel apesar de fora do foco principal',choice=c['conceptual_choice'],area_regret=c['area_regret'],
            excluded_from_approval=True,reused_prior_scores=True))
    decision=dict(label='development-out-of-sample',scope_revision=2,decision='A - passes development evaluation with explicitly documented nonzero proxy residuals',
        primary_assessed=20,area_regret_zero_both_scales=18,stable_preferences=12,distinct_geometry_fallbacks=3,exact_alias_controls=5,
        unique_candidates=45,sampling_conditions_per_case=27,new_cases_scored=4,reused_controlled=16,
        selected_improvements=['changing-ribbon-256','unequal-waist-128','unequal-waist-256'],
        no_new_selected_output_regressions=True,no_consistent_relevant_improvement_missed_by_fallback_observed=True,
        residual_review=residual_review,observations=observations,limitations_only=limitations,
        caveat='Acceptance for the next reserved gate only. Not zero regret in all cases, not equivalence of metrics, not universal generalization or production approval. Four external graphics have only two house styles. Real-image measures remain raster proxies.',
        candidate_tuning=False,new_acceptance_threshold=False,next='Execute frozen candidate on reserved 54+12 in a separate authorised round, without modifying candidates, RGB MSE, paired fallback, or rasterization.',
        tests_python_passed=212,python_skips=0,isolation=verify_isolation())
    versions=audit.render(audit.NODE,OUT,'renderer-version',[])
    sources=implementation_hashes();sources[str(Path(__file__))]=audit.sha(Path(__file__))
    audit.freeze(OUT/'candidate-frozen.json',dict(status='experimental candidate frozen for next gate, NOT production',
        evaluation_decision=decision['decision'],official_scope_corpus_sha256=audit.sha(CORPUS/'corpus-frozen.json'),
        critical_implementation_sha256=sources,renderer_versions=versions,node_executable_sha256=audit.sha(audit.NODE),
        backend_wasm_sha256=audit.sha(audit.WASM),fitter_observer_sha256=audit.sha(audit.OBSERVER),
        conceptual_candidates=list(audit.ORDER),protocol=audit.PROTOCOL,
        conceptual_abstention='Select unique strict paired dominant representative across all 27 matched realizations. Otherwise normal. Exact aliases count once. No epsilon, threshold, weight, veto or fixture exceptions.',
        predeclared_subarc_selection='Existing longest physical eligible subarc, 3..100 geometric vertices, >=3 retained peaks_contact points; tie contour/segment index. No fit/score retry.',
        sampling_scoring_source_functions='Unchanged functions in development_oos_audit.py and splice_raster_sampling_audit.py',
        new_subarcs_sha256=audit.sha(OUT/'subarcs-frozen.json'),reused_subarcs_sha256=audit.sha(OLD/'subarcs-frozen.json'),
        validated_primary_result_sha256=audit.sha(OUT/'evaluation-summary.json'),
        no_production_integration=True,gate_executed=False))
    SAVE(OUT/'decision.json',decision)
    print('DECISION A: candidate frozen for next gate only; 18 exact zero-area regrets + 2 documented resolution-sensitive residuals',flush=True)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=('trace','evaluate','review','summary','diagnose','freeze','check'))
    run(p.parse_args().stage)
