"""Replay cached equivalent representations only; never call a fitter."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from tools.geometry_experiment import render
from tools.splice_composite_context_audit import svg_parts, values, replace_command, trace_groups, backend_retract
from tools.splice_resampling_audit import length_data, subdivide
from tools.splice_tangent_oracle_audit import physical_arc, endpoint_tangents, tangent_choice, query_key
from tools.splice_raster_stability_audit import mse, block_mean, rankings, SCALES
from tools.splice_raster_oracle_audit import rgb, SAVED, sha


def run(root,output,node):
    output.mkdir(parents=True,exist_ok=True)
    stable=json.loads((root/'splice-raster-stability/report.json').read_text())
    old={r['id']:r for r in json.loads((root/'splice-tangent-oracle/report.json').read_text())['cases']}
    rows=[]
    for c in stable['cases']:
        directory=output/c['id'].replace(':','_'); directory.mkdir(exist_ok=True)
        checkpoint=directory/'report.json'
        if checkpoint.exists(): rows.append(json.loads(checkpoint.read_text())); continue
        previous=old[c['id']]
        cache=json.loads((root/'splice-tangent-oracle'/c['id'].replace(':','_')/'observations.json').read_text())
        points=np.asarray(previous['states']['A']['fit_input_points'])
        reduced=np.asarray(previous['states']['B']['fit_input_points'])
        native_t=np.asarray(previous['states']['B']['fit_parameters'])
        native_tangents=np.asarray(previous['states']['B']['tangents'])
        _,contour,segment=c['id'].rsplit(':',2); ci,si=int(contour[1:]),int(segment[1:])
        stem=root/'junction-representation-decisions-forward-zero'/previous['family']/previous['case']/'curvature-back'
        group=trace_groups(stem.with_suffix('.jsonl'))[ci]
        cycle=np.vstack([np.asarray(f['points'])[:-1] for f in group['fits']])
        arc,_=length_data(points)
        witnesses=np.column_stack([np.interp(arc[-1]*np.array([1/3,2/3]),arc,points[:,k]) for k in (0,1)])
        source=Path(c['native_svg_paths']['normal']).read_text(); paths,parts=svg_parts(source); part=parts[ci]
        offset=values(part[2][si].group())[:2]-np.asarray(previous['states']['B']['emitted_controls'])[1]
        catalog={}; canonical={}
        def key(svg): return hashlib.sha256(svg.encode()).hexdigest()
        for name,svgpath in c['native_svg_paths'].items():
            text=Path(svgpath).read_text(); k=key(text); canonical[name]=k
            catalog[k]={'svg':str(svgpath),'renders':c['paths'][name]}
        reps=[]; jobs=[]
        for meta in previous['representations']:
            sequence=cycle
            if meta['inserted_collinear']:
                sequence=subdivide(np.vstack([cycle,cycle[0]]),{i:(.5,) for i in range(len(cycle))})[:-1]
            sequence=np.roll(sequence,-meta['rotation'],axis=0)
            rev=meta['reversed']
            if rev: sequence=sequence[::-1]
            start,end=points[[-1,0]] if rev else points[[0,-1]]
            recovered=physical_arc(sequence,start,end,witnesses)
            tangents=endpoint_tangents(recovered)
            representation={'tag':meta['tag'],'candidates':{'normal':canonical['normal']},'cached_query_keys':{}}
            for name in ('start','end','both'):
                choice=tangent_choice(tangents[::-1] if rev else tangents,native_tangents,name)
                q=query_key(reduced[::-1] if rev else reduced,choice[::-1] if rev else choice,
                    1-native_t[::-1] if rev else native_t)
                assert q in cache, 'No new fits allowed: representation must already exist'
                controls=backend_retract(np.asarray(cache[q]['observation']['initial_controls']))
                if rev: controls=controls[::-1]
                text=replace_command(source,paths,part,si,controls,offset); k=key(text)
                if k not in catalog:
                    svg=directory/('representation-'+k[:16]+'.svg'); svg.write_text(text,encoding='utf-8')
                    catalog[k]={'svg':str(svg),'renders':{}}
                    for scale in SCALES:
                        png=directory/('representation-'+k[:16]+f'-{scale}x.png')
                        catalog[k]['renders'][str(scale)]=str(png)
                        if not png.exists(): jobs.append({'input':str(svg.resolve()),'output':str(png.resolve()),'scale':scale})
                representation['candidates'][name]=k; representation['cached_query_keys'][name]=q
            reps.append(representation)
        if jobs: render(node,directory,'representations',jobs)
        reference=rgb(c['prepared']); measures={}
        for k,record in catalog.items():
            measures[k]={}
            for scale in SCALES:
                image=rgb(record['renders'][str(scale)])
                repeated=np.repeat(np.repeat(reference,scale,axis=0),scale,axis=1)
                measures[k][str(scale)]={'direct':mse(repeated,image),'common':mse(reference,block_mean(image,scale)),
                    'pixels_sha256':hashlib.sha256(image.tobytes()).hexdigest()}
        comparison=[]
        for rep in reps:
            d={}; equal=True
            for scale in SCALES:
                s=str(scale); d[s]={}
                for mode in ('direct','common'):
                    scores={n:measures[rep['candidates'][n]][s][mode] for n in c['paths']}
                    ranking=rankings(scores)
                    baseline=c['decisions'][s][mode]
                    d[s][mode]={'ranking':ranking,'same_ranking':ranking['ranking']==baseline['ranking'],
                        'max_score_difference':max(abs(scores[n]-baseline['scores'][n]) for n in scores)}
                for name in ('start','end','both'):
                    baseline_name=next(g[0] for g in c['equivalence_groups'] if name in g)
                    equal &= measures[rep['candidates'][name]][s]['pixels_sha256']==measures[canonical[baseline_name]][s]['pixels_sha256']
            comparison.append({'tag':rep['tag'],'decisions':d,'all_candidate_renders_equal':bool(equal)})
        row={'id':c['id'],'representations':comparison,'cached_representation_map':reps,
            'render_catalog':catalog,'measurements':measures,
            'normal_candidate':'Unchanged saved final normal geometry reused in every representation; no native refit performed',
            'all_rankings_equal':all(v['same_ranking'] for r in comparison for d in r['decisions'].values() for v in d.values()),
            'all_renders_equal':all(r['all_candidate_renders_equal'] for r in comparison)}
        checkpoint.write_text(json.dumps(row,indent=2),encoding='utf-8'); rows.append(row)
        print(c['case'],'representations',len(reps),'new renders',len(jobs),'rankings equal',row['all_rankings_equal'],flush=True)
    report={'cases':rows,'new_fits':0,'new_candidates':0,'script_sha256':sha(Path(__file__))}
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    p.add_argument('--output',type=Path,required=True); p.add_argument('--node',default='node')
    a=p.parse_args(); run(a.root,a.output,a.node)
