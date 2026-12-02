"""Pixel and vector evidence for the three saved raster-oracle caveats."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from tools.geometry_fixtures import PALETTE
from tools.splice_composite_context_audit import svg_parts, values, path_translation
from tools.splice_raster_oracle_audit import rgb,sha
from tools.splice_raster_stability_audit import labels,component_details,block_mean,mse,SCALES
from tools.local_split_metrics import topology

NUMERICAL_ROOT_TOLERANCE=1e-9  # Diagnostic root arithmetic only, never a selection threshold.


def power(c):
    a,b,d,e=np.asarray(c)
    return np.asarray([a,3*(b-a),3*(a-2*b+d),-a+3*b-3*d+e])


def roots(coefficients):
    p=np.asarray(coefficients)
    p=np.trim_zeros(p,'b')
    if len(p)<=1: return []
    return [float(z.real) for z in np.polynomial.polynomial.polyroots(p)
            if abs(z.imag)<NUMERICAL_ROOT_TOLERANCE and 0<=z.real<1]


def parse(svg):
    paths,parts=svg_parts(svg); groups=[[] for _ in paths]
    for pi,sub,commands in parts:
        start=values(sub.group().split('C')[0])[:2]; initial=start.copy()
        offset=path_translation(paths[pi])
        for command in commands:
            curve=np.vstack([start,values(command.group())[:6].reshape(3,2)])
            groups[pi].append(curve+offset); start=curve[-1]
        if not np.array_equal(start,initial):
            groups[pi].append(np.array([start,start+(initial-start)/3,start+2*(initial-start)/3,initial])+offset)
    return paths,groups


def paint_label(paths,groups,point):
    point=np.asarray(point); color=0
    for path,curves in zip(paths,groups):
        winding=0
        for curve in curves:
            coefficients=power(curve)
            equation=coefficients[:,1].copy(); equation[0]-=point[1]
            for t in roots(equation):
                x=np.polynomial.polynomial.polyval(t,coefficients[:,0])
                dy=np.polynomial.polynomial.polyval(t,np.arange(1,4)*coefficients[1:,1])
                if x>point[0] and abs(dy)>NUMERICAL_ROOT_TOLERANCE:
                    winding+=1 if dy>0 else -1
        inside=(abs(winding)%2==1) if path.get('fill-rule')=='evenodd' else winding!=0
        if inside:
            fill=path.get('fill').lstrip('#')
            rgb_color=np.array([int(fill[i:i+2],16) for i in (0,2,4)])
            color=int(np.argmin(np.sum((np.asarray(PALETTE)-rgb_color)**2,axis=1)))
    return color


def line_crossings(groups,start,end):
    start,end=np.asarray(start),np.asarray(end); edge=end-start
    normal=np.array([-edge[1],edge[0]])
    hits=[]
    for pi,curves in enumerate(groups):
        for ci,curve in enumerate(curves):
            coefficients=power(curve); coefficients[0]-=start
            equation=coefficients@normal
            if np.all(equation==0):
                # Collinear boundary overlap is not a certificate of an interior link.
                lo,hi=((curve-start)@edge/(edge@edge)).min(),((curve-start)@edge/(edge@edge)).max()
                if hi>=0 and lo<=1: hits.append({'path':pi,'curve':ci,'collinear':True})
                continue
            for t in roots(equation):
                q=np.polynomial.polynomial.polyval(t,coefficients)
                u=float(q@edge/(edge@edge))
                if 0<=u<=1: hits.append({'path':pi,'curve':ci,'t':t,'line_fraction':u})
    return hits


def canvas_covered(svg):
    root=ET.fromstring(svg); w,h=float(root.get('width')),float(root.get('height'))
    paths,groups=parse(svg)
    p=paths[0]; c=groups[0]
    if len(c)!=4 or p.get('fill') in (None,'none') or float(p.get('opacity','1'))!=1 or float(p.get('fill-opacity','1'))!=1: return False
    corners=np.asarray([[0,0],[w,0],[w,h],[0,h],[0,0]])
    for i,curve in enumerate(c):
        if not np.array_equal(curve[[0,-1]],corners[i:i+2]): return False
        if i%2==0:
            if not np.all(curve[:,1]==corners[i,1]):return False
        elif not np.all(curve[:,0]==corners[i,0]):return False
        if not np.all((curve>=np.minimum(corners[i],corners[i+1]))&(curve<=np.maximum(corners[i],corners[i+1]))):return False
    return True


def run(root,output):
    output.mkdir(parents=True,exist_ok=True)
    stability=json.loads((root/'splice-raster-stability/report.json').read_text())
    rows=stability['cases']
    all_coverage={c['id']:{n:canvas_covered(Path(p).read_text()) for n,p in c['native_svg_paths'].items()} for c in rows}
    assert all(all(v.values()) for v in all_coverage.values())
    triple=next(c for c in rows if c['case'].startswith('triple-junction'))
    scene={n:parse(Path(p).read_text()) for n,p in triple['native_svg_paths'].items()}
    scale=4
    images={n:rgb(p['4']) for n,p in triple['paths'].items()}
    cc={n:component_details(labels(im)==1,4) for n,im in images.items()}
    # Find the components that split from a larger normal component.
    split=[]
    for k,stat in enumerate(cc['start'][2][1:],1):
        pixels=np.argwhere(cc['start'][1]==k)
        old_ids=np.unique(cc['normal'][1][cc['start'][1]==k])
        if len(old_ids)!=1 or old_ids[0]==0: continue
        old_area=int(cc['normal'][2][old_ids[0],4])
        if int(stat[4])!=1 or old_area<=int(stat[4]):continue
        y,x=map(int,pixels[0]); start=(np.array([x,y])+.5)/scale
        links=[]
        for dy,dx in ((-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)):
            other=int(cc['start'][1][y+dy,x+dx])
            if other==0 or other==k:continue
            end=(np.array([x+dx,y+dy])+.5)/scale
            certifications={}
            for name,(paths,groups) in scene.items():
                hit=line_crossings(groups,start,end)
                labels_along=[paint_label(paths,groups,start+t*(end-start)) for t in (0,.25,.5,.75,1)]
                certifications[name]={'boundary_crossings':hit,'labels_along':labels_along,
                    'continuous_blue_link':not hit and all(v==1 for v in labels_along)}
            links.append({'end':end.tolist(),'neighbor_component_area':int(cc['start'][2][other,4]),'certifications':certifications})
        split.append({'xy_render_4x':[x,y],'pixel_center_native':start.tolist(),'old_component_area_pixels':old_area,
            'chosen_component_area_pixels':int(stat[4]),'links':links,
            'neighborhoods':{n:im[y-1:y+2,x-1:x+2].tolist() for n,im in images.items()},
            'reference_pixel_rgb':rgb(triple['reference_paths']['4'])[y,x].tolist()})
    reference_topology={s:topology(labels(rgb(path))) for s,path in triple['reference_paths'].items()}
    arcs384=next(c for c in rows if c['case'].startswith('arcs-384'))
    pixel384=[]
    for p in arcs384['native_pixel_diagnostics']['records']:
        if not (p['new_error'] or p['fixed_error']):continue
        direction=np.asarray(PALETTE[2])-np.asarray(PALETTE[0])
        coverages={n:float((np.asarray(p[n])-PALETTE[0])@direction/(direction@direction))
                   for n in ('reference','normal','chosen')}
        squared={n:float(np.mean((np.asarray(p[n])-p['reference'])**2)) for n in ('normal','chosen')}
        pixel384.append({**p,'coral_coverage_projection':coverages,'native_mse':squared})
    variance={}
    for c in rows:
        reference=rgb(c['prepared']); v={}
        for n,scales in c['paths'].items():
            v[n]={}
            for s in SCALES:
                im=rgb(scales[str(s)]); average=block_mean(im,s)
                repeated_mean=np.repeat(np.repeat(average,s,axis=0),s,axis=1)
                within=mse(im,repeated_mean)
                actual=c['records'][n][str(s)]
                residual=actual['mse_direct']-actual['mse_common']-within
                assert abs(residual)<1e-10
                v[n][str(s)]={'within_native_pixel_rgb_variance':within,
                    'direct_equals_common_plus_variance_residual':residual}
        variance[c['id']]=v
    result={'coverage_verified_by_opaque_canvas_geometry':all_coverage,
        'triple_split_pixels':split,'triple_reference_topology':reference_topology,
        'arcs384_native_color_changes':pixel384,'variance_identity':variance,
        'root_tolerance_diagnostic_only':NUMERICAL_ROOT_TOLERANCE,'script_sha256':sha(Path(__file__))}
    (output/'report.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('isolated pixels recovered',len(split),'vector certificates',
        [[link['certifications'] for link in p['links']] for p in split],flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.root,a.output)
