"""Frozen-tangent, frozen-parameter leave-one-out and single-point add-back.

Diagnostic cohorts only. Influence rankings are not selectors or acceptance
criteria. Original generate_bezier is observed for every frozen system; a
guard-triggered result is separated from the formal normal-equation solution.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from tools.geometry_experiment import render
from tools.geometry_fixtures import PALETTE
from tools.geometry_metrics import palette_labels
from tools.splice_arcs_decomposition import (fragment, project_parameters,
    ribbon_area, svg_document)
from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_composite_context_audit import (backend_retract, binary,
    components_holes, crop_svg, only_path, path_translation, replace_command,
    svg_parts, trace_groups, values)
from tools.splice_event_budget_audit import select_records, trace_catalog
from tools.splice_pre_gap_fit_audit import (fit_term_details, handle_summary,
    observe, projected_t)
from tools.splice_resampling_audit import cubic, length_data
from tools.splice_signed_gap_profile import outward


COHORT = (
    ('arcs-384-phase0.5:c4:s10',(9,13)),
    ('arcs-192-phase0.5:c1:s13',(14,18)),
    ('thin-neck-192-phase0.5:c1:s16',(11,16)),
    ('curved-stroke-192-phase0.5:c3:s6',(15,23)),
    ('seam-384-phase0:c3:s9',(13,18)),
    ('triple-junction-384-phase0:c3:s10',(0,4)),
)


def point_system(terms):
    a,b,d,x,y = terms
    return np.asarray([[a,b],[b,d]]), np.asarray([x,y])


def normal_solution(observation, endpoints):
    """Formal two-handle solution, not a replacement for backend safeguards.

    Normally identical to generate_bezier. If its existing determinant guard
    falls back, retain that output separately and label this mathematical
    counterfactual; never claim it is what the unchanged backend emits.
    """
    alpha=np.linalg.solve(observation['C'],observation['X'])
    first,last=np.asarray(endpoints)
    t0,t1=np.asarray(observation['tangents'])
    return alpha,np.asarray([first,first+t0*alpha[0],last+t1*alpha[1],last])


def frozen_jobs(points, selected, full, native):
    """Keep each input's endpoints/order and each common parameter bit-exact.

    Two add-back contexts: reduced original system (strictly comparable to LOO)
    and native initial system. Missing native t is defined by physical-arc
    interpolation, never recomputing any retained sample's parameter.
    """
    arc,_=length_data(points)
    full_t=np.asarray(full['t'])
    native_t=np.interp(arc,arc[selected],native['t'])
    indices={'full':list(range(len(points)))}
    for i in range(1,len(points)-1):
        indices[f'loo-{i}']=[j for j in range(len(points)) if j!=i]
    indices['reduced-original']=list(selected)
    indices['reduced-native']=list(selected)
    for i in range(1,len(points)-1):
        if i not in selected:
            indices[f'add-original-{i}']=sorted([*selected,i])
            indices[f'add-native-{i}']=sorted([*selected,i])
    jobs={}
    for name,rows in indices.items():
        native_context='native' in name
        base=native if native_context else full
        parameters=native_t if native_context else full_t
        jobs[name]=(points[rows],base['tangents'],parameters[rows])
    return jobs,indices,native_t


def evaluate_fixed_objective(controls, points, parameters, gap):
    residual=points-cubic(controls,np.asarray(parameters))
    squared=np.sum(residual**2,axis=1)
    a,b=gap
    regions={'before':np.arange(len(points))<a,
             'gap':(np.arange(len(points))>=a)&(np.arange(len(points))<=b),
             'after':np.arange(len(points))>b}
    return {'total_sse_px2':float(squared.sum()),'point_squared_error_px2':squared.tolist(),
        'regions_sse_px2':{k:float(squared[m].sum()) for k,m in regions.items()}}


def physical_error(controls, physical, gap):
    arc,_=length_data(physical)
    positions=np.unique(np.r_[np.linspace(0,arc[-1],1001),arc[list(gap)]])
    p=np.column_stack([np.interp(positions,arc,physical[:,k]) for k in (0,1)])
    q=cubic(controls,projected_t(controls,p))
    error=np.linalg.norm(q-p,axis=1)
    intervals=(0.,arc[gap[0]],arc[gap[1]],arc[-1])
    regions={}
    for name,a,b in zip(('before','gap','after'),intervals[:-1],intervals[1:]):
        mask=(positions>=a)&(positions<=b)
        region_error=error[mask]
        regions[name]={'integrated_squared_error_px3':float(np.trapezoid(region_error**2,positions[mask])),
            'integrated_distance_px2':float(np.trapezoid(region_error,positions[mask])),
            'max_distance_px':float(region_error.max()) if len(region_error) else 0.}
    return {'physical_s':(positions/arc[-1]).tolist(),'distance_px':error.tolist(),
        'rms_distance_px':float(np.sqrt(np.trapezoid(error**2,positions)/arc[-1])),
        'max_distance_px':float(error.max()),'regions':regions}


def difference_profile(original, variant):
    dense_t=np.linspace(0,1,4097)
    arc,_=length_data(cubic(original,dense_t))
    s=np.linspace(0,1,1001)
    t=np.interp(s*arc[-1],arc,dense_t)
    p=cubic(original,t)
    matched=projected_t(variant,p)
    distance=np.linalg.norm(cubic(variant,matched)-p,axis=1)
    return {'s_original_curve_arc':s.tolist(),'t_original':t.tolist(),
        'geometric_distance_px':distance.tolist(),'max_distance_px':float(distance.max()),
        'max_s':float(s[np.argmax(distance)]),'projection_monotone':bool(np.all(np.diff(matched)>=-1e-10)),
        'same_t_control1_vector':(3*t[:,None]*(1-t[:,None])**2*(variant[1]-original[1])).tolist(),
        'same_t_control2_vector':(3*t[:,None]**2*(1-t[:,None])*(variant[2]-original[2])).tolist()}


def rank_correlation(x,y):
    x,y=np.asarray(x),np.asarray(y)
    if len(x)<2 or np.ptp(x)==0 or np.ptp(y)==0:
        return None
    def ranks(values):
        return np.asarray([np.flatnonzero(np.sort(values)==v).mean() for v in values])
    return float(np.corrcoef(ranks(x),ranks(y))[0,1])


def profile_svg(case):
    points=sorted(case['leave_one_out'],key=lambda r:r['s_physical'])
    maximum=max(max(r['delta_lengths'][1:3]) for r in points)
    def line(control):
        return ' '.join(f'{55+620*r["s_physical"]:.3f},{215-155*r["delta_lengths"][control]/maximum:.3f}' for r in points)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="270"><rect width="720" height="270" fill="white"/><g font-family="sans-serif" font-size="13" fill="#172b4d"><text x="25" y="25">{case["id"]}: frozen least-squares influence</text><text x="55" y="48">max {maximum:.6g} px</text><text x="55" y="250">physical arc s = 0</text><text x="620" y="250">s = 1</text><text x="420" y="45" fill="#154d9c">C1</text><text x="475" y="45" fill="#dc6046">C2</text></g><path d="M55 60 V215 H675" fill="none" stroke="#8995a5"/><polyline points="{line(1)}" fill="none" stroke="#154d9c" stroke-width="2"/><polyline points="{line(2)}" fill="none" stroke="#dc6046" stroke-width="2"/></svg>'


def finalize(output, node):
    """Read completed states; enrich causal diagnostics without refitting."""
    report=json.loads((output/'report.json').read_text())
    report['method']='Frozen endpoint directions and parameters; original generate_bezier observed in all states. Formal normal-equation solution agrees except at explicitly labelled existing backend guards. Exact per-observation subtraction/addition; influence rank diagnostic only.'
    plot_jobs=[]
    for case in report['cases']:
        points=np.asarray(case['physical_points'])
        contexts={'full':case['baseline'],'reduced-original':case['reduced_original'],
                  'reduced-native':case['reduced_native']}
        restores=[]
        for row in [*contexts.values(),*case['leave_one_out'],*case['single_add_back']]:
            observation=row['observer']
            alpha,controls=normal_solution(observation,points[[0,-1]])
            row['formal_alpha']=alpha.tolist()
            row['backend_helper_controls']=observation['initial_controls']
            row['backend_helper_equals_formal_solution']=not observation['fallback']
            assert observation['unconstrained_fit_skipped']
            np.testing.assert_allclose(controls,row['controls'],atol=1e-10,rtol=0)
            if 'index' not in row:
                continue
            base=contexts[row['context']]
            i=row['index']
            t=(case['inserted_native_t'] if row['context']=='reduced-native' else case['frozen_original']['t'])[i]
            b1,b2=3*t*(1-t)**2,3*t*t*(1-t)
            vectors=np.asarray(base['observer']['tangents'])
            design=np.column_stack((b1*vectors[0],b2*vectors[1]))
            residual=points[i]-cubic(np.asarray(base['controls']),np.asarray([t]))[0]
            force=design.T@residual
            ci,xi=np.asarray(row['sample_C']),np.asarray(row['sample_X'])
            base_alpha=np.asarray(base['formal_alpha'])
            np.testing.assert_allclose(force,xi-ci@base_alpha,atol=1e-10,rtol=0)
            row['sample_t_frozen']=t
            row['sample_residual_in_context']=residual.tolist()
            row['sample_normal_equation_force']=force.tolist()
            if row['context']=='full':
                restored_c=np.asarray(observation['C'])+ci
                restored_x=np.asarray(observation['X'])+xi
                restored_alpha=np.linalg.solve(restored_c,restored_x)
                np.testing.assert_allclose(restored_alpha,case['frozen_original']['alpha'],atol=1e-10,rtol=0)
                restores.append({'index':i,'restored_alpha':restored_alpha.tolist(),
                    'exact_matrix_restore':bool(np.allclose(restored_c,case['frozen_original']['C'],atol=1e-12,rtol=0)),
                    'note':'Restored inputs equal the already executed frozen full-state Rust job; no duplicate fit.'})
        case['exact_same_context_restoration']=restores
        case['rank_correlations']['control_vs_physical_rms_delta']=rank_correlation(
            [max(r['delta_lengths'][1:3]) for r in case['leave_one_out']],
            [r['physical_fidelity']['rms_distance_px']-case['baseline']['physical_fidelity']['rms_distance_px'] for r in case['leave_one_out']])
        directory=output/case['id'].replace(':','_')
        (directory/'report.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
        plot_jobs.append({'input':str((directory/'influence.svg').resolve()),
                          'output':str((directory/'influence.png').resolve()),'scale':1})
    render(node,output,'influence-profiles',plot_jobs)
    report['validation']={'leave_one_out':sum(len(c['leave_one_out']) for c in report['cases']),
        'single_add_back':sum(len(c['single_add_back']) for c in report['cases']),
        'backend_formal_exceptions':[(c['id'],r['index']) for c in report['cases'] for r in c['leave_one_out'] if not r['backend_helper_equals_formal_solution']],
        'all_frozen':True,'note':'No tangent/chord recalculation in interventions. Nearest-curve projection is measurement, not fit reparameterization.'}
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


def run(root, output, terms_probe, node, only_ids=None):
    if (output/'report.json').exists():
        raise FileExistsError('preserve completed experiment')
    output.mkdir(parents=True,exist_ok=True)
    catalog,_,_=trace_catalog(root)
    records={r['id']:r for r in select_records(root,catalog)}
    geometry={r['id']:r for r in json.loads((root/'splice-gap-geometry/report.json').read_text())['rows']}
    previous={c['id']:c for c in json.loads((root/'splice-pre-gap-fit/report.json').read_text())['cases']}
    report={'cases':[],'method':'Frozen endpoint directions and parameters; original generate_bezier observed in all states. Formal normal-equation solution agrees except at explicitly labelled existing backend guards. Exact per-observation subtraction/addition; influence rank diagnostic only.'}
    for identifier,gap in COHORT:
        if only_ids and identifier not in only_ids:
            continue
        checkpoint=output/identifier.replace(':','_')/'report.json'
        if checkpoint.exists():
            report['cases'].append(json.loads(checkpoint.read_text()))
            print(identifier,'reused completed case',flush=True)
            continue
        record=records[identifier]
        points=geometric_vertices(np.asarray(record['points']))
        arc,_=length_data(points)
        selected=geometry[identifier]['selected_indices']
        if identifier in previous:
            full,native=(previous[identifier]['rows'][n]['fit_observation'] for n in ('A','B'))
        else:
            capture=observe(terms_probe,{'full':(points,None,None),'native':(points[selected],None,None)})
            full,native=capture['full'],capture['native']
        assert len(full['actual_controls'])==len(native['actual_controls'])==1
        np.testing.assert_allclose(full['initial_controls'],full['actual_controls'][0],atol=1e-10,rtol=0)
        jobs,indices,native_t=frozen_jobs(points,selected,full,native)
        observed=observe(terms_probe,jobs)
        for name,observation in observed.items():
            assert observation['unconstrained_fit_skipped'] and not observation['actual_controls']
            assert observation['t']==np.asarray(jobs[name][2]).tolist()
            assert observation['tangents']==jobs[name][1]
        np.testing.assert_allclose(observed['full']['initial_controls'],full['initial_controls'],atol=1e-10,rtol=0)
        np.testing.assert_allclose(observed['reduced-native']['initial_controls'],native['initial_controls'],atol=1e-10,rtol=0)
        stem=root/'junction-representation-decisions-forward-zero'/record['family']/record['case']/'curvature-back'
        source=stem.with_suffix('.svg').read_text()
        paths,parts=svg_parts(source)
        groups=trace_groups(stem.with_suffix('.jsonl'))
        assert len(parts)==len(groups)
        part=parts[record['contour']]
        trace=groups[record['contour']]['fits'][record['segment']]
        original=np.asarray(full['initial_controls'])
        np.testing.assert_allclose(original,trace['raw_controls'],atol=1e-5,rtol=0)
        emitted=values(part[2][record['segment']].group())[:6].reshape(3,2)
        offset=emitted[0]-np.asarray(trace['controls'])[1]
        translation=path_translation(paths[part[0]])
        displacement=offset+translation
        world=points+displacement
        emitted_original=backend_retract(original)
        np.testing.assert_allclose(emitted_original,np.asarray(trace['controls']),atol=1e-5,rtol=0)
        # Shared frame covers every tested cubic. Only painter confirmation uses it.
        cloud=np.vstack([cubic(backend_retract(normal_solution(o,points[[0,-1]])[1]),np.linspace(0,1,257))
                         for o in observed.values()]+[cubic(backend_retract(o['initial_controls']),np.linspace(0,1,257))
                         for o in observed.values()])+displacement
        import xml.etree.ElementTree as ET
        size=np.asarray([int(ET.fromstring(source).attrib[k]) for k in ('width','height')])
        low=np.maximum(np.floor(cloud.min(axis=0)-8).astype(int),0)
        high=np.minimum(np.ceil(cloud.max(axis=0)+8).astype(int),size)
        box=[*map(int,low),*map(int,high-low)]
        directory=output/identifier.replace(':','_')
        directory.mkdir(exist_ok=True)
        original_svg=crop_svg(replace_command(source,paths,part,record['segment'],emitted_original,offset),box)
        original_path=directory/'original-side.svg'
        original_path.write_text(only_path(original_svg,part[0]),encoding='utf-8')
        render(node,directory,'fill-side',[{'input':str(original_path.resolve()),'output':str((directory/'original-side.png').resolve()),'scale':8}])
        cuts=project_parameters(original,points[list(gap)])
        t=np.linspace(cuts[0],cuts[1],201)
        from tools.splice_arcs_decomposition import derivative
        tangent=derivative(original,t)
        tangent/=np.linalg.norm(tangent,axis=1)[:,None]
        normals,_=outward(tangent,cubic(original,t)+displacement,binary(directory/'original-side.png'),box,8)
        area_sign=float(np.sign(np.mean(np.sum(normals*np.column_stack((-tangent[:,1],tangent[:,0])),axis=1))))
        error_full=evaluate_fixed_objective(original,points,full['t'],gap)
        fidelity_full=physical_error(original,points,gap)
        context_fidelity={name:physical_error(np.asarray(observed[name]['initial_controls']),points,gap)
                          for name in ('full','reduced-original','reduced-native')}
        c_full,x_full=np.asarray(full['C']),np.asarray(full['X'])
        alpha_full=np.asarray(full['alpha'])
        loo,addition,rows,jobs_svg=[],[],{},[]
        for name,observation in observed.items():
            formal_alpha,controls=normal_solution(observation,points[[0,-1]])
            if not observation['fallback']:
                np.testing.assert_allclose(controls,observation['initial_controls'],atol=1e-10,rtol=0)
            base_name=('reduced-native' if 'native' in name else 'reduced-original') if name.startswith('add-') else 'full'
            base_alpha,base=normal_solution(observed[base_name],points[[0,-1]])
            summary=handle_summary(controls,base)
            summary['formal_alpha']=formal_alpha.tolist()
            summary['backend_helper_controls']=observation['initial_controls']
            summary['backend_helper_equals_formal_solution']=not observation['fallback']
            summary['observer']=observation
            summary['fit_statistics']=fit_term_details(observation)
            summary['indices']=indices[name]
            summary['context']=base_name
            original_objective=evaluate_fixed_objective(controls,points,full['t'],gap)
            native_objective=evaluate_fixed_objective(controls,points,native_t,gap)
            summary['full_original_objective']=original_objective
            summary['full_native_objective']=native_objective
            summary['full_original_objective_delta']=original_objective['total_sse_px2']-error_full['total_sse_px2']
            fidelity=physical_error(controls,points,gap)
            summary['physical_fidelity']=fidelity
            summary['physical_error_delta_by_region']={k:{m:fidelity['regions'][k][m]-fidelity_full['regions'][k][m]
                for m in fidelity['regions'][k]} for k in ('before','gap','after')}
            summary['physical_error_delta_by_region_context']={k:{m:fidelity['regions'][k][m]-context_fidelity[base_name]['regions'][k][m]
                for m in fidelity['regions'][k]} for k in ('before','gap','after')}
            parameters_context=native_t if 'native' in name else full['t']
            objective_context=evaluate_fixed_objective(base,points,parameters_context,gap)
            objective_candidate=native_objective if 'native' in name else original_objective
            summary['full_context_objective_delta']=objective_candidate['total_sse_px2']-objective_context['total_sse_px2']
            summary['curve_difference_from_original']=difference_profile(original,controls)
            summary['curve_difference_from_context']=summary['curve_difference_from_original'] if base_name=='full' else difference_profile(base,controls)
            candidate_cuts=project_parameters(controls,points[list(gap)])
            intervals_a,intervals_b=(0.,*cuts,1.),(0.,*candidate_cuts,1.)
            areas=[area_sign*ribbon_area(fragment(original,a,b),fragment(controls,c,d))
                for a,b,c,d in zip(intervals_a[:-1],intervals_a[1:],intervals_b[:-1],intervals_b[1:])]
            summary['raw_area_delta_px2']=dict(zip(('before','gap','after'),areas))
            summary['raw_area_total_px2']=area_sign*ribbon_area(original,controls)
            assert abs(sum(areas)-summary['raw_area_total_px2'])<1e-8
            if name.startswith('loo-') or name.startswith('add-'):
                index=int(name.rsplit('-',1)[1])
                summary.update({'index':index,'point':points[index].tolist(),'s_physical':float(arc[index]/arc[-1])})
                if name.startswith('loo-'):
                    ci,xi=point_system(full['point_terms'][index])
                    expected_c,expected_x=c_full-ci,x_full-xi
                    predicted=np.linalg.solve(expected_c,ci@alpha_full-xi)
                    summary['sample_leverage_original']=fit_term_details(full)['point_leverage'][index]
                    summary['sample_residual_original']=(points[index]-cubic(original,np.asarray([full['t'][index]]))[0]).tolist()
                    # Full frozen objective is convex: every LOO solution has
                    # exactly this nonnegative increase on the full point set.
                    predicted_increase=float(predicted@c_full@predicted)
                    assert abs(summary['full_original_objective_delta']-predicted_increase)<1e-8
                    summary['predicted_full_objective_increase_px2']=predicted_increase
                    loo.append(summary)
                else:
                    context=observed[base_name]
                    inserted=indices[name].index(index)
                    ci,xi=point_system(observation['point_terms'][inserted])
                    expected_c,expected_x=np.asarray(context['C'])+ci,np.asarray(context['X'])+xi
                    predicted=np.linalg.solve(expected_c,xi-ci@np.asarray(context['alpha']))
                    addition.append(summary)
                np.testing.assert_allclose(observation['C'],expected_c,atol=1e-12,rtol=0)
                np.testing.assert_allclose(observation['X'],expected_x,atol=1e-11,rtol=0)
                actual_delta=formal_alpha-base_alpha
                np.testing.assert_allclose(actual_delta,predicted,atol=1e-10,rtol=0)
                summary['sample_C']=ci.tolist(); summary['sample_X']=xi.tolist()
                summary['alpha_delta']=actual_delta.tolist(); summary['alpha_delta_predicted']=predicted.tolist()
            final=backend_retract(controls)
            summary['emitted_controls']=final.tolist()
            summary['retract_shift_px']=float(np.linalg.norm(final-controls,axis=1).max())
            svg=crop_svg(replace_command(source,paths,part,record['segment'],final,offset),box)
            changed_paths,changed_parts=svg_parts(svg)
            assert all(a.attrib==b.attrib for i,(a,b) in enumerate(zip(paths,changed_paths)) if i!=part[0])
            assert all(a[1].group()==b[1].group() for i,(a,b) in enumerate(zip(parts,changed_parts)) if i!=record['contour'])
            assert all(a.group()==b.group() for i,(a,b) in enumerate(zip(part[2],changed_parts[record['contour']][2])) if i!=record['segment'])
            coverage=deepcopy(changed_paths)
            for path in coverage: path.set('fill','#000000')
            for kind,text in (('final',svg),('path',only_path(svg,part[0])),('coverage',svg_document(coverage,box))):
                path=directory/f'{name}-{kind}.svg'
                path.write_text(text,encoding='utf-8')
                for scale in (4,8):
                    jobs_svg.append({'input':str(path.resolve()),'output':str((directory/f'{name}-{kind}-{scale}x.png').resolve()),'scale':scale})
            summary['raster']={}; rows[name]=summary
            if observation['fallback']:
                # Confirm the existing backend branch independently. Pure LS
                # renders above are explicitly mathematical counterfactuals.
                actual=backend_retract(observation['initial_controls'])
                actual_svg=crop_svg(replace_command(source,paths,part,record['segment'],actual,offset),box)
                for kind,text in (('final',actual_svg),('path',only_path(actual_svg,part[0]))):
                    path=directory/f'{name}-backend-helper-{kind}.svg'
                    path.write_text(text,encoding='utf-8')
                    for scale in (4,8):
                        jobs_svg.append({'input':str(path.resolve()),'output':str((directory/f'{name}-backend-helper-{kind}-{scale}x.png').resolve()),'scale':scale})
        reference=root/record['family']/record['case']/'reference.svg'
        for scale in (4,8):
            jobs_svg.append({'input':str(reference.resolve()),'output':str((directory/f'reference-{scale}x.png').resolve()),'scale':scale})
        render(node,directory,'frozen-weight',jobs_svg)
        for scale in (4,8):
            x,y,w,h=box
            reference_rgb=np.asarray(Image.open(directory/f'reference-{scale}x.png').convert('RGB'))[y*scale:(y+h)*scale,x*scale:(x+w)*scale]
            labels_ref=palette_labels(reference_rgb,PALETTE)
            for name,row in rows.items():
                base_name=row['context']
                base_mask=binary(directory/f'{base_name}-path-{scale}x.png')
                base_rgb=np.asarray(Image.open(directory/f'{base_name}-final-{scale}x.png').convert('RGB'))
                rgb=np.asarray(Image.open(directory/f'{name}-final-{scale}x.png').convert('RGB'))
                mask=binary(directory/f'{name}-path-{scale}x.png')
                visible=np.any(rgb!=base_rgb,axis=2)
                wrong=palette_labels(rgb,PALETTE)!=labels_ref
                base_wrong=palette_labels(base_rgb,PALETTE)!=labels_ref
                row['raster'][str(scale)]={'path_lost_px2':float((base_mask&~mask).sum()/scale**2),
                    'path_added_px2':float((mask&~base_mask).sum()/scale**2),
                    'path_hidden_px2':float(((mask^base_mask)&~visible).sum()/scale**2),
                    'rgb_changed_px2':float(visible.sum()/scale**2),
                    'reference_wrong_px2':float(wrong.sum()/scale**2),
                    'reference_wrong_delta_px2':float((wrong.sum()-base_wrong.sum())/scale**2),
                    'topology':components_holes(mask),'coverage':bool(np.all(binary(directory/f'{name}-coverage-{scale}x.png')))}
                if row['observer']['fallback']:
                    actual_rgb=np.asarray(Image.open(directory/f'{name}-backend-helper-final-{scale}x.png').convert('RGB'))
                    actual_mask=binary(directory/f'{name}-backend-helper-path-{scale}x.png')
                    row.setdefault('backend_helper_raster',{})[str(scale)]={
                        'reference_wrong_px2':float((palette_labels(actual_rgb,PALETTE)!=labels_ref).sum()/scale**2),
                        'path_lost_px2':float((base_mask&~actual_mask).sum()/scale**2),
                        'path_added_px2':float((actual_mask&~base_mask).sum()/scale**2),
                        'topology':components_holes(actual_mask)}
        ranked=sorted(loo,key=lambda row:max(row['delta_lengths'][1:3]),reverse=True)
        for rank,row in enumerate(ranked,1): row['influence_rank']=rank
        comparisons=[]
        for row in addition:
            deletion=next(r for r in loo if r['index']==row['index'])
            delta_add=np.asarray(row['delta'])[1:3]; delta_remove=np.asarray(deletion['delta'])[1:3]
            comparisons.append({'index':row['index'],'context':row['context'],
                'add_control_lengths':row['delta_lengths'][1:3],'remove_control_lengths':deletion['delta_lengths'][1:3],
                'add_vs_negative_remove_residual_px':np.linalg.norm(delta_add+delta_remove,axis=1).tolist(),
                'add_vs_negative_remove_cosine':[float(np.dot(a,-b)/(np.linalg.norm(a)*np.linalg.norm(b))) if np.linalg.norm(a)*np.linalg.norm(b)>0 else None for a,b in zip(delta_add,delta_remove)]})
        influence=[max(r['delta_lengths'][1:3]) for r in loo]
        case={'id':identifier,'gap':list(gap),'gap_s_physical':(arc[list(gap)]/arc[-1]).tolist(),
            'physical_points':points.tolist(),'physical_length_px':float(arc[-1]),'selected_indices':selected,
            'frozen_original':full,'frozen_native_initial':native,'inserted_native_t':native_t.tolist(),
            'box':box,'baseline':rows['full'],'reduced_original':rows['reduced-original'],
            'reduced_native':rows['reduced-native'],'leave_one_out':loo,'single_add_back':addition,
            'context_comparison':comparisons,'ranked_indices':[r['index'] for r in ranked],
            'rank_correlations':{'control_vs_curve_difference':rank_correlation(influence,[r['curve_difference_from_original']['max_distance_px'] for r in loo]),
                'control_vs_reference_wrong_delta':rank_correlation(influence,[r['raster']['8']['reference_wrong_delta_px2'] for r in loo]),
                'control_vs_full_objective_delta':rank_correlation(influence,[r['full_original_objective_delta'] for r in loo])}}
        (directory/'influence.svg').write_text(profile_svg(case),encoding='utf-8')
        checkpoint.write_text(json.dumps(case,indent=2),encoding='utf-8')
        report['cases'].append(case)
        print(identifier,'LOO',len(loo),'add-back',len(addition),'all frozen',flush=True)
    source=root/'cargo-home/registry/src/index.crates.io-1949cf8c6b5b557f/flo_curves-0.3.1/src/bezier/fit.rs'
    report['original_fit_source_sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
    report['terms_probe_sha256']=hashlib.sha256(terms_probe.read_bytes()).hexdigest()
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--terms-probe',type=Path,default=Path('outputs/backend-investigation/target-fit-terms/debug/chromapath-fit-terms-probe.exe'))
    parser.add_argument('--node',default='node')
    parser.add_argument('--ids',nargs='*')
    parser.add_argument('--finalize',action='store_true')
    args=parser.parse_args()
    if args.finalize:
        result=finalize(args.output,args.node)
        print(json.dumps(result['validation']))
    else:
        run(args.root,args.output,args.terms_probe,args.node,set(args.ids) if args.ids else None)
