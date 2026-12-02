"""Diagnostic pair interactions; saved LOO states are reused, never selectors.

Only new joint deletions and the explicitly listed normal-fit contrasts run.
No backend source, fitting thresholds or production behavior is changed.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

from tools.geometry_experiment import render
from tools.geometry_fixtures import PALETTE
from tools.geometry_metrics import palette_labels
from tools.splice_arcs_decomposition import (derivative, fragment, geometry_distance,
    project_parameters, ribbon_area, svg_document)
from tools.splice_composite_context_audit import (backend_retract, binary,
    components_holes, crop_svg, only_path, path_translation, replace_command,
    svg_parts, trace_groups, values)
from tools.splice_event_budget_audit import select_records, trace_catalog
from tools.splice_frozen_weight_audit import (evaluate_fixed_objective,
    normal_solution, physical_error, point_system)
from tools.splice_pre_gap_fit_audit import handle_summary, observe
from tools.splice_resampling_audit import cubic, length_data, metric_path


# Explicit diagnostic subjects chosen from the saved profile, not runtime rules.
# Two opposite, two aligned and one high/low pair in arcs-384; no cancellation
# optimization. Remaining cases are a small comparative cohort, not a gate.
PLAN = {
 'arcs-384-phase0.5:c4:s10':[(5,9,'opposed-wide'),(7,8,'opposed-near'),
    (5,6,'aligned-near'),(9,10,'aligned-near-negative'),(5,1,'high-low-wide')],
 'arcs-192-phase0.5:c1:s13':[(5,12,'opposed-wide'),(5,6,'aligned-near'),(5,1,'high-low-wide')],
 'thin-neck-192-phase0.5:c1:s16':[(3,11,'opposed-wide'),(6,7,'aligned-near'),(6,15,'high-low-wide')],
 'curved-stroke-192-phase0.5:c3:s6':[(19,27,'opposed-wide'),(18,19,'aligned-near'),(19,1,'high-low-wide')],
 'triple-junction-384-phase0:c3:s10':[(3,4,'opposed'),(2,3,'aligned-near'),(4,1,'high-low')],
}
REAL = {'arcs-384-phase0.5:c4:s10':[(5,9),(5,1)],
 'arcs-192-phase0.5:c1:s13':[(5,1)],
 'thin-neck-192-phase0.5:c1:s16':[(6,15)],
 'curved-stroke-192-phase0.5:c3:s6':[(19,1)],
 'triple-junction-384-phase0:c3:s10':[(3,4)]}


def pair_solution(c,x,cp,xp,cq,xq):
    """Exact interaction identity; no criterion/threshold is produced."""
    alpha=np.linalg.solve(c,x)
    dp=np.linalg.solve(c-cp,x-xp)-alpha
    dq=np.linalg.solve(c-cq,x-xq)-alpha
    joint=np.linalg.solve(c-cp-cq,x-xp-xq)-alpha
    interaction=joint-dp-dq
    rhs=cq@dp+cp@dq
    inverse=np.linalg.inv(c-cp-cq)
    direct=np.diag(inverse)*rhs
    coupled=inverse@rhs-direct
    cross=np.linalg.solve(c-cp-cq,rhs)
    np.testing.assert_allclose(interaction,cross,atol=1e-9,rtol=0)
    return {'alpha':alpha.tolist(),'delta_p':dp.tolist(),'delta_q':dq.tolist(),
        'delta_joint':joint.tolist(),'delta_additive':(dp+dq).tolist(),
        'interaction_alpha':interaction.tolist(),'cross_term_prediction':cross.tolist(),
        'cross_rhs':rhs.tolist(),'joint_inverse':inverse.tolist(),
        'inverse_direct_channel':direct.tolist(),'inverse_cross_channel':coupled.tolist()}


def continuous_vector_max(controls):
    """Exact polynomial stationary candidates on [0,1], not a fit heuristic."""
    from numpy.polynomial import Polynomial as P
    a,b,c,d=np.asarray(controls)
    coefficients=np.asarray([a,3*(b-a),3*(a-2*b+c),-a+3*b-3*c+d])
    x,y=(P(coefficients[:,k]) for k in (0,1))
    squared=x*x+y*y
    roots=squared.deriv().roots()
    t=[0.,1.,*[float(r.real) for r in roots if abs(r.imag)<1e-9 and 0<r.real<1]]
    values=np.asarray([max(0.,squared(v)) for v in t])
    maximum=int(values.argmax())
    return {'max_px':float(np.sqrt(values[maximum])),'t':t[maximum],
        'stationary_candidates':t}


def curve_interaction(base,p,q,joint,sign):
    t=np.linspace(0,1,1001)
    a,b,c,d=(cubic(u,t) for u in (base,p,q,joint))
    prediction=b+c-a
    interaction=d-prediction
    tangent=derivative(base,t)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    normal=sign*np.column_stack((-tangent[:,1],tangent[:,0]))
    arc,_=length_data(a)
    return {'t':t.tolist(),'s_original_curve_arc':(arc/arc[-1]).tolist(),
        'delta_p':(b-a).tolist(),'delta_q':(c-a).tolist(),
        'delta_joint':(d-a).tolist(),'delta_additive':(prediction-a).tolist(),
        'interaction_vector':interaction.tolist(),
        'signed_normal_interaction_px':np.sum(interaction*normal,axis=1).tolist(),
        'max_same_t_interaction_px':float(np.linalg.norm(interaction,axis=1).max()),
        'continuous_max_same_t_interaction':continuous_vector_max(joint-p-q+base),
        'rms_same_t_interaction_px':float(np.sqrt(np.mean(np.sum(interaction**2,axis=1))))}


def describe(controls,base,points,parameters,gap,sign):
    result=handle_summary(controls,base)
    result['condition']=None
    objective=evaluate_fixed_objective(controls,points,parameters,gap)
    result['fixed_original_objective']=objective
    error=physical_error(controls,points,gap)
    result['physical_error']={k:v for k,v in error.items() if k not in ('physical_s','distance_px')}
    result['curve_difference']=geometry_distance(base,controls)
    cuts_a=project_parameters(base,points[list(gap)])
    cuts_b=project_parameters(controls,points[list(gap)])
    a,b=(0.,*cuts_a,1.),(0.,*cuts_b,1.)
    areas=[sign*ribbon_area(fragment(base,s,t),fragment(controls,u,v))
        for s,t,u,v in zip(a[:-1],a[1:],b[:-1],b[1:])]
    result['signed_area_regions_px2']=dict(zip(('before','gap','after'),areas))
    result['signed_area_total_px2']=sign*ribbon_area(base,controls)
    np.testing.assert_allclose(sum(areas),result['signed_area_total_px2'],atol=1e-8,rtol=0)
    result['emitted_controls']=backend_retract(controls).tolist()
    return result


def effect_summary(a,p,q,d,pred,sign):
    controls=[np.asarray(r['controls']) for r in (a,p,q,d,pred)]
    interaction=controls[3]-controls[1]-controls[2]+controls[0]
    wrapped=lambda angles: np.arctan2(np.sin(angles),np.cos(angles))
    angles=[np.asarray(r['handle_angles_rad']) for r in (a,p,q,d)]
    da,dp,dq=wrapped(angles[3]-angles[0]),wrapped(angles[1]-angles[0]),wrapped(angles[2]-angles[0])
    lengths=[np.asarray(r['handle_lengths']) for r in (a,p,q,d)]
    result={'control_interaction_vectors':interaction.tolist(),
        'control_interaction_lengths_px':np.linalg.norm(interaction,axis=1).tolist(),
        'handle_length_interaction_px':(lengths[3]-lengths[1]-lengths[2]+lengths[0]).tolist(),
        'handle_length_delta_predicted':(lengths[1]+lengths[2]-2*lengths[0]).tolist(),
        'handle_length_delta_actual':(lengths[3]-lengths[0]).tolist(),
        'handle_direction_delta_predicted_rad':wrapped(dp+dq).tolist(),
        'handle_direction_delta_actual_rad':da.tolist(),
        'predicted_curve_handle_directions_rad':pred['handle_angles_rad'],
        'handle_direction_interaction_rad':wrapped(da-dp-dq).tolist(),
        'area_interaction_px2':d['signed_area_total_px2']-p['signed_area_total_px2']-q['signed_area_total_px2'],
        'area_joint_minus_predicted_curve_px2':d['signed_area_total_px2']-pred['signed_area_total_px2'],
        'area_of_predicted_curve_minus_sum_px2':pred['signed_area_total_px2']-p['signed_area_total_px2']-q['signed_area_total_px2'],
        'profile':curve_interaction(*controls[:4],sign),
        'actual_vs_additive_curve':geometry_distance(controls[4],controls[3])}
    for scale in ('4','8'):
        fields=('path_lost_px2','path_added_px2','reference_wrong_delta_px2','rgb_changed_px2')
        result.setdefault('raster_interaction',{})
        result['raster_interaction'][scale]={f:d['raster'][scale][f]-p['raster'][scale][f]-q['raster'][scale][f] for f in fields}
        result['raster_interaction'][scale]['reference_joint_minus_predicted_curve_px2']=d['raster'][scale]['reference_wrong_px2']-pred['raster'][scale]['reference_wrong_px2']
    return result


def finalize(output):
    """Enrich already measured states; never repeat fitting or rendering."""
    report=json.loads((output/'report.json').read_text())
    for case in report['cases']:
        states=case['states']; full=case['frozen_original']; sign=case['area_sign']
        for name,row in states.items():
            if 'pred-' in name:
                kind='additive_geometry_counterfactual'
            elif name.endswith('-helper'):
                kind='original_generate_bezier_guard_output'
            elif name.startswith('real-'):
                kind='actual_normal_fit_consumed_by_existing_backend'
            elif name=='A':
                kind='saved_original_fit'
            else:
                kind='formal_frozen_normal_equation_solution'
            row['solution_kind']=kind
        for pair in case['pairs']:
            p,q=pair['pair']; key=f'joint-{p}-{q}'
            cp,xp=point_system(full['point_terms'][p]); cq,xq=point_system(full['point_terms'][q])
            pair['mathematics']=pair_solution(np.asarray(full['C']),np.asarray(full['X']),cp,xp,cq,xq)
            pair['mathematics'].update({'C_p':cp.tolist(),'X_p':xp.tolist(),'C_q':cq.tolist(),'X_q':xq.tolist()})
            pair['frozen']=effect_summary(states['A'],states[f'loo-{p}'],states[f'loo-{q}'],states[key],states[f'pred-{p}-{q}'],sign)
            if 'real' in pair:
                pair['real']=effect_summary(states['A'],states[f'real-p-{p}'],states[f'real-q-{q}'],states[f'real-joint-{p}-{q}'],states[f'real-pred-{p}-{q}'],sign)
        directory=output/case['id'].replace(':','_')
        (directory/'report.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
    report['source_sha256']=hashlib.sha256(Path('tools/splice_pair_weight_audit.py').read_bytes()).hexdigest()
    report['validation']={'frozen_pairs':sum(len(c['pairs']) for c in report['cases']),
        'normal_pairs':sum('real' in p for c in report['cases'] for p in c['pairs']),
        'geometry_states':sum(len(c['states']) for c in report['cases']),
        'local_rasters':sum(len(r['raster']) for c in report['cases'] for r in c['states'].values()),
        'all_local_coverage_topology_preserved':all(r['raster'][k]['coverage'] and r['raster'][k]['topology']==dict(components=1,holes=0) for c in report['cases'] for r in c['states'].values() for k in ('4','8')),
        'normal_split_cases':[(c['id'],n) for c in report['cases'] for n,r in c['states'].items() if len(r.get('actual_returned_curves',[]))>1]}
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    # Readable scalar/vector report; dense point profiles remain in report.json.
    compact=deepcopy(report)
    for case in compact['cases']:
        for pair in case['pairs']:
            for mode in ('frozen','real'):
                if mode not in pair: continue
                profile=pair[mode]['profile']
                pair[mode]['profile']={k:v for k,v in profile.items() if not isinstance(v,list)}
    (output/'summary.json').write_text(json.dumps(compact,indent=2),encoding='utf-8')
    return report


def run(root,previous,output,probe,node):
    output.mkdir(parents=True,exist_ok=True)
    catalog,_,_=trace_catalog(root)
    records={r['id']:r for r in select_records(root,catalog)}
    report={'cases':[],'method':'Frozen joint deletion vs saved individual deletions; normal fit contrasts separate. Diagnostic pairs, never a selector.'}
    for identifier,pairs in PLAN.items():
        directory=output/identifier.replace(':','_'); directory.mkdir(exist_ok=True)
        checkpoint=directory/'report.json'
        if checkpoint.exists():
            report['cases'].append(json.loads(checkpoint.read_text()))
            print(identifier,'reused completed pair audit',flush=True)
            continue
        saved=json.loads((previous/identifier.replace(':','_')/'report.json').read_text())
        points=np.asarray(saved['physical_points']); gap=saved['gap']
        full=saved['frozen_original']; base=np.asarray(saved['baseline']['controls'])
        loo={r['index']:r for r in saved['leave_one_out']}
        arc,_=length_data(points)
        probe_jobs={}; retained={}
        for p,q,_ in pairs:
            name=f'joint-{p}-{q}'
            indices=[i for i in range(len(points)) if i not in (p,q)]
            retained[name]=indices
            probe_jobs[name]=(points[indices],full['tangents'],np.asarray(full['t'])[indices])
        for p,q in REAL[identifier]:
            for label,removed in ((f'real-p-{p}',(p,)),(f'real-q-{q}',(q,)),(f'real-joint-{p}-{q}',(p,q))):
                indices=[i for i in range(len(points)) if i not in removed]
                retained[label]=indices
                probe_jobs[label]=(points[indices],None,None)
        captured=directory/'observations.json'
        if captured.exists():
            observed=json.loads(captured.read_text())
            assert observed.keys()==probe_jobs.keys()
        else:
            observed=observe(probe,probe_jobs)
            captured.write_text(json.dumps(observed,indent=2),encoding='utf-8')
        record=records[identifier]
        stem=root/'junction-representation-decisions-forward-zero'/record['family']/record['case']/'curvature-back'
        source=stem.with_suffix('.svg').read_text(); paths,parts=svg_parts(source)
        part=parts[record['contour']]; trace=trace_groups(stem.with_suffix('.jsonl'))[record['contour']]['fits'][record['segment']]
        offset=values(part[2][record['segment']].group())[:2]-np.asarray(trace['controls'])[1]
        displacement=offset+path_translation(paths[part[0]])
        first=next(r for r in saved['leave_one_out'] if abs(r['raw_area_total_px2'])>1e-12)
        sign=first['raw_area_total_px2']/ribbon_area(base,np.asarray(first['controls']))
        np.testing.assert_allclose(abs(sign),1.,atol=1e-8,rtol=0)
        rows={'A':describe(base,base,points,full['t'],gap,sign)}
        rows['A']['observation']=full
        rows['A']['condition']=float(np.linalg.cond(full['C']))
        for i in sorted({v for p,q,_ in pairs for v in (p,q)}):
            name=f'loo-{i}'; r=loo[i]
            rows[name]=describe(np.asarray(r['controls']),base,points,full['t'],gap,sign)
            rows[name]['observation']=r['observer']; rows[name]['reused_saved_loo']=True
            rows[name]['condition']=float(np.linalg.cond(r['observer']['C']))
            if r['observer']['fallback']:
                rows[f'{name}-helper']=describe(np.asarray(r['observer']['initial_controls']),base,points,full['t'],gap,sign)
        mathematics={}
        for name,o in observed.items():
            if name.startswith('joint-'):
                p,q=map(int,name.split('-')[1:])
                cp,xp=point_system(full['point_terms'][p]); cq,xq=point_system(full['point_terms'][q])
                c,x=np.asarray(full['C']),np.asarray(full['X'])
                mathematics[name]=pair_solution(c,x,cp,xp,cq,xq)
                np.testing.assert_allclose(o['C'],c-cp-cq,atol=1e-12,rtol=0)
                np.testing.assert_allclose(o['X'],x-xp-xq,atol=1e-10,rtol=0)
                assert o['t']==probe_jobs[name][2].tolist() and o['tangents']==full['tangents']
                assert o['unconstrained_fit_skipped'] and not o['actual_controls']
                alpha,controls=normal_solution(o,points[[0,-1]])
                mathematics[name].update({'C_p':cp.tolist(),'X_p':xp.tolist(),'C_q':cq.tolist(),'X_q':xq.tolist()})
                np.testing.assert_allclose(alpha-np.asarray(full['alpha']),mathematics[name]['delta_joint'],atol=1e-9,rtol=0)
                if not o['fallback']:
                    np.testing.assert_allclose(controls,o['initial_controls'],atol=1e-9,rtol=0)
                predicted=np.asarray(loo[p]['controls'])+np.asarray(loo[q]['controls'])-base
                rows[f'pred-{p}-{q}']=describe(predicted,base,points,full['t'],gap,sign)
                if o['fallback']:
                    rows[f'{name}-helper']=describe(np.asarray(o['initial_controls']),base,points,full['t'],gap,sign)
            else:
                assert not o['unconstrained_fit_skipped'] and o['actual_controls']
                # Match existing smooth.rs consumption, while preserving the
                # complete returned multi-curve fit as separate diagnostic data.
                controls=np.asarray([points[0],*np.asarray(o['actual_controls'][0])[1:3],points[-1]])
                alpha,formal=normal_solution(o,points[[0,-1]])
                rows.setdefault('real-A',deepcopy(rows['A']))
            rows[name]=describe(controls,base,points,full['t'],gap,sign)
            rows[name]['observation']=o
            rows[name]['condition']=float(np.linalg.cond(o['C']))
            if name.startswith('real-'):
                rows[name]['actual_returned_curves']=o['actual_controls']
                rows[name]['complete_fit_metrics']=metric_path(np.asarray(o['actual_controls']),points)
                rows[name]['initial_formal_controls']=formal.tolist()
                rows[name]['initial_formal_alpha']=alpha.tolist()
                rows[name]['backend_consumption']='first returned controls, original outer endpoints, existing retraction'
        for p,q in REAL[identifier]:
            predicted=np.asarray(rows[f'real-p-{p}']['controls'])+np.asarray(rows[f'real-q-{q}']['controls'])-base
            rows[f'real-pred-{p}-{q}']=describe(predicted,base,points,full['t'],gap,sign)
        cloud=np.vstack([cubic(np.asarray(r['emitted_controls']),np.linspace(0,1,257)) for r in rows.values()])+displacement
        size=np.asarray([int(ET.fromstring(source).attrib[k]) for k in ('width','height')])
        low=np.maximum(np.floor(cloud.min(axis=0)-8).astype(int),0)
        high=np.minimum(np.ceil(cloud.max(axis=0)+8).astype(int),size)
        box=[*map(int,low),*map(int,high-low)]
        render_jobs=[]
        for name,row in rows.items():
            svg=crop_svg(replace_command(source,paths,part,record['segment'],np.asarray(row['emitted_controls']),offset),box)
            new_paths,new_parts=svg_parts(svg)
            assert all(a.attrib==b.attrib for i,(a,b) in enumerate(zip(paths,new_paths)) if i!=part[0])
            assert all(a[1].group()==b[1].group() for i,(a,b) in enumerate(zip(parts,new_parts)) if i!=record['contour'])
            assert all(a.group()==b.group() for i,(a,b) in enumerate(zip(part[2],new_parts[record['contour']][2])) if i!=record['segment'])
            coverage=deepcopy(new_paths)
            for path in coverage: path.set('fill','#000000')
            for kind,text in (('final',svg),('path',only_path(svg,part[0])),('coverage',svg_document(coverage,box))):
                path=directory/f'{name}-{kind}.svg'; path.write_text(text,encoding='utf-8')
                for scale in (4,8):
                    render_jobs.append(dict(input=str(path.resolve()),output=str((directory/f'{name}-{kind}-{scale}x.png').resolve()),scale=scale))
            row['raster']={}
        for scale in (4,8):
            render_jobs.append(dict(input=str((root/record['family']/record['case']/'reference.svg').resolve()),output=str((directory/f'reference-{scale}x.png').resolve()),scale=scale))
        render(node,directory,'pair-weight',render_jobs)
        for scale in (4,8):
            x,y,w,h=box
            ref=np.asarray(Image.open(directory/f'reference-{scale}x.png').convert('RGB'))[y*scale:(y+h)*scale,x*scale:(x+w)*scale]
            labels=palette_labels(ref,PALETTE)
            baseline_rgb=np.asarray(Image.open(directory/f'A-final-{scale}x.png').convert('RGB'))
            baseline_mask=binary(directory/f'A-path-{scale}x.png')
            baseline_wrong=palette_labels(baseline_rgb,PALETTE)!=labels
            for name,row in rows.items():
                rgb=np.asarray(Image.open(directory/f'{name}-final-{scale}x.png').convert('RGB'))
                mask=binary(directory/f'{name}-path-{scale}x.png')
                changed=np.any(rgb!=baseline_rgb,axis=2)
                wrong=palette_labels(rgb,PALETTE)!=labels
                row['raster'][str(scale)]={'path_lost_px2':float((baseline_mask&~mask).sum()/scale**2),
                    'path_added_px2':float((mask&~baseline_mask).sum()/scale**2),
                    'path_hidden_px2':float(((mask^baseline_mask)&~changed).sum()/scale**2),
                    'rgb_changed_px2':float(changed.sum()/scale**2),
                    'reference_wrong_px2':float(wrong.sum()/scale**2),
                    'reference_wrong_delta_px2':float((wrong.sum()-baseline_wrong.sum())/scale**2),
                    'coverage':bool(np.all(binary(directory/f'{name}-coverage-{scale}x.png'))),
                    'topology':components_holes(mask)}
        contrasts=[]
        for p,q,category in pairs:
            name=f'joint-{p}-{q}'
            detail={'pair':[p,q],'category':category,'s':[float(arc[i]/arc[-1]) for i in (p,q)],
                'arc_distance_px':float(abs(arc[p]-arc[q])),'arc_distance_normalized':float(abs(arc[p]-arc[q])/arc[-1]),
                'individual_ranks':[loo[i]['influence_rank'] for i in (p,q)],
                'individual_alpha_cosine':float(np.dot(loo[p]['alpha_delta'],loo[q]['alpha_delta'])/(np.linalg.norm(loo[p]['alpha_delta'])*np.linalg.norm(loo[q]['alpha_delta']))),
                'mathematics':mathematics[name],
                'frozen':effect_summary(rows['A'],rows[f'loo-{p}'],rows[f'loo-{q}'],rows[name],rows[f'pred-{p}-{q}'],sign)}
            if (p,q) in REAL[identifier]:
                detail['real']=effect_summary(rows['A'],rows[f'real-p-{p}'],rows[f'real-q-{q}'],rows[f'real-joint-{p}-{q}'],rows[f'real-pred-{p}-{q}'],sign)
                detail['real_minus_frozen_interaction_vectors']=(np.asarray(detail['real']['control_interaction_vectors'])-np.asarray(detail['frozen']['control_interaction_vectors'])).tolist()
            contrasts.append(detail)
        case={'id':identifier,'gap':gap,'box':box,'area_sign':sign,'frozen_original':full,
            'points':points.tolist(),'states':rows,'pairs':contrasts}
        (directory/'report.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
        report['cases'].append(case)
        (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(identifier,'pairs',len(pairs),'normal pairs',len(REAL[identifier]),flush=True)
    report['source_sha256']=hashlib.sha256(Path('tools/splice_pair_weight_audit.py').read_bytes()).hexdigest()
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    parser.add_argument('--previous',type=Path,default=Path('outputs/backend-investigation/splice-frozen-weight'))
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--probe',type=Path,default=Path('outputs/backend-investigation/target-fit-terms/debug/chromapath-fit-terms-probe.exe'))
    parser.add_argument('--node',default='node')
    parser.add_argument('--finalize',action='store_true')
    args=parser.parse_args()
    if args.finalize: finalize(args.output)
    else: run(args.root,args.previous,args.output,args.probe,args.node)
