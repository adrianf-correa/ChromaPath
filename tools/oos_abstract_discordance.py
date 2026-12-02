"""Read frozen candidates; diagnose the abstract-art disagreement, never refit.

All new renders/maps live outside development-out-of-sample. Layer subsets and
coverage recolourings are observations, not oracle candidates. No metric,
selection, threshold, fitter, or corpus definition is modified.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import cv2
import numpy as np
from PIL import Image, ImageDraw
from tools.development_oos_audit import OUT as FROZEN, NODE, save, check_protection
from tools.geometry_experiment import render
from tools.development_oos_review import nearest_colors, mask_topology
from tools.splice_raster_oracle_audit import rgb, sha
from tools.splice_raster_stability_audit import block_mean, mse
from tools.splice_raster_pixel_audit import parse, power, roots, canvas_covered
from tools.splice_arcs_decomposition import cubic, ribbon_area, geometry_distance, derivative

OUTPUT = Path('outputs/backend-investigation/oos-abstract-discordance')


def snapshot():
    return {str(p): sha(p) for p in FROZEN.rglob('*') if p.is_file()}


def partitions(reference, normal, chosen, palette):
    """The pre-existing nearest-colour classification, partitioned exhaustively."""
    r, n, c = [nearest_colors(im, palette) for im in (reference, normal, chosen)]
    changed = np.any(normal != chosen, axis=2)
    fixed = changed & (n != r) & (c == r)
    new = changed & (n == r) & (c != r)
    same = changed & (n == c)
    other = changed & (n != c) & ~fixed & ~new
    assert np.array_equal(fixed.astype(int)+new+same+other, changed.astype(int))
    return (r, n, c), dict(corrected=fixed, new_incorrect=new,
                         colour_only_same_class=same, both_wrong_class_changed=other)


def ledger(reference, normal, chosen, palette, scale, output=None):
    (r, n, c), masks = partitions(reference, normal, chosen, palette)
    en = ((normal.astype(float)-reference)**2).sum(2)
    ec = ((chosen.astype(float)-reference)**2).sum(2)
    delta = ec-en
    records = {}
    pixels = []
    for name, mask in masks.items():
        yy, xx = np.where(mask)
        records[name] = dict(subpixels=len(xx), area_px2=len(xx)/scale**2,
            rgb_improved_subpixels=int(np.count_nonzero(mask & (delta < 0))),
            rgb_worsened_subpixels=int(np.count_nonzero(mask & (delta > 0))),
            rgb_unchanged_subpixels=int(np.count_nonzero(mask & (delta == 0))),
            delta_sse_integrated_area=float(delta[mask].sum()/scale**2))
        for y, x in zip(yy, xx):
            pixels.append(dict(group=name, xy_subpixel=[int(x),int(y)],
                xy_native_center=[float((x+.5)/scale),float((y+.5)/scale)],
                reference=reference[y,x].tolist(), normal=normal[y,x].tolist(),
                chosen=chosen[y,x].tolist(), classes=[int(r[y,x]),int(n[y,x]),int(c[y,x])],
                sse_normal=float(en[y,x]), sse_chosen=float(ec[y,x]),
                delta_sse=float(delta[y,x])))
    changed = np.any(normal != chosen, axis=2)
    yy,xx=np.where(changed)
    actual_delta=int(np.count_nonzero(c!=r)-np.count_nonzero(n!=r))
    assert actual_delta == records['new_incorrect']['subpixels']-records['corrected']['subpixels']
    result=dict(scale=scale, palette=palette, groups=records,
        mismatch_normal_px2=float(np.count_nonzero(n!=r)/scale**2),
        mismatch_chosen_px2=float(np.count_nonzero(c!=r)/scale**2),
        mismatch_delta_px2=actual_delta/scale**2,
        changed_area_px2=len(xx)/scale**2,
        changed_bbox_native=None if not len(xx) else [float(xx.min()/scale),float(yy.min()/scale),float((xx.max()+1)/scale),float((yy.max()+1)/scale)],
        integrated_native_mse_delta=mse(block_mean(reference,scale),block_mean(chosen,scale))-mse(block_mean(reference,scale),block_mean(normal,scale)),
        native_footprint_delta_sse=(((block_mean(chosen,scale)-block_mean(reference,scale))**2).sum(2)-
            ((block_mean(normal,scale)-block_mean(reference,scale))**2).sum(2)).tolist())
    if output is not None:
        save(output/f'pixels-{scale}x.json',dict(**result,pixels=pixels))
        colors=[(0,190,80),(240,45,45),(40,140,240),(230,175,30)]
        canvas=np.full(normal.shape,245,dtype=np.uint8)
        for color,mask in zip(colors,masks.values()):canvas[mask]=color
        # Fixed display window only, never a rule or an evaluation crop.
        box=(88*scale,135*scale,168*scale,152*scale)
        Image.fromarray(canvas).crop(box).resize((960,204),Image.Resampling.NEAREST).save(output/f'classes-map-{scale}x.png')
        signed=np.full(normal.shape,245,dtype=np.uint8)
        signed[changed & (delta<0)]=(0,170,110)
        signed[changed & (delta>0)]=(220,45,80)
        Image.fromarray(signed).crop(box).resize((960,204),Image.Resampling.NEAREST).save(output/f'rgb-map-{scale}x.png')
    return result


def subset(source, indices, mask=False, target=1):
    root=ET.fromstring(source);paths=[p for p in root if p.tag.endswith('path')]
    for p in list(root):root.remove(p)
    for i in indices:
        p=deepcopy(paths[i])
        if mask:p.set('fill','#000000' if i==target else '#FFFFFF')
        root.append(p)
    return ET.tostring(root,encoding='unicode')


def enqueue(jobs, directory, name, source, scales):
    svg=directory/f'{name}.svg'
    if svg.exists():assert svg.read_text()==source
    else:svg.write_text(source,encoding='utf-8')
    for s in scales:
        png=directory/f'{name}-{s}x.png'
        if not png.exists():jobs.append(dict(input=str(svg.resolve()),output=str(png.resolve()),scale=s))


def painter(paths, groups, point):
    """Analytic cubic ray winding; reports actual path/fill, not palette class."""
    hits=[]
    for i,(path,curves) in enumerate(zip(paths,groups)):
        winding=0
        for curve in curves:
            if not curve[:,1].min()<=point[1]<=curve[:,1].max():continue
            co=power(curve);eq=co[:,1].copy();eq[0]-=point[1]
            for t in roots(eq):
                x=np.polynomial.polynomial.polyval(t,co[:,0])
                dy=np.polynomial.polynomial.polyval(t,np.arange(1,4)*co[1:,1])
                if x>point[0] and abs(dy)>1e-9:winding+=1 if dy>0 else -1
        inside=(abs(winding)%2==1) if path.get('fill-rule')=='evenodd' else winding!=0
        if inside:hits.append(i)
    return dict(containing_paths=hits, dominant_path=hits[-1] if hits else None,
        dominant_fill=paths[hits[-1]].get('fill') if hits else None)


def split(c):
    a=(c[:-1]+c[1:])/2;b=(a[:-1]+a[1:])/2;m=(b[0]+b[1])/2
    return np.array([c[0],a[0],b[0],m]),np.array([m,b[1],a[2],c[3]])


def intersections(a,b):
    """Bounding-box subdivision + Newton, numerical diagnostic not a gate."""
    stack=[(a,b,0.,1.,0.,1.,0)]; seeds=[]
    while stack:
        x,y,u0,u1,v0,v1,depth=stack.pop()
        if np.any(x.max(0)+1e-10<y.min(0)) or np.any(y.max(0)+1e-10<x.min(0)):continue
        if depth>=34 or max(np.ptp(x,axis=0).max(),np.ptp(y,axis=0).max())<1e-6:
            seeds.append(((u0+u1)/2,(v0+v1)/2));continue
        if np.ptp(x,axis=0).max()>=np.ptp(y,axis=0).max():
            l,r=split(x);mid=(u0+u1)/2
            stack.extend([(l,y,u0,mid,v0,v1,depth+1),(r,y,mid,u1,v0,v1,depth+1)])
        else:
            l,r=split(y);mid=(v0+v1)/2
            stack.extend([(x,l,u0,u1,v0,mid,depth+1),(x,r,u0,u1,mid,v1,depth+1)])
    result=[]
    for u,v in seeds:
        for _ in range(10):
            residual=cubic(a,np.array([u]))[0]-cubic(b,np.array([v]))[0]
            jac=np.column_stack([derivative(a,np.array([u]))[0],-derivative(b,np.array([v]))[0]])
            if abs(np.linalg.det(jac))<1e-15:break
            du,dv=np.linalg.solve(jac,residual);u-=du;v-=dv
        err=np.linalg.norm(cubic(a,np.array([u]))[0]-cubic(b,np.array([v]))[0])
        if 0<=u<=1 and 0<=v<=1 and err<1e-7 and not any(abs(u-p[0])+abs(v-p[1])<1e-6 for p in result):
            result.append([float(u),float(v),float(err)])
    return result


def vector_audit(sources):
    parsed={n:parse(s) for n,s in sources.items()};a,b=parsed['normal'],parsed['start']
    changes=[(i,j) for i,(aa,bb) in enumerate(zip(a[1],b[1])) for j,(x,y) in enumerate(zip(aa,bb)) if not np.array_equal(x,y)]
    assert changes==[(1,9)]
    assert all({k:v for k,v in p.attrib.items() if k!='d'}=={k:v for k,v in q.attrib.items() if k!='d'} for p,q in zip(a[0],b[0]))
    c0,c1=a[1][1][9],b[1][1][9]
    assert np.array_equal(c0[[0,-1]],c1[[0,-1]])
    records={}
    for n,(paths,groups) in parsed.items():
        changed=groups[1][9]
        same_path=[];adjacent=[]
        for pi,curves in enumerate(groups):
            for ci,curve in enumerate(curves):
                if pi==1 and ci==9:continue
                if np.any(curve.max(0)<changed.min(0)) or np.any(changed.max(0)<curve.min(0)):continue
                found=intersections(changed,curve)
                if found:(same_path if pi==1 else adjacent).append(dict(path=pi,curve=ci,intersections=found))
        records[n]=dict(controls=changed.tolist(), strictly_monotone_control_x=bool(np.all(np.diff(changed[:,0])<0)),
            same_path_intersections=same_path,other_path_intersections=adjacent,
            closed_subpaths=sum(p.get('d').count('Z') for p in paths),
            canvas_coverage_verified=canvas_covered(sources[n]))
    return dict(changed_commands=changes,path_count=len(a[0]),other_geometry_order_fills_transforms_unchanged=True,
        endpoint_contacts_unchanged=True,geometry_distance=geometry_distance(c0,c1),
        signed_ribbon_area_px2=ribbon_area(c0,c1),records=records,
        topology_scope='Numerical cubic intersection audit in the modified arc and its neighbours, with unchanged endpoints and closed-subpath structure. Not an ideal topology certificate for a gradient photograph.'),parsed


def photo_audit():
    d=FROZEN/'local-photo-c';ref=rgb(d/'prepared.png');result={}
    for s in (4,8):
        images={n:block_mean(rgb(d/f'{n}-{s}x.png'),s) for n in ('normal','start')}
        errors={n:np.abs(im-ref).max(2) for n,im in images.items()}
        masks={n:e>8 for n,e in errors.items()} # Existing secondary measure, not a new tolerance.
        result[str(s)]=dict(incorrect_native_pixels={n:int(m.sum()) for n,m in masks.items()},crossings=[])
        for y,x in np.argwhere(masks['normal']!=masks['start']):
            result[str(s)]['crossings'].append(dict(xy=[int(x),int(y)],reference=ref[y,x].tolist(),
                colors={n:im[y,x].tolist() for n,im in images.items()},
                max_channel_error={n:float(e[y,x]) for n,e in errors.items()},
                sse={n:float(((im[y,x]-ref[y,x])**2).sum()) for n,im in images.items()}))
    return result


def run():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    frozen=snapshot();before=OUTPUT/'frozen-before.json'
    if before.exists():assert json.loads(before.read_text())==frozen
    else:save(before,frozen)
    check_protection()
    d=FROZEN/'local-photo-a';sources={n:(d/f'{n}.svg').read_text() for n in ('normal','start')}
    geometry,parsed=vector_audit(sources)
    save(OUTPUT/'vector.json',geometry)
    paths=parsed['normal'][0];fills=sorted({p.get('fill') for p in paths})
    palette=[tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in fills]
    jobs=[]
    for n,source in sources.items():
        enqueue(jobs,OUTPUT,n,source,(1,16))
        enqueue(jobs,OUTPUT,f'{n}-isolated',subset(source,[1]),(1,4,8))
        # Immediate neighbouring painter layers and full composition prefixes.
        enqueue(jobs,OUTPUT,f'{n}-immediate',subset(source,[0,1,2]),(1,4,8))
        for end in range(1,len(paths)):
            enqueue(jobs,OUTPUT,f'{n}-prefix{end:02}',subset(source,list(range(end+1))),(4,8))
        enqueue(jobs,OUTPUT,f'{n}-coverage-isolated',subset(source,[1],True),(1,4,8))
        enqueue(jobs,OUTPUT,f'{n}-coverage-final',subset(source,list(range(len(paths))),True),(1,4,8))
    if jobs:
        print('RENDER diagnostic layers',len(jobs),flush=True)
        versions=render(NODE,OUTPUT,'layers',jobs);save(OUTPUT/'renderer.json',versions)
    ref=rgb(d/'prepared.png');report=dict(vector=geometry,palette_hex=fills,scales={},layers={})
    for s in (1,4,8,16):
        reference=np.repeat(np.repeat(ref,s,axis=0),s,axis=1)
        images={n:rgb((OUTPUT if s in (1,16) else d)/f'{n}-{s}x.png') for n in sources}
        record=ledger(reference,images['normal'],images['start'],palette,s,OUTPUT)
        if s in (1,4,8):
            pix=json.loads((OUTPUT/f'pixels-{s}x.json').read_text())
            for p in pix['pixels']:
                y,x=p['xy_subpixel'][1],p['xy_subpixel'][0]
                p['target_coverage']={}
                for n in sources:
                    iso=rgb(OUTPUT/f'{n}-coverage-isolated-{s}x.png') if False else None
                # Read coverage images once, below.
            cover={n:{stage:rgb(OUTPUT/f'{n}-coverage-{stage}-{s}x.png')[:,:,0] for stage in ('isolated','final')} for n in sources}
            for p in pix['pixels']:
                x,y=p['xy_subpixel'];point=p['xy_native_center']
                p['target_coverage']={n:{stage:float(1-im[y,x]/255) for stage,im in cover[n].items()} for n in sources}
            # Analytic witnesses at the strongest new errors and strongest improvements;
            # comprehensive raster ledger remains separate from vector winding evidence.
            witnesses=[]
            for group in ('new_incorrect','corrected','both_wrong_class_changed'):
                candidates=[p for p in pix['pixels'] if p['group']==group]
                chosen=sorted(candidates,key=lambda p:p['delta_sse'],reverse=group=='new_incorrect')[:4]
                for p in chosen:
                    p['vector_painter']={n:painter(*parsed[n],p['xy_native_center']) for n in sources}
                    witnesses.append(p)
            record['witnesses']=witnesses
            save(OUTPUT/f'pixels-{s}x.json',pix)
        report['scales'][str(s)]=record
        if s==8:
            tiles=[]
            for title,im in [('Referencia preparada',reference),('Normal',images['normal']),('Escolhido: start',images['start'])]:
                crop=Image.fromarray(im).crop((88*s,135*s,168*s,152*s)).resize((960,204),Image.Resampling.NEAREST)
                panel=Image.new('RGB',(960,230),'white');panel.paste(crop,(0,26));ImageDraw.Draw(panel).text((8,6),title,fill='black');tiles.append(panel)
            board=Image.new('RGB',(960,690),'white')
            for i,panel in enumerate(tiles):board.paste(panel,(0,i*230))
            board.save(OUTPUT/'comparison-8x.png')
    for s in (4,8):
        reference=np.repeat(np.repeat(ref,s,axis=0),s,axis=1);rows=[]
        for end in range(1,len(paths)):
            images={n:rgb(OUTPUT/f'{n}-prefix{end:02}-{s}x.png') for n in sources}
            record=ledger(reference,images['normal'],images['start'],palette,s)
            rows.append(dict(last_layer=end,fill=paths[end].get('fill'),
                area_delta_px2=record['mismatch_delta_px2'],mse_delta=record['integrated_native_mse_delta'],
                changed_area_px2=record['changed_area_px2'],groups=record['groups']))
            if end==len(paths)-1:
                assert all(np.array_equal(images[n],rgb(d/f'{n}-{s}x.png')) for n in sources)
        isolated=ledger(reference,rgb(OUTPUT/f'normal-isolated-{s}x.png'),rgb(OUTPUT/f'start-isolated-{s}x.png'),palette,s)
        report['layers'][str(s)]=dict(isolated=isolated,prefixes=rows,
            first_rgb_better_area_worse=next((r['last_layer'] for r in rows if r['mse_delta']<0 and r['area_delta_px2']>0),None),
            final_prefix_matches_frozen_render=True)
    report['photograph']=photo_audit()
    report['frozen_oos_unchanged']=snapshot()==frozen
    assert report['frozen_oos_unchanged']
    report['protection']=check_protection()
    report['scope']='Read frozen candidates; no new fits/candidates/rules/metrics; full-prefix layers are diagnostic observations. No gate scores.'
    save(OUTPUT/'report.json',report)
    print('DONE',[(s,r['mismatch_delta_px2'],r['integrated_native_mse_delta']) for s,r in report['scales'].items()],flush=True)


if __name__=='__main__':run()
