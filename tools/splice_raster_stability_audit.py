"""Resolution audit of saved RGB oracle candidates; no fitting or new candidates."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from tools.geometry_experiment import render
from tools.geometry_fixtures import PALETTE
from tools.geometry_metrics import palette_labels, geometry_metrics
from tools.splice_pair_algebra_audit import baseline_hashes
from tools.splice_raster_oracle_audit import rgb, sha, SAVED, ORDER
from tools.splice_tangent_oracle_audit import label_metrics

SCALES=(1,2,4,8)
PROTOCOL={
 'metric':'Unchanged RGB mean squared error, equal channel weights, full composed image',
 'direct_reference':'prepared.png repeated in s by s blocks (nearest / zero-order hold)',
 'common_scale':'Exact area mean of nonoverlapping s by s RGB blocks; float64, no 8bit requantization',
 'rasterization':'Saved renderer and SVGs; same paths/order/fill. Only output resolution changes.',
 'ties':'Exact score ties in normal/start/end/both order; no epsilon or abstention.',
 'independent_reference':'Existing ideal fixture SVG rendered at 1/2/4/8; never used for ranking',
}


def mse(a,b):
    if a.shape!=b.shape: raise ValueError('Unaligned comparison')
    total=0.
    for i in range(0,len(a),64):
        d=a[i:i+64].astype(np.float64)-b[i:i+64].astype(np.float64)
        total+=float(np.sum(d*d))
    return total/a.size


def block_mean(image,scale):
    h,w,c=image.shape
    if h%scale or w%scale: raise ValueError('Integral pixel footprints required')
    return image.reshape(h//scale,scale,w//scale,scale,c).mean(axis=(1,3),dtype=np.float64)


def rankings(scores):
    order=sorted(scores,key=lambda n:(scores[n],ORDER.index(n)))
    return {'ranking':order,'winner':order[0],
            'tied_winners':[n for n in order if scores[n]==scores[order[0]]],
            'margin_rgb2':scores[order[1]]-scores[order[0]] if len(order)>1 else None,
            'scores':scores}


def labels(image):
    return palette_labels(image,PALETTE)


def crop(image,box,scale=1):
    x,y,w,h=box
    return image[y*scale:(y+h)*scale,x*scale:(x+w)*scale]


def component_details(mask,connectivity=4):
    n,lab,stats,_=cv2.connectedComponentsWithStats(mask.astype('uint8'),connectivity=connectivity)
    return n-1,lab,stats


def write_tables(report,output):
    """Readable companion to the complete JSON, without rerendering or fitting."""
    lines=['# Fixed RGB oracle: resolution audit', '',
        'N=normal, I=start, F=end, A=both. Rankings exclude geometric aliases.',
        'Scores/margins: mean RGB squared units on the full composed image.',
        'Direct reference: repeated prepared pixels. Common: exact block mean to native.',
        'Independent area/border: crop of full render versus ideal SVG, native pixel units.',
        'Coverage below means opaque canvas, not correct foreground coverage; missing foreground is separate.', '']
    short={'normal':'N','start':'I','end':'F','both':'A'}
    for case in report['cases']:
        lines.extend(['## '+case['id'], '', 'Aliases: '+str(case['equivalence_groups']), '',
            '| Scale | Protocol | Full ranking | Margin |', '| --- | --- | --- | ---: |'])
        for scale,decisions in case['decisions'].items():
            for mode,decision in decisions.items():
                margin=decision['margin_rgb2']
                lines.append(f"| {scale} | {mode} | {' < '.join(short[n] for n in decision['ranking'])} | {margin if margin is not None else 'single candidate'} |")
        lines.extend(['', '| Candidate | Scale | MSE direct | MSE common | Incorrect area | Missing foreground | Border mean/max: silhouette and colors | Opaque canvas | Components/holes per color | Contacts |',
            '| --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- | --- |'])
        for name,scales in case['records'].items():
            for scale,row in scales.items():
                geom=row['independent_ideal']
                border={k:(v['boundary_mean_px'],v['boundary_max_px'])
                    for k,v in {'silhouette':geom['silhouette'],**geom['regions']}.items()}
                full=row['full_topology_contacts']
                topo={c:(v['components'],v['holes']) for c,v in full['topology'].items()}
                lines.append(f"| {short[name]} | {scale} | {row['mse_direct']:.12f} | {row['mse_common']:.12f} | {geom['mismatch_area_px']} | {geom['uncovered_area_px']} | {border} | {row['coverage_full_canvas']} | {topo} | {full['contacts_grid_length_px']} |")
        lines.append('')
    (output/'tables.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


def pixel_changes(reference,normal,chosen,box):
    ref=labels(reference); a,b=labels(normal),labels(chosen)
    x,y,w,h=box; region=np.zeros(ref.shape,bool); region[y:y+h,x:x+w]=True
    worsened=region&(a==ref)&(b!=ref)
    improved=region&(a!=ref)&(b==ref)
    different=np.any(normal!=chosen,axis=2)
    coords=np.argwhere(different) if len(np.argwhere(different))<=100 else np.argwhere(worsened|improved)
    records=[]
    for yy,xx in coords:
        records.append({'xy':[int(xx),int(yy)],'reference':reference[yy,xx].tolist(),
            'normal':normal[yy,xx].tolist(),'chosen':chosen[yy,xx].tolist(),
            'rgb_delta':(chosen[yy,xx].astype(int)-normal[yy,xx].astype(int)).tolist(),
            'labels':[int(ref[yy,xx]),int(a[yy,xx]),int(b[yy,xx])],
            'new_error':bool(worsened[yy,xx]),'fixed_error':bool(improved[yy,xx])})
    return {'changed_native_pixels':int(different.sum()),'new_errors':int(worsened.sum()),
            'fixed_errors':int(improved.sum()),'records':records}


def run(root,output,node):
    output.mkdir(parents=True,exist_ok=True)
    source=root/'splice-raster-oracle/report.json'
    original=json.loads(source.read_text())
    tangents={r['id']:r for r in json.loads((root/'splice-tangent-oracle/report.json').read_text())['cases']}
    protocol=output/'protocol.json'
    if protocol.exists(): assert json.loads(protocol.read_text())==PROTOCOL
    else: protocol.write_text(json.dumps(PROTOCOL,indent=2),encoding='utf-8')
    jobs=[]; sources=[]
    for c in original['cases']:
        directory=output/c['id'].replace(':','_'); directory.mkdir(exist_ok=True)
        prior=tangents[c['id']]; paths={}; reference={}
        for n in c['native_svg_paths']:
            paths[n]={'1':c['native_render_paths'][n]}
            for s in (2,4,8):
                p=directory/f'{n}-{s}x.png' if s==2 else Path(prior['render_paths'][SAVED[n]][str(s)]['full'])
                paths[n][str(s)]=str(p)
                if not p.exists(): jobs.append({'input':str(Path(c['native_svg_paths'][n]).resolve()),'output':str(p.resolve()),'scale':s})
        reference['1']=str(root/c['family']/c['case']/'input.png')
        for s in (2,4,8):
            p=directory/'reference-2x.png' if s==2 else root/'splice-frozen-weight'/c['id'].replace(':','_')/f'reference-{s}x.png'
            reference[str(s)]=str(p)
            if not p.exists(): jobs.append({'input':str((root/c['family']/c['case']/'reference.svg').resolve()),'output':str(p.resolve()),'scale':s})
        sources.append((c,prior,directory,paths,reference))
    if jobs: render(node,output,'missing-scale',jobs)
    rows=[]
    for c,prior,directory,paths,refs in sources:
        checkpoint=directory/'report.json'
        if checkpoint.exists():
            rows.append(json.loads(checkpoint.read_text())); continue
        prepared=rgb(c['prepared']); records={n:{} for n in paths}; decisions={}; native={}
        for s in SCALES:
            ref=rgb(refs[str(s)]); repeated=np.repeat(np.repeat(prepared,s,axis=0),s,axis=1)
            direct={}; common={}
            for n in paths:
                actual=rgb(paths[n][str(s)])
                common_image=block_mean(actual,s)
                direct[n]=mse(repeated,actual); common[n]=mse(prepared,common_image)
                if s==1:
                    assert direct[n]==c['candidates'][n]['score']['mse_rgb2']
                    native[n]=actual
                local_actual=labels(crop(actual,c['box'],s)); local_ref=labels(crop(ref,c['box'],s))
                independent=geometry_metrics(local_ref,local_actual,s)
                if s in (4,8):
                    full=prior['states'][SAVED[n]]['raster'][str(s)]['full']
                    covered=prior['states'][SAVED[n]]['raster'][str(s)]['local']['coverage']
                    independent['prior_viewport_area_px2']=prior['states'][SAVED[n]]['raster'][str(s)]['local']['mismatch_px2']
                    independent['crop_minus_viewport_area_px2']=independent['mismatch_area_px']-independent['prior_viewport_area_px2']
                else:
                    full=label_metrics(labels(ref),labels(actual),s)
                    # The unchanged opaque first path covers the canvas in all candidates.
                    covered=True
                actual_labels=labels(actual) if c['case'].startswith('triple-junction') else None
                conn8=component_details(actual_labels==1,8)[0] if actual_labels is not None else None
                records[n][str(s)]={'mse_direct':direct[n],'mse_common':common[n],
                    'independent_ideal':independent,'full_topology_contacts':full,
                    'coverage_full_canvas':covered,'blue_components_8connectivity':conn8,
                    'common_prepared':geometry_metrics(labels(crop(prepared,c['box'])),
                        labels(crop(common_image,c['box'])),1),'render_sha256':sha(paths[n][str(s)])}
            decisions[str(s)]={'direct':rankings(direct),'common':rankings(common)}
        picked=c['primary_chosen']
        changes=pixel_changes(prepared,native['normal'],native[picked],c['box'])
        for record in changes['records']: record['scale_tracking']={}
        for s in SCALES:
            normal_scale=rgb(paths['normal'][str(s)]); picked_scale=rgb(paths[picked][str(s)]); ref_scale=rgb(refs[str(s)])
            for record in changes['records']:
                x,y=record['xy']
                aa=normal_scale[y*s:(y+1)*s,x*s:(x+1)*s]
                bb=picked_scale[y*s:(y+1)*s,x*s:(x+1)*s]
                rr=ref_scale[y*s:(y+1)*s,x*s:(x+1)*s]
                means=[z.mean(axis=(0,1)).tolist() for z in (aa,bb)]
                blocklabels=[labels(z) for z in (rr,aa,bb)]
                record['scale_tracking'][str(s)]={'mean_rgb_normal_chosen':means,
                    'rgb_max_delta':int(abs(aa.astype(int)-bb.astype(int)).max()),
                    'ideal_subpixel_errors':[int(np.count_nonzero(blocklabels[0]!=z)) for z in blocklabels[1:]],
                    'common_labels':[int(labels(np.array(v)[None,None,:])[0,0]) for v in means]}
        row={'id':c['id'],'case':c['case'],'box':c['box'],'prepared':c['prepared'],
             'equivalence_groups':c['equivalence_groups'],'paths':paths,'reference_paths':refs,
             'native_svg_paths':c['native_svg_paths'],'records':records,'decisions':decisions,
             'native_pixel_diagnostics':changes}
        checkpoint.write_text(json.dumps(row,indent=2),encoding='utf-8'); rows.append(row)
        print(c['case'],{s:{m:d[m]['winner'] for m in ('direct','common')} for s,d in decisions.items()},flush=True)
    report={'protocol':PROTOCOL,'cases':rows,'source_sha256':sha(source),
        'script_sha256':sha(Path(__file__)),'new_fits':0,'new_candidates':0,
        'production_hashes':baseline_hashes(root)}
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    write_tables(report,output)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    p.add_argument('--output',type=Path,required=True); p.add_argument('--node',default='node')
    a=p.parse_args(); run(a.root,a.output,a.node)
