"""Fixed native-image RGB oracle over the six saved tangent interventions.

No fitting, selection, backend execution or production hooks. The primary
metric is declared before any candidate is scored. Supersampled geometric
reference images are used only for independent validation.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from tools.geometry_experiment import render
from tools.geometry_fixtures import PALETTE
from tools.geometry_metrics import geometry_metrics, palette_labels
from tools.splice_pair_algebra_audit import baseline_hashes

ORDER = ('normal', 'start', 'end', 'both')
SAVED = {'normal':'B', 'start':'start', 'end':'end', 'both':'both'}
METRIC = {
    'name':'native_composed_rgb_mse',
    'reference':'Original prepared.png; verified byte-identical to backend input.rgba',
    'render':'Full saved final SVG including all paths/fills/order, native 1x resolution',
    'formula':'sum((render_RGB - prepared_RGB)^2) / (3 * width * height)',
    'channel_weights':[1,1,1],
    'domain':'Entire input image; existing local patch also reported but not used for ranking',
    'ranking':'Exact integer RGB squared-error sum; no threshold or epsilon',
    'tie_break':'normal, start, end, both; aliases count once',
    'independent_validation':'Existing incorrect-color areas/topology/contacts plus boundary errors at 4x/8x against saved geometric reference; never used for selection',
}


def rgb(path):
    with Image.open(path) as image:
        return np.asarray(image.convert('RGB'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def color_error(reference, actual):
    if reference.shape != actual.shape or reference.ndim != 3 or reference.shape[2] != 3:
        raise ValueError('Aligned RGB images of identical dimensions required')
    difference = actual.astype(np.int64)-reference.astype(np.int64)
    total = int(np.sum(difference*difference))
    return {'sse_rgb2':total, 'mse_rgb2':total/reference.size}


def choose(scores, groups):
    # Group representatives already follow ORDER, preserving normal on exact ties.
    return min(groups, key=lambda n:scores[n]['sse_rgb2'])


def geometry_groups(states):
    groups = {}
    for name in ORDER:
        controls = states[SAVED[name]]['emitted_controls']
        key = json.dumps(controls, separators=(',',':'))
        match = next((n for n,row in groups.items() if row['key']==key),None)
        if match is None:
            groups[name] = {'key':key, 'aliases':[name]}
        else:
            groups[match]['aliases'].append(name)
    return groups


def boundary_summary(metrics):
    rows = [metrics['silhouette'], *metrics['regions'].values()]
    missing = any(row['missing_region'] or row['unexpected_region'] for row in rows)
    values = [row['boundary_max_px'] for row in rows if row['boundary_max_px'] is not None]
    return {'worst_boundary_max_px':max(values,default=0.),
            'missing_or_unexpected_region':missing}


def compare_images(a,b,scale):
    la,lb = (palette_labels(p,PALETTE) for p in (a,b))
    return {'rgb_changed_px2':float(np.count_nonzero(np.any(a!=b,axis=2))/scale**2),
            'palette_changed_px2':float(np.count_nonzero(la!=lb)/scale**2),
            'rgb_max_channel_delta':int(np.max(abs(a.astype(np.int16)-b.astype(np.int16)))),
            'byte_equal_pixels':bool(np.array_equal(a,b))}


def run(source,root,output,node):
    previous = None
    if output.exists():
        previous = json.loads((output/'report.json').read_text(encoding='utf-8'))
        assert previous['source_sha256']==sha(source)
        assert json.loads((output/'metric.json').read_text())==METRIC
        for row in previous['cases']:
            assert row['prepared_sha256']==sha(row['prepared'])
            for name in ORDER:
                item=row['candidates'][name]
                rep=item['equivalence_representative']
                old=Path(row.get('native_render_paths',{}).get(rep,
                    str(output/row['id'].replace(':','_')/(rep+'-composed-1x.png'))))
                assert sha(old)==item['native_render_sha256']
    else:
        output.mkdir(parents=True,exist_ok=False)
    # Persist the predeclared selection protocol before processing any candidate.
    (output/'metric.json').write_text(json.dumps(METRIC,indent=2),encoding='utf-8')
    saved = json.loads(source.read_text(encoding='utf-8'))
    assert len(saved['cases'])==6
    assert saved['script_sha256']==sha(Path('tools/splice_tangent_oracle_audit.py'))
    jobs = []; subjects = []
    for case in saved['cases']:
        directory = output/case['id'].replace(':','_'); directory.mkdir(exist_ok=bool(previous))
        prepared = root/case['family']/case['case']/'prepared.png'
        rgba = np.asarray(Image.open(prepared).convert('RGBA'))
        assert np.all(rgba[:,:,3]==255), 'Transparent input needs explicit compositing protocol'
        backend_input = prepared.with_name('input.rgba')
        assert rgba.tobytes()==backend_input.read_bytes()
        groups = geometry_groups(case['states']); candidates = {}; aliases = {}
        for name,group in groups.items():
            path = Path(case['render_paths'][SAVED[name]]['8']['full'])
            svg = path.with_name(path.name.removesuffix('-8x.png')+'.svg')
            assert svg.exists()
            target = directory/(name+'-composed-1x.png')
            jobs.append({'input':str(svg.resolve()),'output':str(target.resolve()),'scale':1})
            candidates[name] = {'svg':svg,'png':target}
            for alias in group['aliases']: aliases[alias]=name
            for alias in group['aliases']:
                alias_png=Path(case['render_paths'][SAVED[alias]]['8']['full'])
                alias_svg=alias_png.with_name(alias_png.name.removesuffix('-8x.png')+'.svg')
                assert sha(alias_svg)==sha(svg), 'Geometric aliases must share the full final SVG'
        subjects.append((case,directory,prepared,groups,candidates,aliases))
    if previous:
        sources_by_id={case['id']:paths for case,_,_,_,paths,_ in subjects}
        for row in previous['cases']:
            for name in ORDER:
                path=sources_by_id[row['id']][row['candidates'][name]['equivalence_representative']]['svg']
                assert sha(path)==row['candidates'][name]['final_svg_sha256']
        renderer = previous['renderer']
    else:
        renderer = render(node,output,'native-candidates',jobs)
    rows = []
    for case,directory,prepared,groups,paths,aliases in subjects:
        reference = rgb(prepared); x,y,w,h = case['box']; reference_patch = reference[y:y+h,x:x+w]
        scores = {}; validations = {}; renders = {}
        for name,files in paths.items():
            actual = rgb(files['png']); renders[name]=actual
            scores[name] = color_error(reference,actual)
            scores[name]['local_patch'] = color_error(reference_patch,actual[y:y+h,x:x+w])
            saved_name = SAVED[name]; state = case['states'][saved_name]
            validations[name] = {'native_prepared':geometry_metrics(
                palette_labels(reference_patch,PALETTE),
                palette_labels(actual[y:y+h,x:x+w],PALETTE),1),'supersampled':{}}
            for scale in (4,8):
                old_directory = root/'splice-frozen-weight'/case['id'].replace(':','_')
                geometric = rgb(old_directory/f'reference-{scale}x.png')[y*scale:(y+h)*scale,x*scale:(x+w)*scale]
                rendered = rgb(Path(case['render_paths'][saved_name][str(scale)]['final']))
                assert rendered.shape==geometric.shape
                metrics = geometry_metrics(palette_labels(geometric,PALETTE),palette_labels(rendered,PALETTE),scale)
                existing = state['raster'][str(scale)]
                assert metrics['mismatch_area_px']==existing['local']['mismatch_px2']
                validations[name]['supersampled'][str(scale)] = {
                    'boundary_and_area':metrics,'boundary_summary':boundary_summary(metrics),
                    'existing_local':existing['local'],'existing_full':existing['full'],
                    'render_sha256':sha(case['render_paths'][saved_name][str(scale)]['final'])}
        picked = choose(scores,groups)
        results = {}; normal_image = renders[aliases['normal']]
        for name in ORDER:
            representative = aliases[name]; state = case['states'][SAVED[name]]
            item = {'equivalence_representative':representative,
                'equivalence_aliases':groups[representative]['aliases'],
                'score':scores[representative], 'validation':validations[representative],
                'native_difference_vs_normal':compare_images(normal_image,renders[representative],1),
                'raw_controls':state['controls'],'emitted_controls':state['emitted_controls'],
                'retract_shift_px':state['retract_shift_px'],'fallback':state['fallback'],
                'native_render_sha256':sha(paths[representative]['png']),
                'final_svg_sha256':sha(paths[representative]['svg'])}
            item['supersampled_difference_vs_normal'] = {
                str(scale):compare_images(rgb(case['render_paths']['B'][str(scale)]['final']),
                    rgb(case['render_paths'][SAVED[name]][str(scale)]['final']),scale)
                for scale in (4,8)}
            results[name] = item
            item['score_delta_vs_normal_rgb2'] = scores[representative]['mse_rgb2']-scores[aliases['normal']]['mse_rgb2']
        evaluation = {}
        for scale in ('4','8'):
            key = lambda n:validations[n]['supersampled'][scale]['existing_local']['mismatch_px2']
            full_key = lambda n:validations[n]['supersampled'][scale]['existing_full']['mismatch_px2']
            boundary_key = lambda n:validations[n]['supersampled'][scale]['boundary_summary']['worst_boundary_max_px']
            area_best = min(groups,key=key); full_best = min(groups,key=full_key); edge_best = min(groups,key=boundary_key)
            evaluation[scale] = {
                'independent_local_area_best': [n for n in groups if key(n)==key(area_best)],
                'independent_full_area_best': [n for n in groups if full_key(n)==full_key(full_best)],
                'independent_boundary_max_best': [n for n in groups if boundary_key(n)==boundary_key(edge_best)],
                'local_area_regret_px2':key(picked)-key(area_best),
                'full_area_regret_px2':full_key(picked)-full_key(full_best),
                'boundary_max_regret_px':boundary_key(picked)-boundary_key(edge_best),
                'local_area_delta_vs_normal_px2':key(picked)-key(aliases['normal']),
                'full_area_delta_vs_normal_px2':full_key(picked)-full_key(aliases['normal']),
                'topology_contacts_changes_vs_normal':topology_changes(case['states'][SAVED[picked]]['raster'][scale]['full'],
                    case['states']['B']['raster'][scale]['full'])}
        row = {'id':case['id'],'family':case['family'],'case':case['case'],'box':case['box'],
            'prepared':str(prepared),'prepared_sha256':sha(prepared),'backend_rgba_sha256':sha(prepared.with_name('input.rgba')),
            'prepared_backend_rgba_equal':True,'distinct_geometric_candidates':len(groups),
            'equivalence_groups':[g['aliases'] for g in groups.values()],
            'primary_chosen':picked,'primary_tied_representatives':[n for n in groups if scores[n]['sse_rgb2']==scores[picked]['sse_rgb2']],
            'primary_score_regret_rgb2':scores[picked]['sse_rgb2']-min(s['sse_rgb2'] for s in scores.values()),
            'candidates':results,'independent_evaluation':evaluation}
        row['native_render_paths']={n:str(p['png']) for n,p in paths.items()}
        row['native_svg_paths']={n:str(p['svg']) for n,p in paths.items()}
        row['full_svg_equivalence_aliases_exact']=True
        (directory/'report.json').write_text(json.dumps(row,indent=2),encoding='utf-8')
        rows.append(row)
        print(case['id'], 'scores', {n:round(results[n]['score']['mse_rgb2'],8) for n in ORDER},
            'picked',picked,'8x area regret',evaluation['8']['local_area_regret_px2'],flush=True)
    report = {'metric':METRIC,'cases':rows,'source_sha256':sha(source),
        'script_sha256':sha(Path(__file__)),'renderer':renderer,'native_render_jobs':len(jobs),
        'new_native_renders_this_run':0 if previous else len(jobs),
        'new_fits':0,'production_hashes':baseline_hashes(root),'production_changed':False}
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    lines = ['# Fixed native-image RGB oracle','','MSE in RGB channel units squared, full composed image at 1x.',
        'Independent incorrect-color area against geometric reference at 8x; no fitting or metric tuning.','',
        '| Case | Normal | Start | End | Both | Chosen | Best 8x area | Area regret px2 |',
        '|---|---:|---:|---:|---:|---|---|---:|']
    for row in rows:
        e=row['independent_evaluation']['8']
        lines.append('| '+row['case']+' | '+' | '.join(f"{row['candidates'][n]['score']['mse_rgb2']:.8f}" for n in ORDER)
            +' | '+row['primary_chosen']+' | '+','.join(e['independent_local_area_best'])+f" | {e['local_area_regret_px2']:.6f} |")
    (output/'tables.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return report


def topology_changes(chosen,normal):
    counts = lambda row:{c:{k:v[k] for k in ('components','holes')} for c,v in row['topology'].items()}
    result = {'components_holes_equal':counts(chosen)==counts(normal),
        'normal':counts(normal),'chosen':counts(chosen),
        'contact_length_delta_px':{k:chosen['contacts_grid_length_px'][k]-normal['contacts_grid_length_px'][k]
            for k in normal['contacts_grid_length_px']},'regions':{}}
    for region,old in normal['regions'].items():
        current=chosen['regions'][region]
        result['regions'][region] = {'components_holes_equal':counts(current)==counts(old),
            'gaps_delta_px2':current['gaps_px2']-old['gaps_px2'],
            'intrusions_delta_px2':current['intrusions_px2']-old['intrusions_px2'],
            'normal_bridge':old.get('bridge_left_to_right'),'chosen_bridge':current.get('bridge_left_to_right'),
            'contact_length_delta_px':{k:current['contacts_grid_length_px'][k]-old['contacts_grid_length_px'][k]
                for k in old['contacts_grid_length_px']}}
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    p.add_argument('--source',type=Path,default=Path('outputs/backend-investigation/splice-tangent-oracle/report.json'))
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--node',default='node')
    a=p.parse_args(); run(a.source,a.root,a.output,a.node)
