"""Controlled sampling variation of saved SVG candidates, diagnostic only.

Paths/fills stay fixed. A padded viewport changes only the high-resolution
grid origin, and exact cell-overlap integration maps back to native pixels.
Absolute intervals and paired differences are separate observations, not a
production policy or a new RGB score.
"""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from tools.geometry_experiment import render
from tools.splice_raster_oracle_audit import rgb,sha
from tools.splice_raster_stability_audit import block_mean,mse,rankings
from tools.splice_raster_integrated_audit import independent_comparison
from tools.splice_pair_algebra_audit import baseline_hashes


SCALES=(2,4,8)
PHASES=((0.,0.),(.5,0.),(0.,.5),(.5,.5),(.25,.25),(.75,.75),(.25,.75),(.75,.25))
NS='http://www.w3.org/2000/svg'
ET.register_namespace('',NS)
PROTOCOL={
    'metric':'Same full-image RGB MSE against prepared native image, equal weights',
    'scales':list(SCALES),'phases_high_resolution_pixels':[list(p) for p in PHASES],
    'primary_padding_high_resolution_pixels':1,
    'integer_origin_control_padding':3,'integer_origin_control_phase':[.5,.5],
    'geometry':'Unchanged original paths/fills/order/transforms, nested at native (0,0) with original clipping',
    'sampling':'Padded viewport starts at -(padding+phase)/scale; scene coordinates unchanged',
    'integration':'Exact overlap areas of native footprints with piecewise constant high-res RGB cells, float64',
    'statistics':'Observed descriptive population SD (ddof=0); no confidence interval or random sampling',
    'diagnostics':'Absolute per-candidate intervals versus paired same-realization margins; no global margin threshold',
    'new_geometric_candidates':0,'new_fits':0,'production_policy':False,
}


def phase_tag(phase):
    return f'x{phase[0]:g}-y{phase[1]:g}'.replace('.','p')


def sampling_svg(source,scale,phase,padding=1):
    """Shift the observation viewport, never the original scene coordinates."""
    scene=ET.fromstring(source)
    width,height=float(scene.get('width')),float(scene.get('height'))
    assert width.is_integer() and height.is_integer()
    assert scene.get('viewBox') in (None,f'0 0 {width:g} {height:g}')
    original_paths=[ET.tostring(p) for p in scene.iter() if p.tag.endswith('path')]
    scene.set('x','0');scene.set('y','0');scene.set('overflow','hidden')
    outer=ET.Element('{'+NS+'}svg',width=f'{width+2*padding/scale:g}',height=f'{height+2*padding/scale:g}',
        viewBox=f'{-(padding+phase[0])/scale:g} {-(padding+phase[1])/scale:g} {width+2*padding/scale:g} {height+2*padding/scale:g}')
    outer.append(scene)
    assert original_paths==[ET.tostring(p) for p in outer.iter() if p.tag.endswith('path')]
    return ET.tostring(outer,encoding='unicode')


def integrate_cells(image,scale,width,height,phase,padding=1):
    """Integrate uniform-cell RGB over the SAME native footprint, including partial cells.

    Native x=0 starts at high-res coordinate padding+phase_x; weighting a
    shifted array with ordinary blocks would translate or blur the scene.
    """
    if scale<1 or int(scale)!=scale or min(phase)<0 or max(phase)>=1:
        raise ValueError('Integral positive scale and phase in [0,1) required')
    if image.shape!=(height*scale+2*padding,width*scale+2*padding,3):
        raise ValueError('Viewport size does not match the registered grid')
    fx,fy=phase
    xstop=padding+width*scale
    columns=image[:,padding:xstop].reshape(len(image),width,scale,3).sum(axis=2,dtype=np.float64)
    if fx:
        columns+=fx*(image[:,padding+scale:xstop+scale:scale].astype(np.float64)
                     -image[:,padding:xstop:scale].astype(np.float64))
    columns/=scale
    ystop=padding+height*scale
    result=columns[padding:ystop].reshape(height,scale,width,3).sum(axis=1,dtype=np.float64)
    if fy:result+=fy*(columns[padding+scale:ystop+scale:scale]-columns[padding:ystop:scale])
    return result/scale


