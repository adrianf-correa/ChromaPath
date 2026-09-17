"""Compare saved local/full audits and make diagnostic views, without retracing."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import cv2
import numpy as np
from PIL import Image, ImageDraw

from tools.geometry_experiment import render, read_labels
from tools.geometry_metrics import mask_metrics
from tools.local_split_acceptance import failures

ET.register_namespace('', 'http://www.w3.org/2000/svg')


def review(root, output, node):
    output.mkdir(parents=True, exist_ok=False)
    baseline = root / 'seam-contour-combined-controlled'
    before = {r['case']: r for r in json.loads((baseline/'report.json').read_text())['rows']}
    result = {'controlled': [], 'real': []}
    for family in ('neck-fit-full', 'neck-junction-full'):
        current = root/family
        changed = []
        for row in json.loads((current/'report.json').read_text())['rows']:
            a,b = before[row['case']]['variants']['contour-guard'],row['variants']['contour-guard']
            suffix = Path(row['family'])/row['case']/'contour-guard-final.svg'
            if (baseline/suffix).read_bytes() != (current/suffix).read_bytes():
                changed.append(dict(case=row['case'], before=a, after=b))
        result['controlled'].append(dict(variant=family, failures=failures([current/'report.json'],'contour-guard'),
                                          changed=changed, unchanged_svg=54-len(changed)))
    # Real inputs have no vector truth: report differences, not an invented score.
    old_real = root/'seam-contour-combined-real'
    for row in json.loads((root/'neck-junction-real/report.json').read_text())['rows']:
        case=row['case']
        old=old_real/case/'contour-guard.png'
        new=root/'neck-junction-real'/case/'contour-guard.png'
        a=np.asarray(Image.open(old).convert('RGB'), dtype=np.int16)
        b=np.asarray(Image.open(new).convert('RGB'), dtype=np.int16)
        delta=np.abs(a-b)
        record=dict(case=case, render_equal=bool(np.array_equal(a,b)),
                    changed_pixels=int(np.count_nonzero(delta.max(axis=2))),
                    changed_pixels_gt8=int(np.count_nonzero(delta.max(axis=2)>8)))
        if not record['render_equal']:
            mask=(delta.max(axis=2)>8).astype(np.uint8)
            mask=cv2.dilate(mask,np.ones((9,9),np.uint8))
            count,_,stats,_=cv2.connectedComponentsWithStats(mask,connectivity=8)
            images=[Image.open(root/'junction-tip-regressions'/case/'prepared.png').convert('RGB'),
                    Image.open(old).convert('RGB'),Image.open(new).convert('RGB')]
            tiles=[]
            record['boxes']=[]
            for n,(x,y,w,h,area) in enumerate(stats[1:]):
                box=(max(0,int(x)-5),max(0,int(y)-5),min(a.shape[1],int(x+w)+5),min(a.shape[0],int(y+h)+5))
                record['boxes'].append(list(box))
                factor=min(10, max(2, 240//max(box[2]-box[0],box[3]-box[1])))
                tile=Image.new('RGB',((box[2]-box[0])*factor*3,(box[3]-box[1])*factor+24),'white')
                draw=ImageDraw.Draw(tile)
                for col,(label,im) in enumerate(zip(('Input','Previous experiment','Junction candidate'),images)):
                    crop=im.crop(box).resize(((box[2]-box[0])*factor,(box[3]-box[1])*factor),Image.Resampling.NEAREST)
                    left=col*crop.width
                    tile.paste(crop,(left,24)); draw.text((left+3,5),label,fill='black')
                dest=output/f'{case}-region-{n}.png'; tile.save(dest)
                tiles.append(str(dest))
            record['views']=tiles
        result['real'].append(record)
    # Pixel-independent geometric evidence: exact input/anchor/control samples.
    trace=root/'neck-fit-junction'
    traces={name:json.loads((trace/f'{name}-fit.json').read_text())[1]
            for name in ('control','contact-tip','return-right','junction-back')}
    result['causal_blue_paths']=traces
    candidate=traces['junction-back']; tip=traces['contact-tip']
    assert candidate['polygon']==tip['polygon']
    assert candidate['smooth']['points']==tip['smooth']['points']
    result['causality_checks']=dict(
        candidate_polygon_identical=True,candidate_smoothed_samples_identical=True,
        changed_cut_indices=[i for i,(a,b) in enumerate(zip(tip['smooth']['cuts'],candidate['smooth']['cuts'])) if a!=b],
        all_flo_fits_returned_one_curve=all(s['returned_curves']==1 for g in traces.values() for s in g['segments']))
    reference=root/'junction-tip-counterexamples/thin-neck-192-phase0.5/reference.svg'
    jobs=[]
    for name in ('control','contact-tip','junction-back'):
        svg=ET.Element('{http://www.w3.org/2000/svg}svg',width='384',height='464',viewBox='117 68 24 29')
        ET.SubElement(svg,'rect',x='117',y='68',width='24',height='29',fill='white')
        group=ET.SubElement(svg,'g',opacity='0.6')
        actual=ET.parse(trace/f'{name}-final.svg').getroot()
        for path in actual:
            if path.tag.endswith('path') and path.get('fill','').upper()!='#FEFEFE':
                group.append(copy.deepcopy(path))
        refgroup=ET.SubElement(svg,'g',fill='none',stroke='#ef6548',**{'stroke-width':'0.12'})
        for child in ET.parse(reference).getroot():
            if child.tag.rsplit('}',1)[-1] == 'rect':
                continue
            item=copy.deepcopy(child)
            for shape in item.iter():
                if shape.tag.rsplit('}',1)[-1] in ('circle','path'):
                    shape.set('fill','none'); shape.set('stroke','#ef6548'); shape.set('stroke-width','0.12')
            refgroup.append(item)
        # Local trace is relative to the blue cluster bounding rectangle (19,44).
        # Diagnostic coordinates only; no fixture coordinates enter the fitter.
        for segment in traces[name]['segments']:
            x,y=segment['controls'][0]; x+=19; y+=44
            ET.SubElement(svg,'circle',cx=str(x),cy=str(y),r='0.16',fill='#1c5cff')
        path=output/f'{name}-junction-overlay.svg'
        ET.ElementTree(svg).write(path,encoding='unicode')
        jobs.append(dict(input=str(path.resolve()),output=str(path.with_suffix('.png').resolve()),scale=1))
    for name in ('reference','control','contact-tip','junction-back'):
        source_svg=reference if name=='reference' else trace/f'{name}-final.svg'
        svg=ET.parse(source_svg).getroot()
        svg.set('width','72'); svg.set('height','66'); svg.set('viewBox','110 40 72 66')
        target=output/f'{name}-circle.svg'; ET.ElementTree(svg).write(target,encoding='unicode')
        for scale in (8,16):
            jobs.append(dict(input=str(target.resolve()),output=str((output/f'{name}-circle-{scale}.png').resolve()),scale=scale))
    result['renderer']=render(node,output,'overlays',jobs)
    result['fine_grid_circle']={}
    for scale in (8,16):
        reference_labels=read_labels(output/f'reference-circle-{scale}.png')
        result['fine_grid_circle'][str(scale)]={name:mask_metrics(reference_labels==1,read_labels(output/f'{name}-circle-{scale}.png')==1,scale)
                                               for name in ('control','contact-tip','junction-back')}
    source=root/'visioncortex-0.8.10'; rebuilt=root/'neck-fit-source-verify/visioncortex-0.8.10'
    paths=sorted(source.rglob('*.rs'))
    result['reconstructed_source']=dict(files=len(paths),
        byte_exact=sum(p.read_bytes()==(rebuilt/p.relative_to(source)).read_bytes() for p in paths),
        normalized_text_exact=sum(p.read_text()==(rebuilt/p.relative_to(source)).read_text() for p in paths),
        normalized_lines_exact=sum([line.rstrip() for line in p.read_text().splitlines()]==
                                   [line.rstrip() for line in (rebuilt/p.relative_to(source)).read_text().splitlines()] for p in paths))
    result['wasm_sha256']=hashlib.sha256((root/'target-neck-fit/wasm32-wasip1/release/chromapath-backend-probe.wasm').read_bytes()).hexdigest()
    result['rebuilt_wasm_sha256']=hashlib.sha256((root/'target-neck-rebuilt/wasm32-wasip1/release/chromapath-backend-probe.wasm').read_bytes()).hexdigest()
    result['rebuilt_target_outputs_exact']={name:all(
        (root/'neck-fit-rebuilt-check'/f'{name}{suffix}').read_bytes()==(trace/f'{name}{suffix}').read_bytes()
        for suffix in ('.svg','.rgba','-final.svg'))
        for name in ('control','contact-tip','return-right','junction-back')}
    assert all(result['rebuilt_target_outputs_exact'].values())
    result['disabled_baseline']=json.loads((root/'neck-fit-disabled/report.json').read_text())
    result['production_stages_identical']=json.loads((root/'neck-fit-production/report.json').read_text())['production_stages_identical']
    (output/'report.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ('causal_blue_paths','controlled','renderer','disabled_baseline')},indent=2))
    for comparison in result['controlled']:
        print(comparison['variant'],'unchanged',comparison['unchanged_svg'],'failures',comparison['failures'])
        for row in comparison['changed']:
            print(row['case'],'mismatch',row['before']['mismatch_area_px'],'->',row['after']['mismatch_area_px'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--node',required=True)
    a=p.parse_args(); review(a.root,a.output,a.node)
