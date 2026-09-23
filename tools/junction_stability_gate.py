"""Three-case geometry/visual gate before any wider validation."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

from src.svg_postprocess import simplify_svg_colors
from tools.geometry_experiment import render, read_labels
from tools.geometry_metrics import geometry_metrics
from tools.local_split_fixtures import SCENES
from tools.local_split_metrics import topology

ET.register_namespace('', 'http://www.w3.org/2000/svg')


def crop_svg(source, target, box, scale_factor=1):
    root=ET.parse(source).getroot()
    width,height=[float(root.get(k)) for k in ('width','height')]
    view=[float(v) for v in root.get('viewBox',f'0 0 {width} {height}').split()]
    l,t,r,b=box
    root.set('width',str(r-l));root.set('height',str(b-t))
    root.set('viewBox',f'{view[0]+l*view[2]/width} {view[1]+t*view[3]/height} '
                       f'{(r-l)*view[2]/width} {(b-t)*view[3]/height}')
    ET.ElementTree(root).write(target,encoding='unicode')


def run(root,output,node):
    output.mkdir(parents=True,exist_ok=False)
    probe=root/'junction-curvature-local'
    cases=[('target','thin-neck-192-phase0.5',(114,68,145,97)),
           ('other_size','thin-neck-384-phase0.5',(118,92,171,154)),
           ('real_detail','Mickey_Mouse',(125,307,163,381))]
    report={}
    jobs=[]
    for label,name,box in cases:
        family='junction-tip-regressions' if label=='real_detail' else 'junction-tip-counterexamples'
        old=root/family/name
        previous_root=root/('seam-contour-combined-real' if label=='real_detail' else 'seam-contour-combined-controlled')
        previous=previous_root/(name if label=='real_detail' else f'{family}/{name}')/'contour-guard-final.svg'
        current_root=root/('neck-junction-real' if label=='real_detail' else 'neck-junction-full')
        current=current_root/(name if label=='real_detail' else f'{family}/{name}')/'contour-guard-final.svg'
        sources={'contact-tip':old/'contact-tip-final.svg','previous':previous,'junction-back':current}
        raw=(probe/label/'curvature-back.svg').read_text(encoding='utf-8')
        candidate=output/f'{label}-curvature-final.svg'
        candidate.write_text(simplify_svg_colors(raw)[0],encoding='utf-8')
        sources['curvature-back']=candidate
        record=dict(name=name,exact_previous=candidate.read_bytes()==previous.read_bytes(),
                    exact_junction=candidate.read_bytes()==current.read_bytes())
        report[label]=record
        for mode,path in sources.items():
            if mode=='curvature-back':
                jobs.append(dict(input=str(path.resolve()),output=str((output/f'{label}-{mode}.png').resolve()),
                                 scale=1 if label=='real_detail' else 4))
            view=output/f'{label}-{mode}-zoom.svg'
            crop_svg(path,view,box)
            jobs.append(dict(input=str(view.resolve()),output=str(view.with_suffix('.png').resolve()),scale=16))
        if label!='real_detail':
            reference=output/f'{label}-reference-zoom.svg'
            crop_svg(old/'reference.svg',reference,box)
            jobs.append(dict(input=str(reference.resolve()),output=str(reference.with_suffix('.png').resolve()),scale=16))
    report['renderer']=render(node,output,'local-gate',jobs)
    for label,name,box in cases:
        row=report[label]
        if label=='real_detail':
            a=np.asarray(Image.open(root/'seam-contour-combined-real'/name/'contour-guard.png').convert('RGB'))
            b=np.asarray(Image.open(output/f'{label}-curvature-back.png').convert('RGB'))
            row['rgb_changed_from_previous']=int(np.count_nonzero(np.any(a!=b,axis=2)))
            row['rgb_gt8']=int(np.count_nonzero(np.max(np.abs(a.astype(np.int16)-b.astype(np.int16)),axis=2)>8))
        else:
            old=root/'junction-tip-counterexamples'/name
            previous=json.loads((root/'junction-tip-counterexamples/report.json').read_text())
            previous=next(r for r in previous['rows'] if r['case']==name)
            actual=read_labels(output/f'{label}-curvature-back.png')
            ref=read_labels(old/'reference.png')
            row.update(geometry_metrics(ref,actual,4))
            row['rendered_topology']=topology(actual)
            row['local']={}
            for region,rect in SCENES['thin-neck']['regions'].items():
                l,t,r,b=[round((x*previous['size']/192+previous['phase'])*4) for x in rect]
                a,c=ref[t:b,l:r],actual[t:b,l:r]
                row['local'][region]=dict(uncovered=float(np.count_nonzero((a!=0)&(c==0))/16),
                                          mismatch=float(np.count_nonzero(a!=c)/16))
            reference_zoom=read_labels(output/f'{label}-reference-zoom.png')
            row['zoom']={}
            for mode in ('contact-tip','previous','junction-back','curvature-back'):
                candidate_zoom=read_labels(output/f'{label}-{mode}-zoom.png')
                from tools.geometry_metrics import mask_metrics
                row['zoom'][mode]=mask_metrics(reference_zoom==1,candidate_zoom==1,16)
        print(label,'exact-prev',row['exact_previous'],'exact-junction',row['exact_junction'],
              'max',row.get('silhouette',{}).get('boundary_max_px'),
              'mismatch',row.get('mismatch_area_px'),'rgb-change',row.get('rgb_changed_from_previous'),flush=True)
    assert report['target']['exact_junction']
    assert report['other_size']['exact_previous'] and report['real_detail']['exact_previous']
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--node',required=True)
    a=p.parse_args();run(a.root,a.output,a.node)
