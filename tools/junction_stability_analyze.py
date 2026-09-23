"""Geometric comparison of the saved junction traces; no backend decisions."""
import argparse
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import cv2
import numpy as np
from PIL import Image

from tools.geometry_experiment import read_labels
from tools.geometry_metrics import mask_metrics


def point_span(points, first, last):
    n=len(points)
    result=[np.asarray(points[first],float)]
    i=first
    while i!=last:
        i=(i+1)%n
        result.append(np.asarray(points[i],float))
    return np.asarray(result)


def bezier_points(controls, steps=1001):
    p=np.asarray(controls,float)
    t=np.linspace(0.,1.,steps)[:,None]
    return (1-t)**3*p[0]+3*t*(1-t)**2*p[1]+3*t*t*(1-t)*p[2]+t**3*p[3]


def fit_error(points, controls):
    candidates=np.concatenate([bezier_points(c) for c in controls])
    distances=np.linalg.norm(points[:,None,:]-candidates[None,:,:],axis=2).min(axis=1)
    return dict(max=float(distances.max()),rms=float(np.sqrt(np.mean(distances**2))),
                per_sample=[round(float(x),5) for x in distances])


def fit_circle(points):
    points=np.asarray(points,float)
    a=np.column_stack((2*points[:,0],2*points[:,1],np.ones(len(points))))
    center_x,center_y,constant=np.linalg.lstsq(a,(points**2).sum(axis=1),rcond=None)[0]
    radius=math.sqrt(max(0.,constant+center_x**2+center_y**2))
    residual=np.linalg.norm(points-[center_x,center_y],axis=1)-radius
    return np.array([center_x,center_y]),radius,float(np.sqrt(np.mean(residual**2)))


def radial_error(controls,center,radius):
    sampled=np.concatenate([bezier_points(segment) for segment in controls])
    residual=np.abs(np.linalg.norm(sampled-np.asarray(center),axis=1)-radius)
    return dict(max=float(residual.max()),mean=float(residual.mean()),
                p95=float(np.percentile(residual,95)))


def tangent_turn(control):
    p=np.asarray(control,float)
    u=(p[1]-p[0]); v=p[3]-p[2]
    return float(math.atan2(abs(np.linalg.det(np.stack([u,v]))),np.dot(u,v)))


def norm(v):
    v=np.asarray(v,float)
    return np.round(v/np.linalg.norm(v),6).tolist()


def region_change(before,after,reference=None,scale=1):
    if before.ndim==3:
        changed=np.any(before!=after,axis=2)
    else:
        changed=before!=after
    count,labels,stats,_=cv2.connectedComponentsWithStats(changed.astype(np.uint8),8)
    components=[]
    for i in range(1,count):
        x,y,w,h,pixels=map(int,stats[i]); mask=labels==i
        row=dict(box_input_px=[x/scale,y/scale,(x+w)/scale,(y+h)/scale],
                 changed_area_px=pixels/scale**2)
        if reference is not None:
            prev_good=int(np.count_nonzero((before==reference)&mask))
            next_good=int(np.count_nonzero((after==reference)&mask))
            row.update(previous_matches_reference=prev_good, candidate_matches_reference=next_good,
                       net_matches_reference=next_good-prev_good)
        components.append(row)
    return sorted(components,key=lambda r:-r['changed_area_px'])


def path_output_offsets(svg,groups):
    paths=[p for p in ET.parse(svg).getroot() if p.tag.rsplit('}',1)[-1]=='path']
    ids=[]
    for group in groups:
        out=group.get('output')
        if out and (not ids or ids[-1]!=out['id']): ids.append(out['id'])
    assert len(ids)==len(paths),(len(ids),len(paths))
    result={}
    for output_id,path in zip(ids,paths):
        match=re.fullmatch(r'translate\(([-+0-9.eE]+),([-+0-9.eE]+)\)',path.get('transform',''))
        result[output_id]=dict(transform=[float(match.group(1)),float(match.group(2))],
                               fill=path.get('fill'),d=path.get('d'))
    return result