def distribution(values):
    a=np.asarray(values,dtype=np.float64)
    return {'count':len(a),'min':float(a.min()),'max':float(a.max()),
            'mean':float(a.mean()),'sd_population':float(a.std(ddof=0)),
            'observed_range':float(np.ptp(a))}


def comparisons(realizations,names):
    """No score is combined: describe matched and unmatched order separately."""
    distributions={n:distribution([r['scores'][n] for r in realizations]) for n in names}
    pairs={}
    for n in names:
        pairs[n]={}
        for other in names:
            if other==n:continue
            gaps=[r['scores'][other]-r['scores'][n] for r in realizations]
            pairs[n][other]={'paired_other_minus_candidate':distribution(gaps),
                'absolute_interval_separation':distributions[other]['min']-distributions[n]['max'],
                'strictly_better_in_every_matched_realization':min(gaps)>0,
                'exact_ties':sum(g==0 for g in gaps),
                'opposite_preference_count':sum(g<0 for g in gaps)}
    absolute=[n for n in names if len(names)>1 and all(v['absolute_interval_separation']>0 for v in pairs[n].values())]
    paired=[n for n in names if len(names)>1 and all(v['strictly_better_in_every_matched_realization'] for v in pairs[n].values())]
    return {'distributions':distributions,'pairwise':pairs,
        'absolute_separated_candidate':absolute[0] if absolute else None,
        'paired_dominant_candidate':paired[0] if paired else None,
        'unique_realization_winners':sorted({r['ranking']['winner'] for r in realizations})}


def write_tables(report,output):
    lines=['# Sampling variation on a fixed native grid','',
        'N=normal, I=start, F=end, A=both. RGB MSE unchanged; 27 controlled conditions, not random samples.',
        'Interval overlap and paired margins are distinct diagnostics. No statistical confidence intervals.', '']
    short={'normal':'N','start':'I','end':'F','both':'A'}
    for c in report['cases']:
        lines.extend(['## '+c['id'],'','| Candidate | Min | Max | Mean | Population SD | Observed range |',
            '| --- | ---: | ---: | ---: | ---: | ---: |'])
        for n,d in c['combined']['distributions'].items():
            lines.append('| '+short[n]+' | '+' | '.join(f'{d[k]:.12f}' for k in ('min','max','mean','sd_population','observed_range'))+' |')
        lines.extend(['', '| Factor | Phase in high-res pixels | Padding | Full ranking | First/second margin |',
            '| --- | --- | --- | --- | ---: |'])
        for r in c['realizations']:
            d=r['ranking'];lines.append(f"| {r['scale']} | {r['phase']} | {r['padding']} | {' < '.join(short[n] for n in d['ranking'])} | {d['margin_rgb2']} |")
        lines.extend(['','| Matched comparison | Min gap | Max gap | Absolute interval separation | Opposite preferences |',
            '| --- | ---: | ---: | ---: | ---: |'])
        for n,pairs in c['combined']['pairwise'].items():
            for other,d in pairs.items():
                gap=d['paired_other_minus_candidate']
                lines.append(f"| {short[other]} minus {short[n]} | {gap['min']:.12f} | {gap['max']:.12f} | {d['absolute_interval_separation']:.12f} | {d['opposite_preference_count']} |")
        lines.extend(['', 'Conceptual fallback from absolute intervals: '+str(c['retrospective']['absolute_interval']['candidate']),
            'Conceptual fallback from matched-realization dominance: '+str(c['retrospective']['paired']['candidate']), ''])
    (output/'tables.md').write_text('\n'.join(lines),encoding='utf-8')


