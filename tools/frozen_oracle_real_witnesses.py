"""Minimal saved-pixel diagnostic for real-image proxy topology signals."""
import json
from pathlib import Path
import hashlib
import numpy as np
from PIL import Image
from tools import frozen_oracle_final_gate as gate
from tools import development_oos_review as review
from tools.oos_abstract_discordance import painter
from tools.splice_raster_pixel_audit import parse
from tools.splice_arcs_decomposition import vector_subpaths,continuous_exposure,ribbon_area
from tools.splice_composite_context_audit import svg_parts


def run():
    ids=('detached-details-clean','detached-details-noisy','unique-detail-clean','unique-detail-noisy')
    result=[];signatures={}
    for case in ids:
        d=gate.OUT/case;fit=json.loads((d/'candidate-fit.json').read_text());v=json.loads((d/'gate-review.json').read_text())['validation']['proxy']
        diag=json.loads((d/'gate-diagnostic.json').read_text());fills=v['fixed_palette'];target=fills.index(v['target_fill'])
        record=dict(id=case,target_fill=v['target_fill'],scales={},emitted_controls=fit['emitted_controls'])
        parsed={n:parse((d/f'{n}.svg').read_text()) for n in ('normal','start')}
        native_reference=np.asarray(Image.open(d/'prepared.png').convert('RGB'))
        for scale in (4,8):
            box=[int(round(x*scale)) for x in diag['scales'][str(scale)]['changed_roi_native']]
            ims={n:np.asarray(Image.open(d/f'{n}-{scale}x.png').convert('RGB').crop(box)) for n in parsed}
            colors=[tuple(int(f[i:i+2],16) for i in (1,3,5)) for f in fills]
            labels={n:review.nearest_colors(im,colors) for n,im in ims.items()}
            added=(labels['start']==target)&(labels['normal']!=target)
            lost=(labels['normal']==target)&(labels['start']!=target)
            witnesses=[]
            if case==ids[0]:
                for name,mask in (('new_target_class',added),('lost_target_class',lost)):
                    for y,x in np.argwhere(mask):
                        pt=[float((x+box[0]+.5)/scale),float((y+box[1]+.5)/scale)]
                        witnesses.append(dict(kind=name,xy_native=pt,
                            prepared_native_rgb=native_reference[int(pt[1]),int(pt[0])].tolist(),
                            rgb={n:im[y,x].tolist() for n,im in ims.items()},
                            vector={n:painter(*parsed[n],pt) for n in parsed}))
            hashes={n:hashlib.sha256(im.tobytes()).hexdigest() for n,im in ims.items()}
            signatures.setdefault(str(scale),hashes)
            assert signatures[str(scale)]==hashes,'Do not generalize diagnosis if the saved local pixels differ'
            record['scales'][str(scale)]=dict(changed_roi_native=diag['scales'][str(scale)]['changed_roi_native'],
                identical_saved_normal_and_chosen_roi_across_four_cases=True,roi_sha256=hashes,
                new_target_class_area_px2=float(added.sum()/scale**2),lost_target_class_area_px2=float(lost.sum()/scale**2),
                witnesses=witnesses,
                new_target_class_vector_dominant_fill_counts={n:{f:sum(w['kind']=='new_target_class' and w['vector'][n]['dominant_fill']==f for w in witnesses) for f in fills} for n in parsed} if witnesses else None)
        result.append(record)
    representative=gate.OUT/ids[0]
    diag=json.loads((representative/'gate-diagnostic.json').read_text())
    changed=diag['geometry']['start']['changed_curves'][0]
    c0=np.asarray(changed['normal_controls']);c1=np.asarray(changed['candidate_controls']);pi=changed['path']
    paths,parts=svg_parts((representative/'normal.svg').read_text());exposure=[]
    for density in (65,257,513):
        higher=[vector_subpaths(paths,parts,k,density) for k in range(pi+1,len(paths))]
        measure=continuous_exposure(c0,c1,higher,-1 if ribbon_area(c0,c1)>0 else 1,t_count=513,u_count=16)
        exposure.append(dict(polygon_samples_per_curve=density,**measure))
    gate.audit.save(gate.OUT/'real-proxy-witnesses.json',dict(cases=result,
        representative_vector_exposure_quadrature=exposure,
        exposure_caveat='Numerical ribbon quadrature and dense polygon winding, not exact topology or ideal vector ground truth.',
        interpretation='Palette labels are not path ownership. Analytic painter identifies vector dominant fill at class-change cells; no inference of disconnection from class component count.',
        no_new_fits_renders_candidates_scores=True))
    for row in result:
        print(row['id'],[(s,v['new_target_class_area_px2'],v['lost_target_class_area_px2'],v['new_target_class_vector_dominant_fill_counts']) for s,v in row['scales'].items()],flush=True)


if __name__=='__main__':run()