def compare_group(a,b,edit):
    points=a['smooth']['points']; n=len(points)
    removed,added,end=edit['removed'],edit['replacement'],edit['end']
    original_cuts=[i for i,v in enumerate(a['smooth']['cuts']) if v]
    previous=original_cuts[(original_cuts.index(removed)-1)%len(original_cuts)]
    support_points={tuple(x) for x in a['polygon']['points']}
    assert points==b['smooth']['points'] and a['polygon']==b['polygon']
    def selected(group, start, stop):
        cuts=[i for i,v in enumerate(group['smooth']['cuts']) if v]
        return group['fits'][cuts.index(start)]['controls'],group['fits'][cuts.index(stop)]['controls']
    old_controls=selected(a,previous,removed)
    new_controls=selected(b,previous,added)
    originals=point_span(points,previous,end)
    before=fit_error(originals,old_controls)
    after=fit_error(originals,new_controls)
    def segment(controls):
        p=np.asarray(controls,float)
        return dict(start=p[0].tolist(),c1=p[1].tolist(),c2=p[2].tolist(),end=p[3].tolist(),
                    start_tangent=norm(p[1]-p[0]),end_tangent=norm(p[3]-p[2]),
                    chord=float(np.linalg.norm(p[3]-p[0])))
    arc=point_span(points,previous,end)
    moved=np.asarray(points[removed],float)-np.asarray(points[added],float)
    inbound=np.asarray(points[end])-np.asarray(points[removed])
    first_cut=next(i for i,c in enumerate(a['smooth']['cuts']) if c)
    return dict(previous=previous,removed=removed,replacement=added,end=end,first_cut=first_cut,
        anchor_before=points[removed],anchor_after=points[added],corner=points[end],
        bridge_other_corner=points[(end+1)%n],support_distance=float(np.linalg.norm(moved)),
        support_steps=(removed-added)%n,
        removed_is_original=tuple(points[removed]) in support_points,
        replacement_is_original=tuple(points[added]) in support_points,
        before=before,after=after,previous_segments=[segment(c) for c in old_controls],
        candidate_segments=[segment(c) for c in new_controls],
        support_samples=arc.tolist(),
        incoming_to_corner=norm(inbound),
        edge_from_corner=norm(np.asarray(points[(end+1)%n])-np.asarray(points[end])))