def run(root,output,node,controls_only=False):
    output.mkdir(parents=True,exist_ok=True)
    frozen=output/'protocol.json'
    if frozen.exists():assert json.loads(frozen.read_text())==PROTOCOL
    else:frozen.write_text(json.dumps(PROTOCOL,indent=2),encoding='utf-8')
    source=root/'splice-raster-stability/report.json';saved=json.loads(source.read_text())
    integrated_source=root/'splice-raster-integrated/report.json'; integrated=json.loads(integrated_source.read_text())
    anchors={c['id']:c for c in integrated['cases']}
    oracle=json.loads((root/'splice-raster-oracle/report.json').read_text());old={c['id']:c for c in oracle['cases']}
    jobs=[];cases=[]
    for case in saved['cases']:
        directory=output/case['id'].replace(':','_');directory.mkdir(exist_ok=True)
        catalog={}
        for n,svgpath in case['native_svg_paths'].items():
            text=Path(svgpath).read_text()
            assert sha(svgpath)==old[case['id']]['candidates'][n]['final_svg_sha256']
            catalog[n]={}
            for scale in SCALES:
                conditions=[(p,1) for p in PHASES] if not controls_only else [(PHASES[0],1)]
                if not controls_only:conditions.append(((.5,.5),3))
                for phase,pad in conditions:
                    tag=f'{scale}x-{phase_tag(phase)}-pad{pad}'
                    svg=directory/f'{n}-{tag}.svg';png=directory/f'{n}-{tag}.png'
                    wrapper=sampling_svg(text,scale,phase,pad)
                    if svg.exists():assert svg.read_text()==wrapper
                    else:svg.write_text(wrapper,encoding='utf-8')
                    if not png.exists():jobs.append({'input':str(svg.resolve()),'output':str(png.resolve()),'scale':scale})
                    catalog[n][tag]=str(png)
        cases.append((case,directory,catalog))
    renderer=render(node,output,'controls' if controls_only else 'phases',jobs) if jobs else None
    rows=[];all_control_equal=True
    for case,directory,catalog in cases:
        prepared=rgb(case['prepared']);height,width=prepared.shape[:2]
        assert sha(case['prepared'])==old[case['id']]['prepared_sha256']
        controls=[];normal_delta_hashes={}
        for n in catalog:
            for s in SCALES:
                tag=f'{s}x-{phase_tag((0.,0.))}-pad1'
                im=rgb(catalog[n][tag]);original=rgb(case['paths'][n][str(s)])
                assert sha(case['paths'][n][str(s)])==case['records'][n][str(s)]['render_sha256']
                crop=im[1:1+height*s,1:1+width*s]
                exact=bool(np.array_equal(crop,original));all_control_equal &= exact
                delta=crop.astype(np.int16)-original.astype(np.int16)
                delta_hash=hashlib.sha256(delta.tobytes()).hexdigest()
                if n=='normal':normal_delta_hashes[s]=delta_hash
                assert delta_hash==normal_delta_hashes[s], 'Viewport introduces candidate-dependent control drift'
                controls.append({'candidate':n,'scale':s,'pixels_byte_equal':exact,
                    'delta_hash':delta_hash,'difference_map_equal_to_normal':delta_hash==normal_delta_hashes[s],
                    'changed_pixels':int(np.count_nonzero(np.any(crop!=original,axis=2))),
                    'max_rgb_delta':int(np.max(np.abs(crop.astype(int)-original.astype(int)))),
                    'score_delta':mse(prepared,integrate_cells(im,s,width,height,(0.,0.)))-case['records'][n][str(s)]['mse_common']})
        if controls_only:
            rows.append({'id':case['id'],'controls':controls});continue
        realizations=[];origin_controls=[]
        for s in SCALES:
            alternate_scores={}
            for phase in PHASES:
                scores={}
                for n in catalog:
                    tag=f'{s}x-{phase_tag(phase)}-pad1'
                    averaged=integrate_cells(rgb(catalog[n][tag]),s,width,height,phase)
                    scores[n]=mse(prepared,averaged)
                    if phase==(0.,0.):
                        control=next(v for v in controls if v['candidate']==n and v['scale']==s)
                        if control['pixels_byte_equal']:assert scores[n]==case['records'][n][str(s)]['mse_common']
                    if phase==(.5,.5):
                        alternate=integrate_cells(rgb(catalog[n][f'{s}x-{phase_tag(phase)}-pad3']),s,width,height,phase,3)
                        delta=alternate-averaged
                        alternate_scores[n]=mse(prepared,alternate)
                        origin_controls.append({'candidate':n,'scale':s,'integrated_rgb_exact':bool(np.array_equal(alternate,averaged)),
                            'max_rgb_delta':float(np.abs(delta).max()),'score':alternate_scores[n],
                            'score_delta':alternate_scores[n]-scores[n]})
                realizations.append({'scale':s,'phase':list(phase),'padding':1,'scores':scores,'ranking':rankings(scores)})
            realizations.append({'scale':s,'phase':[.5,.5],'padding':3,'scores':alternate_scores,'ranking':rankings(alternate_scores)})
            print(case['case'],'measured factor',s,flush=True)
        names=list(catalog);combined=comparisons(realizations,names)
        prior=anchors[case['id']]['decisions']['8']
        nominal_pair=None
        if len(prior['ranking'])>1:
            first,second=prior['ranking'][:2]
            first_values=np.array([r['scores'][first] for r in realizations])
            second_values=np.array([r['scores'][second] for r in realizations])
            gaps=second_values-first_values
            covariance=float(np.mean((first_values-first_values.mean())*(second_values-second_values.mean())))
            sd0=float(first_values.std());sd1=float(second_values.std())
            nominal_pair={'first':first,'second':second,'previous_aligned_8x_margin':prior['margin_rgb2'],
                'paired_gap':distribution(gaps),'score_correlation_observed':covariance/(sd0*sd1) if sd0*sd1 else None,
                'gap_variance':float(gaps.var()),'individual_variances':{first:float(first_values.var()),second:float(second_values.var())},
                'observed_covariance':covariance,'variance_identity_residual':float(gaps.var())-(first_values.var()+second_values.var()-2*covariance),
                'previous_margin_over_gap_observed_range':prior['margin_rgb2']/np.ptp(gaps) if np.ptp(gaps) else None,
                'sampling_flips':[{'scale':r['scale'],'phase':r['phase'],'padding':r['padding'],'gap':float(g)}
                                  for r,g in zip(realizations,gaps) if g<0]}
        retrospective={}
        for mode,key in (('absolute_interval','absolute_separated_candidate'),('paired','paired_dominant_candidate')):
            dominant=combined[key];pick=dominant or 'normal'
            retrospective[mode]={'candidate':pick,'robust_dominant':dominant,'fallback_used':dominant is None,
                'independent':{str(s):independent_comparison(case,pick,s) for s in (4,8)}}
        row={'id':case['id'],'equivalence_groups':case['equivalence_groups'],'realizations':realizations,
            'nominal_first_second':nominal_pair,
            'phase_only':comparisons([r for r in realizations if r['padding']==1],names),
            'sampling_classification':'exact_geometry_tie' if len(names)==1 else 'robust_paired' if combined['paired_dominant_candidate'] else 'sampling_indistinction',
            'combined':combined,'per_scale':{str(s):comparisons([r for r in realizations if r['scale']==s],names) for s in SCALES},
            'unshifted_controls':controls,'integer_origin_controls':origin_controls,'retrospective':retrospective,
            'render_catalog':catalog,'source_svg_hashes':{n:sha(p) for n,p in case['native_svg_paths'].items()},
            'prepared_sha256':sha(case['prepared'])}
        (directory/'report.json').write_text(json.dumps(row,indent=2),encoding='utf-8');rows.append(row)
    result={'protocol':PROTOCOL,'cases':rows,'all_unshifted_controls_equal':bool(all_control_equal),
        'new_renders_this_run':len(jobs),'renderer':renderer,'source_sha256':sha(source),
        'integrated_source_sha256':sha(integrated_source),'script_sha256':sha(Path(__file__)),
        'production_hashes':baseline_hashes(root),'new_fits':0,'new_geometric_candidates':0}
    target=output/('controls-report.json' if controls_only else 'report.json')
    target.write_text(json.dumps(result,indent=2),encoding='utf-8')
    if not controls_only:write_tables(result,output)
    print('controls byte equal',all_control_equal,'new renders',len(jobs),flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    p.add_argument('--output',type=Path,required=True);p.add_argument('--node',default='node')
    p.add_argument('--controls-only',action='store_true');args=p.parse_args()
    run(args.root,args.output,args.node,args.controls_only)
