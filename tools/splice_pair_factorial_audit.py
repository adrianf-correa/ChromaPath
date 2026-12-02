"""Local 2x2 tangent/parameter audit for the saved arcs-384 P5/P1 pair.

Reuses six saved fits and exact aliases; only four missing cross fits run.
Diagnostic subjects and numerical tolerances are not production rules.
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
from tools.splice_arcs_decomposition import derivative, svg_document
from tools.splice_composite_context_audit import (binary, components_holes,
    crop_svg, only_path, path_translation, replace_command, svg_parts, trace_groups, values)
from tools.splice_pair_weight_audit import continuous_vector_max, describe
from tools.splice_pre_gap_fit_audit import observe
from tools.splice_resampling_audit import cubic, length_data


REGIMES=('00','10','01','11')
REMOVALS={'P5':(5,),'P1':(1,),'P5P1':(5,1)}
SAVED={'P5':('loo-5','real-p-5'),'P1':('loo-1','real-q-1'),
       'P5P1':('joint-5-1','real-joint-5-1')}
CASE='arcs-384-phase0.5_c4_s10'


def factorial(values):
    a,b,c,d=(np.asarray(values[k],dtype=float) for k in REGIMES)
    t,p,m,total=b-a,c-a,d-b-c+a,d-a
    np.testing.assert_allclose(t+p+m,total,atol=1e-11,rtol=0)
    return {k:v.tolist() for k,v in zip(('base','tangent','parameter','mixed','total'),(a,t,p,m,total))}


def signature(points,tangents,parameters):
    return tuple(np.asarray(points).ravel()),tuple(np.asarray(tangents).ravel()),tuple(parameters)


def parameter_change(points,indices,original,native):
    arc,_=length_data(points); new_arc,_=length_data(points[indices])
    loss=arc[-1]-new_arc[-1]; prefix_loss=arc[indices]-new_arc
    delta=np.asarray(native)-np.asarray(original)[indices]
    predicted=(arc[indices]*loss-arc[-1]*prefix_loss)/(arc[-1]*new_arc[-1])
    np.testing.assert_allclose(delta,predicted,atol=5e-16,rtol=0)
    rows=[dict(index=i,original=float(original[i]),native=float(native[j]),delta=float(delta[j]),
               prefix_chord_loss_px=float(prefix_loss[j])) for j,i in enumerate(indices)]
    maximum=int(np.argmax(abs(delta)))
    return {'original_length_px':float(arc[-1]),'native_length_px':float(new_arc[-1]),
        'total_chord_loss_px':float(loss),'max_abs_delta':float(abs(delta[maximum])),
        'max_delta_index':indices[maximum],'changed_indices':[r['index'] for r in rows if r['delta']!=0],
        'rows':rows,'delta_from_chord_formula':predicted.tolist()}


def vector_profile(delta,base,sign):
    u=np.linspace(0,1,1001); field=cubic(np.asarray(delta),u)
    tangent=derivative(base,u); tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    normal=sign*np.column_stack((-tangent[:,1],tangent[:,0]))
    arc,_=length_data(cubic(base,u))
    return {'u':u.tolist(),'s_original_curve':(arc/arc[-1]).tolist(),
        'vector_px':field.tolist(),'normal_px':np.sum(field*normal,axis=1).tolist(),
        'continuous_same_u_max':continuous_vector_max(delta)}


def measurements(row):
    return {'controls':row['controls'],'handle_lengths':row['handle_lengths'],
        'handle_angles_rad':row['handle_angles_rad'],'area_px2':row['signed_area_total_px2'],
        'area_regions_px2':[row['signed_area_regions_px2'][k] for k in ('before','gap','after')],
        'curve_bidirectional_max_px':row['curve_difference']['bidirectional_max_px'],
        'physical_rms_px':row['physical_error']['rms_distance_px'],
        'physical_max_px':row['physical_error']['max_distance_px'],
        'raster_wrong_8x_px2':row['raster']['8']['reference_wrong_px2']}


def decompose(rows,base,sign):
    metrics={k:measurements(v) for k,v in rows.items()}
    result={name:factorial({k:m[name] for k,m in metrics.items()}) for name in metrics['00']}
    result['profiles']={k:vector_profile(np.asarray(result['controls'][k]),base,sign)
        for k in ('tangent','parameter','mixed','total')}
    # Vector effects add exactly. Norms/maxima do not; retain both explicitly.
    result['control_effect_norms']={k:np.linalg.norm(result['controls'][k],axis=1).tolist()
        for k in ('tangent','parameter','mixed','total')}
    return result


def run(root,output,probe,node):
    output.mkdir(parents=True,exist_ok=True)
    if (output/'report.json').exists():
        raise FileExistsError('Completed factorial audit already exists; preserve its evidence.')
    previous=root/'splice-pair-weight'/CASE
    saved=json.loads((previous/'report.json').read_text())
    points=np.asarray(saved['points']); full=saved['frozen_original']
    base=np.asarray(saved['states']['A']['controls']); gap=saved['gap']; sign=saved['area_sign']
    box=saved['box']; rows={}; sources={}; jobs={}; indices_by_removal={}
    for removal,removed in REMOVALS.items():
        indices=[i for i in range(len(points)) if i not in removed]
        indices_by_removal[removal]=indices
        old,native=(saved['states'][n] for n in SAVED[removal])
        pool={signature(points[indices],r['observation']['tangents'],r['observation']['t']):(r,n)
              for r,n in zip((old,native),SAVED[removal])}
        for regime in REGIMES:
            name=f'{removal}-{regime}'
            tangents=(old,native)[int(regime[0])]['observation']['tangents']
            parameters=(old,native)[int(regime[1])]['observation']['t']
            key=signature(points[indices],tangents,parameters)
            if key in pool:
                row,prior_name=pool[key]
                rows[name]=deepcopy(row); rows[name]['reuse_origin']=prior_name
                sources[name]=(previous,prior_name)
            else:
                jobs[name]=(points[indices],tangents,parameters)
    capture=output/'cross-observations.json'
    observed=json.loads(capture.read_text()) if capture.exists() else observe(probe,jobs)
    assert observed.keys()==jobs.keys()
    if not capture.exists(): capture.write_text(json.dumps(observed,indent=2),encoding='utf-8')
    for name,o in observed.items():
        assert o['unconstrained_fit_skipped'] and not o['actual_controls']
        assert o['t']==list(jobs[name][2]) and o['tangents']==jobs[name][1]
        row=describe(np.asarray(o['initial_controls']),base,points,full['t'],gap,sign)
        row['observation']=o; row['condition']=float(np.linalg.cond(o['C']))
        row['reuse_origin']=None; rows[name]=row; sources[name]=(output,name)
    for name,row in rows.items():
        o=row['observation']
        assert not o['fallback'] and o['initial_error']<=10 and not o['would_reparameterize'] and not o['would_split_after_initial']
        np.testing.assert_allclose(row['controls'],o['initial_controls'],atol=1e-10,rtol=0)
        np.testing.assert_allclose(np.asarray(row['controls'])[[0,-1]],points[[0,-1]],atol=0,rtol=0)
        np.testing.assert_allclose(row['emitted_controls'],row['controls'],atol=1e-12,rtol=0)
        if o['actual_controls']:
            assert len(o['actual_controls'])==1
            np.testing.assert_allclose(o['actual_controls'][0],row['controls'],atol=1e-10,rtol=0)
    stem=root/'junction-representation-decisions-forward-zero'/'geometry'/'arcs-384-phase0.5'/'curvature-back'
    # Resolve the established diagnostic context from the existing trace catalog.
    from tools.splice_event_budget_audit import select_records, trace_catalog
    catalog,_,_=trace_catalog(root)
    record=next(r for r in select_records(root,catalog) if r['id']==saved['id'])
    stem=root/'junction-representation-decisions-forward-zero'/record['family']/record['case']/'curvature-back'
    source=stem.with_suffix('.svg').read_text(); paths,parts=svg_parts(source); part=parts[record['contour']]
    trace=trace_groups(stem.with_suffix('.jsonl'))[record['contour']]['fits'][record['segment']]
    offset=values(part[2][record['segment']].group())[:2]-np.asarray(trace['controls'])[1]
    displacement=offset+path_translation(paths[part[0]])
    render_jobs=[]
    for name in observed:
        row=rows[name]; controls=np.asarray(row['emitted_controls'])
        cloud=cubic(controls,np.linspace(0,1,1025))+displacement
        # Reuse the prior crop and its already rendered controls/reference.
        assert np.all(cloud.min(axis=0)>np.asarray(box[:2])+1)
        assert np.all(cloud.max(axis=0)<np.asarray(box[:2])+box[2:]-1)
        svg=crop_svg(replace_command(source,paths,part,record['segment'],controls,offset),box)
        new_paths,new_parts=svg_parts(svg)
        assert all(a.attrib==b.attrib for i,(a,b) in enumerate(zip(paths,new_paths)) if i!=part[0])
        assert all(a[1].group()==b[1].group() for i,(a,b) in enumerate(zip(parts,new_parts)) if i!=record['contour'])
        assert all(a.group()==b.group() for i,(a,b) in enumerate(zip(part[2],new_parts[record['contour']][2])) if i!=record['segment'])
        coverage=deepcopy(new_paths)
        for path in coverage: path.set('fill','#000000')
        for kind,text in (('final',svg),('path',only_path(svg,part[0])),('coverage',svg_document(coverage,box))):
            path=output/f'{name}-{kind}.svg'; path.write_text(text,encoding='utf-8')
            for scale in (4,8):
                render_jobs.append(dict(input=str(path.resolve()),output=str((output/f'{name}-{kind}-{scale}x.png').resolve()),scale=scale))
    render(node,output,'factorial-crosses',render_jobs)
    for scale in (4,8):
        x,y,w,h=box
        ref=np.asarray(Image.open(previous/f'reference-{scale}x.png').convert('RGB'))[y*scale:(y+h)*scale,x*scale:(x+w)*scale]
        labels=palette_labels(ref,PALETTE)
        rgb0=np.asarray(Image.open(previous/f'A-final-{scale}x.png').convert('RGB'))
        mask0=binary(previous/f'A-path-{scale}x.png'); wrong0=palette_labels(rgb0,PALETTE)!=labels
        for name in observed:
            rgb=np.asarray(Image.open(output/f'{name}-final-{scale}x.png').convert('RGB'))
            mask=binary(output/f'{name}-path-{scale}x.png'); changed=np.any(rgb!=rgb0,axis=2)
            wrong=palette_labels(rgb,PALETTE)!=labels
            rows[name].setdefault('raster',{})[str(scale)]={'path_lost_px2':float((mask0&~mask).sum()/scale**2),
                'path_added_px2':float((mask&~mask0).sum()/scale**2),'path_hidden_px2':float(((mask^mask0)&~changed).sum()/scale**2),
                'rgb_changed_px2':float(changed.sum()/scale**2),'reference_wrong_px2':float(wrong.sum()/scale**2),
                'reference_wrong_delta_px2':float((wrong.sum()-wrong0.sum())/scale**2),
                'coverage':bool(np.all(binary(output/f'{name}-coverage-{scale}x.png'))),'topology':components_holes(mask)}
    decompositions={}; parameters={}; tangent_info={}; systems={}
    for removal,indices in indices_by_removal.items():
        group={k:rows[f'{removal}-{k}'] for k in REGIMES}
        decompositions[removal]=decompose(group,base,sign)
        parameters[removal]=parameter_change(points,indices,full['t'],group['11']['observation']['t'])
        old=np.asarray(full['tangents']); new=np.asarray(group['11']['observation']['tangents'])
        tangent_info[removal]={'original':old.tolist(),'native':new.tolist(),
            'angle_delta_rad':np.arctan2(old[:,0]*new[:,1]-old[:,1]*new[:,0],np.sum(old*new,axis=1)).tolist(),
            'norm_delta':(np.linalg.norm(new,axis=1)-np.linalg.norm(old,axis=1)).tolist(),
            'original_support_indices':[1,len(points)-2],'native_support_indices':[indices[1],indices[-2]]}
        vectors=np.asarray([points[indices[1]]-points[0],points[indices[-2]]-points[-1]])
        vectors/=np.linalg.norm(vectors,axis=1)[:,None]
        np.testing.assert_allclose(new,vectors,atol=2e-15,rtol=0)
        systems[removal]={field:factorial({k:group[k]['observation'][field] for k in REGIMES}) for field in ('C','X','alpha','point_terms')}
        np.testing.assert_allclose(np.sum(np.asarray(systems[removal]['point_terms']['parameter']),axis=0),
            [systems[removal]['C']['parameter'][0][0],systems[removal]['C']['parameter'][0][1],systems[removal]['C']['parameter'][1][1],*systems[removal]['X']['parameter']],atol=1e-11,rtol=0)
    baseline=measurements(saved['states']['A']); pair={}
    for regime in REGIMES:
        group={r:measurements(rows[f'{r}-{regime}']) for r in REMOVALS}
        pair[regime]={field:(np.asarray(group['P5P1'][field])-group['P5'][field]-group['P1'][field]+baseline[field]).tolist() for field in baseline}
        pair[regime]['control_norms']=np.linalg.norm(pair[regime]['controls'],axis=1).tolist()
        pair[regime]['profile']=vector_profile(np.asarray(pair[regime]['controls']),base,sign)
    amplification={field:factorial({k:pair[k][field] for k in REGIMES}) for field in baseline}
    amplification['profiles']={k:vector_profile(np.asarray(amplification['controls'][k]),base,sign) for k in ('tangent','parameter','mixed','total')}
    amplification['projected_on_original_handle_axes']={k:[float(np.dot(np.asarray(amplification['controls'][k])[j+1],np.asarray(full['tangents'])[j])) for j in (0,1)] for k in ('base','tangent','parameter','mixed','total')}
    for field in baseline:
        for effect in ('tangent','parameter','mixed','total'):
            expected=np.asarray(decompositions['P5P1'][field][effect])-decompositions['P5'][field][effect]-decompositions['P1'][field][effect]
            np.testing.assert_allclose(amplification[field][effect],expected,atol=1e-10,rtol=0)
    for name,row in rows.items():
        directory,label=sources[name]
        row['render_source']={'directory':str(directory),'stem':label}
        row['curve_profile_from_original']=vector_profile(np.asarray(row['controls'])-base,base,sign)
    report={'case':saved['id'],'pair':[5,1],'points':points.tolist(),'box':box,'original':saved['states']['A'],
        'states':rows,'decompositions':decompositions,'parameter_changes':parameters,
        'tangent_changes':tangent_info,'system_changes':systems,'pair_interactions':pair,'amplification':amplification,
        'validation':{'new_fits':len(jobs),'logical_states':len(rows),'reused_logical_states':len(rows)-len(jobs),
            'second_pair_tested':False,'all_guards_inactive':True,'all_local_coverage_topology_preserved':all(r['raster'][k]['coverage'] and r['raster'][k]['topology']==dict(components=1,holes=0) for r in rows.values() for k in ('4','8'))},
        'source_sha256':hashlib.sha256(Path('tools/splice_pair_factorial_audit.py').read_bytes()).hexdigest(),
        'prior_report_sha256':hashlib.sha256((previous/'report.json').read_bytes()).hexdigest()}
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    def compact(value):
        if isinstance(value,dict): return {k:compact(v) for k,v in value.items() if k not in ('u','s_original_curve','vector_px','normal_px')}
        if isinstance(value,list): return [compact(v) for v in value]
        return value
    (output/'summary.json').write_text(json.dumps(compact(report),indent=2),encoding='utf-8')
    print(json.dumps(report['validation']))
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--probe',type=Path,default=Path('outputs/backend-investigation/target-fit-terms/debug/chromapath-fit-terms-probe.exe'))
    p.add_argument('--node',default='node')
    args=p.parse_args(); run(args.root,args.output,args.probe,args.node)
