"""Pre-selection endpoint tangent oracle on six saved subarcs; no production hook."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import cv2
import numpy as np
from PIL import Image

from tools.geometry_experiment import render
from tools.geometry_fixtures import PALETTE
from tools.geometry_metrics import geometry_metrics, palette_labels
from tools.local_split_fixtures import SCENES, GUARD_SCENES
from tools.local_split_metrics import topology
from tools.splice_arcs_decomposition import ribbon_area, svg_document
from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_composite_context_audit import (backend_retract, binary, components_holes,
    crop_svg, only_path, path_translation, replace_command, svg_parts, trace_groups, values)
from tools.splice_event_budget_audit import select_records, trace_catalog
from tools.splice_frozen_weight_audit import COHORT, physical_error
from tools.splice_pair_algebra_audit import baseline_hashes
from tools.splice_pair_weight_audit import describe
from tools.splice_pre_gap_fit_audit import observe
from tools.splice_resampling_audit import cubic, distances_to_polyline, length_data, subdivide


MODES = ('start','end','both')


def physical_arc(cycle, start, end, witnesses):
    """Recover a physical subarc by endpoints and interior geometry, not list origin."""
    cycle = np.asarray(cycle)
    if np.array_equal(cycle[0],cycle[-1]): cycle = cycle[:-1]
    matches = np.flatnonzero(np.all(cycle == start,axis=1))
    candidates = []
    for index in matches:
        for step in (1,-1):
            chain = [cycle[index]]
            for offset in range(1,len(cycle)):
                point = cycle[(index+step*offset)%len(cycle)]; chain.append(point)
                if np.array_equal(point,end):
                    if np.max(distances_to_polyline(witnesses,np.asarray(chain))[0]) < 1e-9:
                        candidates.append(geometric_vertices(np.asarray(chain)))
                    break
    if not candidates: raise AssertionError('physical endpoint/witness arc absent')
    for candidate in candidates[1:]:
        np.testing.assert_allclose(candidate,candidates[0],atol=1e-9,rtol=0)
    return candidates[0]


def endpoint_tangents(points):
    vectors = np.asarray([points[1]-points[0],points[-2]-points[-1]])
    return vectors/np.linalg.norm(vectors,axis=1)[:,None]


def tangent_choice(original, native, mode):
    result = np.asarray(native).copy()
    if mode in ('start','both'): result[0] = original[0]
    if mode in ('end','both'): result[1] = original[1]
    return result


def query_key(points,tangents,parameters):
    data = [np.asarray(x).tolist() for x in (points,tangents,parameters)]
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()


def fit_queries(probe, directory, queries, seeds):
    capture = directory/'observations.json'
    cache = json.loads(capture.read_text()) if capture.exists() else {}
    for points,tangents,parameters,observation,origin in seeds:
        key = query_key(points,tangents,parameters)
        cache.setdefault(key,{'observation':observation,'origin':origin})
    names = {name:query_key(*job) for name,job in queries.items()}
    jobs = {names[name]:job for name,job in queries.items() if names[name] not in cache}
    if jobs:
        for key,observation in observe(probe,jobs).items():
            cache[key] = {'observation':observation,'origin':'new oracle helper query',
                'points':np.asarray(jobs[key][0]).tolist()}
    capture.write_text(json.dumps(cache,indent=2),encoding='utf-8')
    result = {}
    for name,key in names.items():
        observation = cache[key]['observation']
        np.testing.assert_array_equal(observation['t'],queries[name][2])
        np.testing.assert_array_equal(observation['tangents'],queries[name][1])
        if observation['would_split_after_initial'] or observation['would_reparameterize']:
            raise AssertionError('Oracle needs recursive fitting; do not pass off initial helper as final fit.')
        result[name] = observation
    return result,len(jobs)


def label_metrics(reference, actual, scale):
    contacts = {}
    for a,b in ((0,1),(0,2),(1,2)):
        horizontal = ((actual[:,:-1]==a)&(actual[:,1:]==b)) | ((actual[:,:-1]==b)&(actual[:,1:]==a))
        vertical = ((actual[:-1]==a)&(actual[1:]==b)) | ((actual[:-1]==b)&(actual[1:]==a))
        contacts[f'{a}-{b}'] = float((horizontal.sum()+vertical.sum())/scale)
    return {'mismatch_px2':float(np.count_nonzero(reference!=actual)/scale**2),
        'gaps_px2':float(np.count_nonzero((reference!=0)&(actual==0))/scale**2),
        'intrusions_px2':float(np.count_nonzero((reference==0)&(actual!=0))/scale**2),
        'per_color':{str(i):{'lost_px2':float(np.count_nonzero((reference==i)&(actual!=i))/scale**2),
            'added_px2':float(np.count_nonzero((reference!=i)&(actual==i))/scale**2)} for i in (1,2)},
        'topology':topology(actual), 'contacts_grid_length_px':contacts}


def run_case(root, output, case, record, probe, node, pre_gap):
    directory = output/case['id'].replace(':','_'); directory.mkdir(parents=True,exist_ok=True)
    checkpoint = directory/'report.json'
    if checkpoint.exists(): return json.loads(checkpoint.read_text())
    points = np.asarray(case['physical_points']); selected = case['selected_indices']; reduced = points[selected]
    old,native = case['frozen_original'],case['frozen_native_initial']
    seeds = [(reduced,native['tangents'],native['t'],native,'saved native initial selection')]
    if case['id'] in pre_gap:
        prior = pre_gap[case['id']]
        for bits,o in prior['mechanism_interventions']['B->D']['observer'].items():
            if bits[-1]=='0':
                seeds.append((reduced,o['tangents'],o['t'],o,'saved B->D '+bits))
    queries = {name:(reduced,tangent_choice(old['tangents'],native['tangents'],name),native['t']) for name in MODES}
    observed,new_fits = fit_queries(probe,directory,queries,seeds)
    observations = {'A':old,'B':native,**observed}
    raw = {name:np.asarray(o['initial_controls']) for name,o in observations.items()}
    for name in ('A','B'):
        np.testing.assert_allclose(observations[name]['actual_controls'][0],raw[name],atol=1e-11,rtol=0)
    emitted = {name:backend_retract(c) for name,c in raw.items()}
    source_stem = root/'junction-representation-decisions-forward-zero'/record['family']/record['case']/'curvature-back'
    source = source_stem.with_suffix('.svg').read_text(); paths,parts = svg_parts(source)
    groups = trace_groups(source_stem.with_suffix('.jsonl')); group = groups[record['contour']]
    part = parts[record['contour']]; trace = group['fits'][record['segment']]
    offset = values(part[2][record['segment']].group())[:2]-np.asarray(trace['controls'])[1]
    displacement = offset+path_translation(paths[part[0]])
    box = case['box']; gap = case['gap']
    ratio = case['reduced_native']['raw_area_total_px2']/ribbon_area(raw['A'],raw['B'])
    sign = float(np.sign(ratio))
    # Full contour of the saved pre-selection fit inputs, including its exact joins.
    segments = group['fits']
    for i,f in enumerate(segments):
        np.testing.assert_array_equal(f['points'][-1],segments[(i+1)%len(segments)]['points'][0])
    cycle = np.vstack([np.asarray(f['points'])[:-1] for f in segments])
    arc,_ = length_data(points)
    witnesses = np.column_stack([np.interp(arc[-1]*np.array([1/3,2/3]),arc,points[:,k]) for k in (0,1)])
    representations = []; representation_queries = {}
    for inserted in (False,True):
        representation = cycle
        if inserted:
            closed = np.vstack([cycle,cycle[0]])
            representation = subdivide(closed,{i:(.5,) for i in range(len(cycle))})[:-1]
        for rotation in (0,1,len(representation)//4,len(representation)//2,len(representation)-1):
            for reversed_path in (False,True):
                sequence = np.roll(representation,-rotation,axis=0)
                if reversed_path: sequence = sequence[::-1]
                start,end = points[[-1,0]] if reversed_path else points[[0,-1]]
                physical = physical_arc(sequence,start,end,witnesses)
                expected = points[::-1] if reversed_path else points
                np.testing.assert_allclose(physical,expected,atol=1e-9,rtol=0)
                tangents = endpoint_tangents(physical)
                expected_t = np.asarray(old['tangents'])[::-1] if reversed_path else np.asarray(old['tangents'])
                tangent_error = float(np.max(abs(tangents-expected_t)))
                np.testing.assert_allclose(tangents,expected_t,atol=1e-12,rtol=0)
                tag = f'{int(inserted)}-{rotation}-{int(reversed_path)}'
                for mode in MODES:
                    physical_tangents = tangents[::-1] if reversed_path else tangents
                    choice = tangent_choice(physical_tangents,native['tangents'],mode)
                    qpoints = reduced[::-1] if reversed_path else reduced
                    qt = (1-np.asarray(native['t'])[::-1]) if reversed_path else np.asarray(native['t'])
                    qtangents = choice[::-1] if reversed_path else choice
                    representation_queries[tag+'-'+mode] = (qpoints,qtangents,qt)
                representations.append({'tag':tag,'inserted_collinear':inserted,'rotation':rotation,
                    'reversed':reversed_path,'tangent_error_max':tangent_error})
    invariant_observed,extra_fits = fit_queries(probe,directory,representation_queries,seeds)
    new_fits += extra_fits
    invariant_controls = {}
    for row in representations:
        row['modes'] = {}
        for mode in MODES:
            tag = row['tag']+'-'+mode; controls = np.asarray(invariant_observed[tag]['initial_controls'])
            final = backend_retract(controls)
            if row['reversed']: controls,final = controls[::-1],final[::-1]
            row['modes'][mode] = {'raw_control_max_delta_px':float(np.max(abs(controls-raw[mode]))),
                'emitted_control_max_delta_px':float(np.max(abs(final-emitted[mode])))}
            invariant_controls[tag] = final
    svg_texts = {}; render_jobs = []; render_cache = {}; render_paths = {}
    def enqueue(text, label, scale):
        key = hashlib.sha256((text+'\n'+str(scale)).encode()).hexdigest()
        if key not in render_cache:
            svg = directory/(label+'.svg'); png = directory/(label+f'-{scale}x.png')
            svg.write_text(text,encoding='utf-8')
            render_jobs.append({'input':str(svg.resolve()),'output':str(png.resolve()),'scale':scale})
            render_cache[key] = png
        return render_cache[key]
    for name,controls in emitted.items():
        cloud = cubic(controls,np.linspace(0,1,1025))+displacement
        assert np.all(cloud.min(axis=0)>=np.array(box[:2])) and np.all(cloud.max(axis=0)<=np.array(box[:2])+box[2:])
        full = replace_command(source,paths,part,record['segment'],controls,offset)
        new_paths,new_parts = svg_parts(full)
        assert all(a.attrib==b.attrib for i,(a,b) in enumerate(zip(paths,new_paths)) if i!=part[0])
        assert all(a[1].group()==b[1].group() for i,(a,b) in enumerate(zip(parts,new_parts)) if i!=record['contour'])
        assert all(a.group()==b.group() for i,(a,b) in enumerate(zip(part[2],new_parts[record['contour']][2])) if i!=record['segment'])
        coverage = deepcopy(new_paths)
        for p in coverage: p.set('fill','#000000')
        local = crop_svg(full,box); svg_texts[name] = full
        render_paths[name] = {}
        for scale in (4,8):
            render_paths[name][str(scale)] = {
                'final':enqueue(local,name+'-local',scale),
                'path':enqueue(only_path(local,part[0]),name+'-path',scale),
                'coverage':enqueue(svg_document(coverage,box),name+'-coverage',scale),
                'full':enqueue(full,name+'-full',scale)}
    invariant_png = {}
    for tag,controls in invariant_controls.items():
        svg = crop_svg(replace_command(source,paths,part,record['segment'],controls,offset),box)
        invariant_png[tag] = enqueue(svg,'repr-'+tag,8)
    render(node,directory,'oracle',render_jobs)
    def rgb(path): return np.asarray(Image.open(path).convert('RGB'))
    old_dir = root/'splice-frozen-weight'/case['id'].replace(':','_')
    metrics = {}
    for name,o in observations.items():
        summary = describe(raw[name],raw['A'],points,old['t'],gap,sign)
        summary.update(tangents=o['tangents'],fit_input_points=(points if name=='A' else reduced).tolist(),
            fit_parameters=o['t'],fallback=o['fallback'],initial_error=o['initial_error'],
            retract_shift_px=float(np.max(np.linalg.norm(emitted[name]-raw[name],axis=1))),
            emitted_physical_error=physical_error(emitted[name],points,gap),raster={})
        summary['tangent_delta_from_B_rad'] = np.arctan2(
            np.asarray(native['tangents'])[:,0]*np.asarray(o['tangents'])[:,1]-np.asarray(native['tangents'])[:,1]*np.asarray(o['tangents'])[:,0],
            np.sum(np.asarray(native['tangents'])*o['tangents'],axis=1)).tolist()
        for scale in (4,8):
            ref_full = palette_labels(rgb(old_dir/f'reference-{scale}x.png'),PALETTE)
            actual_full = palette_labels(rgb(render_paths[name][str(scale)]['full']),PALETTE)
            x,y,w,h = box; ref = ref_full[y*scale:(y+h)*scale,x*scale:(x+w)*scale]
            actual_rgb = rgb(render_paths[name][str(scale)]['final']); labels = palette_labels(actual_rgb,PALETTE)
            a_rgb = rgb(render_paths['A'][str(scale)]['final'])
            a_mask = binary(render_paths['A'][str(scale)]['path']); mask = binary(render_paths[name][str(scale)]['path'])
            visible = np.any(actual_rgb!=a_rgb,axis=2)
            local_metrics = label_metrics(ref,labels,scale)
            local_metrics.update(path_added_px2=float((mask&~a_mask).sum()/scale**2),
                path_lost_px2=float((a_mask&~mask).sum()/scale**2),
                path_hidden_px2=float(((mask^a_mask)&~visible).sum()/scale**2),
                rgb_changed_px2=float(visible.sum()/scale**2),path_topology=components_holes(mask),
                coverage=bool(np.all(binary(render_paths[name][str(scale)]['coverage']))))
            full_metrics = label_metrics(ref_full,actual_full,scale)
            scene = record['case'].rsplit('-',2)[0]; size = actual_full.shape[0]/scale
            phase = float(record['case'].rsplit('phase',1)[1]); regions = {}
            for region,rect in (SCENES|GUARD_SCENES).get(scene,{}).get('regions',{}).items():
                l,t,r,b = [round((z*size/192+phase)*scale) for z in rect]
                regions[region] = label_metrics(ref_full[t:b,l:r],actual_full[t:b,l:r],scale)
                if scene=='thin-neck' and region=='neck':
                    mask_neck = (actual_full[t:b,l:r]==1).astype(np.uint8)
                    _,labels_neck = cv2.connectedComponents(mask_neck,connectivity=4)
                    left = set(labels_neck[:,0])-{0}; right = set(labels_neck[:,-1])-{0}
                    regions[region]['bridge_left_to_right'] = bool(left&right)
            full_metrics['regions'] = regions
            summary['raster'][str(scale)] = {'local':local_metrics,'full':full_metrics}
        metrics[name] = summary
    equivalence = {}
    for name,prior_name in (('A','full'),('B','reduced-native')):
        equivalence[name] = {str(scale):bool(np.array_equal(rgb(render_paths[name][str(scale)]['final']),
            rgb(old_dir/f'{prior_name}-final-{scale}x.png'))) for scale in (4,8)}
        assert all(equivalence[name].values())
    for row in representations:
        for mode in MODES:
            row['modes'][mode]['raster_8x_equal'] = bool(np.array_equal(rgb(invariant_png[row['tag']+'-'+mode]),rgb(render_paths[mode]['8']['final'])))
    result = {'id':case['id'],'family':record['family'],'case':record['case'],
        'selected_indices_diagnostic_only':selected,'box':box,'gap':gap,'states':metrics,
        'representations':representations,'original_native_saved_render_equivalence':equivalence,
        'new_fit_queries':new_fits,'unique_render_jobs':len(render_jobs),
        'observations_sha256':hashlib.sha256((directory/'observations.json').read_bytes()).hexdigest(),
        'source_svg_sha256':hashlib.sha256(source.encode()).hexdigest(),
        'unchanged_other_commands_paths_fills_order':True,
        'representation_scope':'Same physical subarc and retained samples; closed contour reindexing/reversal and collinear insertion only in tangent-source geometry. Native cut reselection is not invoked.',
        'render_paths':{n:{s:{k:str(p) for k,p in row.items()} for s,row in scales.items()} for n,scales in render_paths.items()}}
    checkpoint.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(case['id'], {n:round(m['raster']['8']['local']['mismatch_px2'],6) for n,m in metrics.items()},flush=True)
    return result


def run(root,output,probe,node,ids=None):
    output.mkdir(parents=True,exist_ok=True)
    source = root/'splice-frozen-weight/report.json'
    saved = json.loads(source.read_text())
    pre_gap = {c['id']:c for c in json.loads((root/'splice-pre-gap-fit/report.json').read_text())['cases']}
    catalog,_,_ = trace_catalog(root); records = {r['id']:r for r in select_records(root,catalog)}
    result = []
    for identifier,_ in COHORT:
        if ids and identifier not in ids: continue
        case = next(c for c in saved['cases'] if c['id']==identifier)
        result.append(run_case(root,output,case,records[identifier],probe,node,pre_gap))
    for row in result:
        case = next(c for c in saved['cases'] if c['id']==row['id'])
        complete_comparisons(row,case)
        (output/row['id'].replace(':','_')/'report.json').write_text(json.dumps(row,indent=2),encoding='utf-8')
    report = {'cases':result,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'probe_sha256':hashlib.sha256(probe.read_bytes()).hexdigest(),
        'production_hashes':baseline_hashes(root),'production_changed':False}
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    lines = ['# Tangent oracle: saved reduced samples/native parameters unchanged',
        '', 'Local composed reference mismatch in px2 (8x); lower is better.', '',
        '| Case | A original | B reduced | Start | End | Both |', '|---|---:|---:|---:|---:|---:|']
    for c in result:
        lines.append('| '+c['id']+' | '+' | '.join(f"{c['states'][n]['raster']['8']['local']['mismatch_px2']:.6f}" for n in ('A','B',*MODES))+' |')
    lines += ['', 'All detailed controls, physical-arc profiles, signed areas, B-to-oracle raster effects,',
        'topology and representation checks are in report.json and per-case report.json.',
        'This is an oracle experiment, not a selector or production implementation.']
    (output/'tables.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return report


def complete_comparisons(row, case):
    """Analyze existing controls/renders only; never refit or rerender."""
    points = np.asarray(case['physical_points']); states = row['states']
    a = np.asarray(states['A']['controls']); b = np.asarray(states['B']['controls'])
    sign = float(np.sign(case['reduced_native']['raw_area_total_px2']/ribbon_area(a,b)))
    for name in MODES:
        state = states[name]
        state['versus_B'] = {
            'raw':describe(np.asarray(state['controls']),b,points,case['frozen_original']['t'],case['gap'],sign),
            'emitted':describe(np.asarray(state['emitted_controls']),np.asarray(states['B']['emitted_controls']),
                points,case['frozen_original']['t'],case['gap'],sign),'raster':{}}
        for scale in ('4','8'):
            paths = row['render_paths']; factor = int(scale)**2
            before = np.asarray(Image.open(paths['B'][scale]['final']).convert('RGB'))
            after = np.asarray(Image.open(paths[name][scale]['final']).convert('RGB'))
            p = binary(paths['B'][scale]['path']); q = binary(paths[name][scale]['path'])
            visible = np.any(before!=after,axis=2)
            label_change = palette_labels(before,PALETTE)!=palette_labels(after,PALETTE)
            bm = states['B']['raster'][scale]['full']; cm = state['raster'][scale]['full']
            topology_same = all((bm['topology'][color]['components'],bm['topology'][color]['holes'])==
                (cm['topology'][color]['components'],cm['topology'][color]['holes']) for color in ('1','2'))
            state['versus_B']['raster'][scale] = {
                'path_added_px2':float((q&~p).sum()/factor),'path_lost_px2':float((p&~q).sum()/factor),
                'path_hidden_px2':float(((p^q)&~visible).sum()/factor),
                'composed_rgb_changed_px2':float(visible.sum()/factor),
                'composed_palette_changed_px2':float(label_change.sum()/factor),
                'reference_mismatch_delta_px2':cm['mismatch_px2']-bm['mismatch_px2'],
                'components_holes_unchanged':topology_same}
    row['all_oracle_samples_and_parameters_equal_B'] = all(
        state['fit_input_points']==states['B']['fit_input_points'] and state['fit_parameters']==states['B']['fit_parameters']
        for name,state in states.items() if name in MODES)
    assert row['all_oracle_samples_and_parameters_equal_B']


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--probe',type=Path,default=Path('outputs/backend-investigation/target-fit-terms/debug/chromapath-fit-terms-probe.exe'))
    p.add_argument('--node',default='node'); p.add_argument('--ids',nargs='*')
    args = p.parse_args(); run(args.root,args.output,args.probe,args.node,set(args.ids) if args.ids else None)