def run(root,output):
    output.mkdir(parents=True,exist_ok=False)
    trace=root/'junction-stability-trace'
    report={}
    for label in ('target','other_size','real_detail'):
        a=json.loads((trace/label/'previous-groups.json').read_text())
        b=json.loads((trace/label/'junction-back-groups.json').read_text())
        offsets=path_output_offsets(trace/label/'previous.svg',a)
        result=[]
        for i,g in enumerate(b):
            for edit in g['edits']:
                value=compare_group(a[i],g,edit)
                value['output']=g.get('output')
                first=np.asarray(a[i]['smooth']['points'][value['first_cut']],float)
                shift=np.asarray(offsets[g['output']['id']]['transform'],float)-first
                value['world_offset']=shift.tolist()
                value['world_anchor_before']=(np.asarray(value['anchor_before'])+shift).tolist()
                value['world_anchor_after']=(np.asarray(value['anchor_after'])+shift).tolist()
                value['world_corner']=(np.asarray(value['corner'])+shift).tolist()
                value['bridge_length']=float(np.linalg.norm(np.asarray(value['bridge_other_corner'])-np.asarray(value['corner'])))
                value['support_to_bridge_ratio']=value['support_distance']/value['bridge_length']
                # Fit a circle to the preceding, unaffected arc as a diagnostic
                # geometric continuation model. No reference vector is used.
                pts=a[i]['smooth']['points']
                upstream=point_span(pts,value['previous'],value['removed'])
                center,radius,model_rms=fit_circle(upstream)
                value['upstream_circle_model']=dict(center=(center+shift).tolist(),radius=radius,rms=model_rms)
                def controls_at(group,start):
                    cut_indices=[j for j,v in enumerate(group['smooth']['cuts']) if v]
                    return np.asarray(group['fits'][cut_indices.index(start)]['controls'],float)
                before_controls=[controls_at(a[i],value['previous']),controls_at(a[i],value['removed'])]
                after_controls=[controls_at(b[i],value['previous']),controls_at(b[i],value['replacement'])]
                value['upstream_circle_model']['previous_arc']=radial_error(before_controls,center,radius)
                value['upstream_circle_model']['candidate_arc']=radial_error(after_controls,center,radius)
                terminal=before_controls[1]
                value['upstream_circle_model']['expected_terminal_turn']=float(
                    np.linalg.norm(terminal[-1]-terminal[0])/radius)
                value['upstream_circle_model']['actual_terminal_turn']=tangent_turn(terminal)
                vectors=np.diff(upstream,axis=0)
                headings=np.unwrap(np.arctan2(vectors[:,1],vectors[:,0]))
                net_turn=abs(float(headings[-1]-headings[0]))
                run_length=float(np.linalg.norm(vectors,axis=1).sum())
                value['upstream_turn_model']=dict(net_turn=net_turn,arc_length=run_length,
                    predicted_terminal_turn=net_turn/run_length*float(np.linalg.norm(terminal[-1]-terminal[0])),
                    actual_terminal_turn=tangent_turn(terminal))
                result.append(value)
        report[label]=dict(changes=result)
        print(label,'edits',len(result),[(v['support_steps'],v['before']['max'],v['after']['max'],
                                           v['world_offset']) for v in result],flush=True)
    for label,case in [('target','thin-neck-192-phase0.5'),('other_size','thin-neck-384-phase0.5')]:
        old=root/'seam-contour-combined-controlled/junction-tip-counterexamples'/case
        new=root/'neck-junction-full/junction-tip-counterexamples'/case
        ref=root/'junction-tip-counterexamples'/case
        a=read_labels(old/'contour-guard-final.png')
        b=read_labels(new/'contour-guard-final.png')
        reference=read_labels(ref/'reference.png')
        report[label]['render']=dict(changed=region_change(a,b,reference,4),
                                     all_reference_mismatch_before=int(np.count_nonzero(a!=reference))/16,
                                     all_reference_mismatch_after=int(np.count_nonzero(b!=reference))/16)
        print(label,'changed render',report[label]['render']['changed'][:8],flush=True)
    old=root/'seam-contour-combined-real/Mickey_Mouse/contour-guard.png'
    new=root/'neck-junction-real/Mickey_Mouse/contour-guard.png'
    a=np.asarray(Image.open(old).convert('RGB'));b=np.asarray(Image.open(new).convert('RGB'))
    report['real_detail']['render']=dict(changed=region_change(a,b,scale=1),
                                          changed_rgb_gt8=int(np.count_nonzero(np.abs(a.astype(np.int16)-b.astype(np.int16)).max(axis=2)>8)))
    with Image.open(root/'junction-tip-regressions/Mickey_Mouse/prepared.png') as im:
        original=np.asarray(im.convert('RGB'),dtype=np.int16)
    boxes=report['real_detail']['render']['changed']
    for row in boxes:
        l,t,r,bt=[int(x) for x in row['box_input_px']]
        aa=a[t:bt,l:r].astype(np.int16);bb=b[t:bt,l:r].astype(np.int16);o=original[t:bt,l:r]
        row['rgb_error_to_prepared_before']=float(np.abs(aa-o).mean())
        row['rgb_error_to_prepared_after']=float(np.abs(bb-o).mean())
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();run(a.root,a.output)
