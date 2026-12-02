"""Presentation only: read frozen renders/measurements; never fit or score.

The non-perturbed independent 8x images supply both 1x views (the existing
area integration) and 8x crops. Difference images are channelwise visual
encodings, with one labelled fixed gain, not new quality metrics.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import unicodedata

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from tools import equivalent_frozen_gate as execution
from tools.splice_raster_stability_audit import block_mean

GATE=execution.OUT
OUT=GATE.parent/'frozen-oracle-product-review'
GAIN=8
SCALE=8
FONT=Path('C:/Windows/Fonts/segoeui.ttf')


def sha(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(8*1024*1024),b''):digest.update(chunk)
    return digest.hexdigest()


def rgb_view(values):
    return np.clip(np.rint(values),0,255).astype(np.uint8)


def difference_display(a,b,gain=GAIN):
    if a.shape!=b.shape:raise ValueError('Unaligned visual comparison')
    return rgb_view(np.abs(a.astype(np.float64)-b.astype(np.float64))*gain)


def visible_bbox(a,b,scale=SCALE,context=2):
    """Exact nonzero composed RGB differences; no tolerance or score."""
    if a.shape!=b.shape:raise ValueError('Unaligned saved renders')
    bounds=None
    for top in range(0,len(a),512):
        changed=np.any(a[top:top+512]!=b[top:top+512],axis=2)
        yy,xx=np.where(changed)
        if not len(xx):continue
        local=[int(xx.min()),top+int(yy.min()),int(xx.max())+1,top+int(yy.max())+1]
        bounds=local if bounds is None else [min(bounds[0],local[0]),min(bounds[1],local[1]),max(bounds[2],local[2]),max(bounds[3],local[3])]
    if bounds is None:return None
    h,w=a.shape[:2]
    native=[max(0,bounds[0]//scale-context),max(0,bounds[1]//scale-context),
            min(w//scale,math.ceil(bounds[2]/scale)+context),min(h//scale,math.ceil(bounds[3]/scale)+context)]
    return dict(changed_bbox_8x=bounds,changed_bbox_native=[x/scale for x in bounds],crop_native=native,context_native_px=context)


def font(size=19):return ImageFont.truetype(str(FONT),size)


def wrapped(draw,text,xy,width,size=19,fill='#182536'):
    x,y=xy;f=font(size);line=''
    for word in text.split():
        test=(line+' '+word).strip()
        if draw.textlength(test,font=f)>width and line:
            draw.text((x,y),line,font=f,fill=fill);y+=size+8;line=word
        else:line=test
    if line:draw.text((x,y),line,font=f,fill=fill);y+=size+8
    return y


def paste_fitted(board,im,box):
    x,y,w,h=box;tile=im.copy();tile.thumbnail((w,h),Image.Resampling.LANCZOS)
    board.paste(tile,(x+(w-tile.width)//2,y+(h-tile.height)//2))


def save_image(path,array):Image.fromarray(np.asarray(array,dtype=np.uint8)).save(path,optimize=True)


def observations(record):
    deltas=record['delta_vs_normal'];a,b=deltas['4'],deltas['8']
    def pair(field):return f"{a[field]:+.6g} / {b[field]:+.6g}".replace('.',',')
    fill=record['full_independent']['proxy']['target_fill']
    colour='vermelho' if fill=='#EB1C22' else 'ciano'
    improves=f"start melhora a preferência RGB pareada e reduz a área cromática incorreta: {pair('area')} px² (4× / 8×)."
    worsens=f"Excesso de {colour}: {pair('target_added')} px²."
    if b['target_boundary']['boundary_mean_px']>0:
        worsens+=' Borda média piora +0,019037 / +0,036770 px; p95 +0,060537 px somente em 4×.'
    else:worsens+=' A recuperação de cobertura é maior que o ganho de excesso; borda média melhora.'
    coverage=f"Falta de {colour}: {pair('target_missing')} px². Máximo de borda não aumenta."
    contact_changed=any(v['target_contact_before']!=v['target_contact_after'] for v in deltas.values())
    topo_changed=any(v['region_topology_changes'] for v in deltas.values())
    contact='Contatos de paleta mudam' if contact_changed else 'Contatos de paleta iguais'
    if topo_changed:
        topo='componentes raster da classe mudam (8×: 1506 → 1534 em 4-conectividade); furos 3 → 3. Isso NÃO demonstra desconexão vetorial.'
    else:topo='componentes e furos iguais. Sem nova desconexão vetorial demonstrada.'
    geometric=record['affected_region']['changed_curves'][0]['geometry_distance']['bidirectional_max_px']
    return dict(improves=improves,worsens=worsens,coverage=coverage,
        geometry=f"Uma borda do preenchimento {colour} muda ~{geometric:.3f} px; fills, ordem dos paths e endpoints preservados.",
        contact_topology=contact+'; '+topo,
        visibility='Perceptibilidade sem zoom: inspeção visual 1× pendente; avaliação humana não preenchida.',
        product_choice=None,existing_measurements_only=True)


def make_case(record,index):
    source=GATE/record['id'];slug=unicodedata.normalize('NFKD',record['id']).encode('ascii','ignore').decode().lower().replace(' ','-')
    directory=OUT/'cases'/f'{index:02d}-{slug}';directory.mkdir(parents=True,exist_ok=True)
    with Image.open(source/'prepared.png') as im:
        rgba=im.convert('RGBA');raw_reference=np.asarray(rgba.convert('RGB'))
        reference=np.asarray(Image.alpha_composite(Image.new('RGBA',rgba.size,'white'),rgba).convert('RGB'))
    arrays={}
    for name in ('normal','start'):
        with Image.open(source/f'{name}-8x.png') as im:arrays[name]=np.asarray(im.convert('RGB'))
    roi=visible_bbox(arrays['normal'],arrays['start']);assert roi is not None
    x0,y0,x1,y1=roi['crop_native'];zoom_box=(slice(y0*SCALE,y1*SCALE),slice(x0*SCALE,x1*SCALE))
    images={};images['reference']=Image.fromarray(reference);images['reference-gate']=Image.fromarray(raw_reference)
    images['reference-context']=images['reference'].copy()
    ImageDraw.Draw(images['reference-context']).rectangle((x0,y0,x1,y1),outline='#b824a8',width=2)
    images['reference-gate-context']=images['reference-gate'].copy()
    ImageDraw.Draw(images['reference-gate-context']).rectangle((x0,y0,x1,y1),outline='#b824a8',width=2)
    images['reference-zoom']=Image.fromarray(reference[y0:y1,x0:x1]).resize(((x1-x0)*SCALE,(y1-y0)*SCALE),Image.Resampling.NEAREST)
    images['reference-gate-zoom']=Image.fromarray(raw_reference[y0:y1,x0:x1]).resize(((x1-x0)*SCALE,(y1-y0)*SCALE),Image.Resampling.NEAREST)
    native={name:block_mean(image,SCALE) for name,image in arrays.items()}
    for name in ('normal','start'):
        images[name]=Image.fromarray(rgb_view(native[name]))
        images[name+'-zoom']=Image.fromarray(arrays[name][zoom_box])
        for label,ref in (('reference',reference),('gate',raw_reference)):
            images[f'diff-{name}-{label}']=Image.fromarray(difference_display(native[name],ref))
            images[f'diff-{name}-{label}-raw']=Image.fromarray(difference_display(native[name],ref,1))
            images[f'diff-{name}-{label}-zoom']=Image.fromarray(difference_display(arrays[name][zoom_box],np.asarray(images['reference-zoom' if label=='reference' else 'reference-gate-zoom'])))
    images['diff-normal-start']=Image.fromarray(difference_display(native['normal'],native['start']))
    images['diff-normal-start-zoom']=Image.fromarray(difference_display(arrays['normal'][zoom_box],arrays['start'][zoom_box]))
    changed=np.any(arrays['normal'][zoom_box]!=arrays['start'][zoom_box],axis=2)
    mask=np.full((*changed.shape,3),245,dtype=np.uint8);mask[changed]=(207,29,157)
    images['changed-zoom-mask']=Image.fromarray(mask)
    for name,image in images.items():image.save(directory/f'{name}.png',optimize=True)
    notes=observations(record)
    case=dict(id=record['id'],slug=directory.name,index=index,size=list(reference.shape[1::-1]),directory=str(directory),
        roi=roi,images={n:str((directory/f'{n}.png').relative_to(OUT)).replace('\\','/') for n in images},
        notes=notes,existing_delta_vs_normal=deepcopy(record['delta_vs_normal']),
        existing_affected_region=deepcopy(record['affected_region']),
        source_render='Existing non-perturbed independent 8x PNG; native display is existing block_mean integration, rounded only for PNG display.',
        reference_display='Prepared RGBA over white for product view; separate RGB-with-alpha-discarded gate view. No score/reference definition changed.',
        difference_encoding='Channelwise absolute RGB, fixed display gain 8 (also raw gain 1); no aggregation, ranking, classification threshold or new quality metric.')
    case_board(case,images,directory/'comparison.png')
    case['comparison']=str((directory/'comparison.png').relative_to(OUT)).replace('\\','/')
    del arrays,native
    return case


def case_board(case,images,destination):
    width=1320;gap=24;col=(width-4*gap)//3
    zh=max(images[n].height for n in ('reference-zoom','normal-zoom','start-zoom'))
    height=100+360+320+zh+60+850
    board=Image.new('RGB',(width,height),'#f6f8fb');draw=ImageDraw.Draw(board)
    draw.text((gap,20),case['id']+' — revisão de produto',font=font(29),fill='#15283d')
    draw.text((gap,61),'Visão geral reduzida. Inspeção sem zoom: use os PNGs nativos / controle 1× da revisão.',font=font(18),fill='#33465b')
    for j,(name,title) in enumerate((('reference-context','1. Referência (caixa = zoom)'),('normal','2. Normal'),('start','3. Start escolhido'))):
        x=gap+j*(col+gap);draw.text((x,107),title,font=font(18),fill='#15283d')
        paste_fitted(board,images[name],(x,140,col,295))
    for j,(name,title) in enumerate((('diff-normal-reference','4. Normal × referência'),('diff-start-reference','5. Start × referência'),('diff-normal-start','Localização: normal × start'))):
        x=gap+j*(col+gap);draw.text((x,468),title,font=font(18),fill='#15283d')
        paste_fitted(board,images[name],(x,503,col,238))
    draw.text((gap,750),'Mapas: |diferença RGB|, brilho ×8 fixo. Preto = RGB igual; sem novo score. Sem autoescala por caso.',font=font(17),fill='#33465b')
    y=803
    for j,(name,title) in enumerate((('reference-zoom','6. Zoom 8× — raster (sem filtro)'),('normal-zoom','6. Zoom 8× — normal'),('start-zoom','6. Zoom 8× — start'))):
        x=gap+j*(col+gap);draw.text((x,y),title,font=font(18),fill='#15283d')
        tile=images[name];assert tile.width<=col,'Increase figure width, never silently rescale the zoom'
        board.paste(tile,(x+(col-tile.width)//2,y+35))
    y+=zh+60
    for key in ('improves','worsens','coverage','geometry','contact_topology','visibility'):
        y=wrapped(draw,case['notes'][key],(gap,y),width-2*gap,18)
    if case['id']=='Cubo mágico':
        y=wrapped(draw,'Cubo: esta referência visual conserva alpha sobre branco. Os valores são os do gate RGB sem alpha; mapas dessa referência também estão disponíveis, sem recalcular scores.',(gap,y),width-2*gap,17)
    assert y+24<=height,'Caption overflow'
    board.crop((0,0,width,y+24)).save(destination,optimize=True)


def overview(cases):
    col=400;gap=20;width=gap+(col+gap)*len(cases);rows=[('reference-context','Referência · caixa = zoom'),('normal','Normal'),('start','Start'),('diff-normal-reference','Normal × referência · brilho ×8'),('diff-start-reference','Start × referência · brilho ×8'),('normal-zoom','Região alterada · normal · zoom 4×'),('start-zoom','Região alterada · start · zoom 4×')]
    loaded=[{name:Image.open(OUT/c['images'][name]).convert('RGB') for name,_ in rows} for c in cases]
    zoom_height=max(math.ceil(im['normal-zoom'].height/2) for im in loaded)
    heights=[275]*5+[zoom_height+42]*2
    height=145+sum(heights)+len(rows)*22+350
    board=Image.new('RGB',(width,height),'#f6f8fb');draw=ImageDraw.Draw(board)
    draw.text((gap,16),'Cinco escolhas start — decisão de produto pendente',font=font(31),fill='#15283d')
    draw.text((gap,59),'Visão de conjunto reduzida; não substitui 1×. Mapas com ganho visual fixo ×8, não novos scores.',font=font(20),fill='#33465b')
    for j,c in enumerate(cases):draw.text((gap+j*(col+gap),102),c['id'],font=font(20),fill='#15283d')
    top=145
    for (name,label),rh in zip(rows,heights):
        for j,im in enumerate(loaded):
            x=gap+j*(col+gap);draw.text((x,top),label,font=font(17),fill='#15283d')
            if name.endswith('-zoom'):
                tile=im[name].resize((im[name].width//2,im[name].height//2),Image.Resampling.BOX)
                assert tile.width<=col;board.paste(tile,(x+(col-tile.width)//2,top+35))
            else:paste_fitted(board,im[name],(x,top+32,col,rh-40))
        top+=rh+22
    ends=[]
    for j,c in enumerate(cases):
        x=gap+j*(col+gap);a,b=c['existing_delta_vs_normal']['4'],c['existing_delta_vs_normal']['8']
        text=f"Medidas salvas (4× / 8×): área {a['area']:+g} / {b['area']:+g} px²; excesso {a['target_added']:+g} / {b['target_added']:+g} px²."
        y=wrapped(draw,text,(x,top),col,18)
        ends.append(wrapped(draw,'A aceitável · B limitação perceptível · C inaceitável. Nenhuma escolha preenchida.',(x,y+8),col,17))
    assert max(ends)+24<=height,'Summary caption overflow'
    board.crop((0,0,width,max(ends)+24)).save(OUT/'prancha-cinco-casos.png',optimize=True)


def write_review(cases):
    template=Path('tools/gate_product_review_template.html').read_text(encoding='utf-8')
    data=json.dumps(cases,ensure_ascii=True).replace('</','<\\/')
    (OUT/'index.html').write_text(template.replace('__REVIEW_DATA__',data),encoding='utf-8')
    lines=['# Revisão visual para decisão de produto','',
        'Candidata congelada; gate B não alterado. Esta revisão não escolhe A/B/C automaticamente.','',
        'Abra index.html para alternar referência/normal/start em 1× e os mapas/zooms; a prancha PNG reúne os cinco casos lado a lado.',
        'A = trade-off aceitável. B = perceptível, aceitável como limitação conhecida. C = inaceitável para integração. Escolhas inicialmente em branco.','',
        '## Como ler','',
        '- Visão geral/prancha são reduzidas, não teste perceptual em tamanho normal. O controle 1× mostra um pixel do raster por pixel CSS; use navegador em 100%.',
        '- Normal/start: renders independentes 8× não perturbados já salvos, integrados com a função existente para 1×. Não são novos fits/renders/scores.',
        '- Zoom 8×: recorte dos mesmos renders, pixels sem reamostragem; referência raster ampliada por nearest. A prancha usa zoom 4× derivado de 8×, explicitamente indicado.',
        '- Recortes: bbox dos pixels RGB realmente diferentes entre normal/start na composição final, mais dois pixels nativos de contexto; não toda a imagem ou todo o hull oculto.',
        '- Mapas: diferença RGB absoluta por canal. Brilho ×8 fixo em todos os casos; versão bruta ×1 também exportada. Preto = igualdade; saturação é apenas visual. Não há média, MSE, threshold, ranking, contagem/novo score.',
        '- No Cubo, vista de produto preserva alpha sobre branco; referência RGB usada pelo gate descarta alpha. As duas versões e seus mapas são acessíveis e claramente separadas. As medidas permanecem as originais, não recalculadas.',
        '- Topologia/contatos são proxies de paleta; mudança de componentes raster não prova desconexão vetorial. Os quatro casos ciano/azul são correlacionados.','',
        '## Casos','']
    for c in cases:
        lines+=['### '+c['id'],'',f"![Comparação]({c['comparison']})",'']
        for key in ('improves','worsens','coverage','geometry','contact_topology','visibility'):lines.append('- '+c['notes'][key])
        lines+=['','Decisão humana: **não preenchida** (A / B / C).','']
    (OUT/'README.md').write_text('\n'.join(lines),encoding='utf-8')


def main():
    OUT.mkdir(parents=True,exist_ok=True);before=execution.state()
    summary=json.loads((GATE/'gate-summary.json').read_text(encoding='utf-8'))
    selected=[r for r in summary['cases'] if r['kind']=='real' and r['winner']=='start'];assert len(selected)==5
    used=[GATE/n for n in ('gate-summary.json','gate-decision.json','gate-results.json','preregistration.json','corpus-frozen.json','final-preservation.json')]
    for r in selected:used += [GATE/r['id']/n for n in ('prepared.png','normal.svg','start.svg','normal-8x.png','start-8x.png','gate-review.json')]
    source_hashes={str(p):sha(p) for p in used};cases=[]
    for i,r in enumerate(selected,1):
        print('VISUAL REVIEW',r['id'],flush=True);cases.append(make_case(r,i))
    overview(cases);write_review(cases)
    after=execution.state();assert before==after
    assert source_hashes=={str(p):sha(p) for p in used},'Frozen source data changed'
    manifest=dict(cases=cases,source_sha256=source_hashes,preservation=after,
        all_five_present=True,new_fits=0,new_renders=0,new_scores=0,new_metrics=0,
        no_candidate_src_rust_production_corpus_changes=True,no_commit_or_push=True,
        visual_observations_pending=True,product_decisions_all_unset=True,
        source_note='Visual review only; full gate measurements copied verbatim. Display alpha composition/gain/quantization do not replace the frozen metric.')
    (OUT/'review-manifest.json').write_text(json.dumps(manifest,ensure_ascii=True,indent=2),encoding='utf-8')
    print('FIVE CASES READY; frozen sources/candidate/corpus/production unchanged',flush=True)


def caption_review():
    manifest=json.loads((OUT/'review-manifest.json').read_text(encoding='utf-8'))
    observed=json.loads((OUT/'visual-observations.json').read_text(encoding='utf-8'))
    assert set(observed)=={c['id'] for c in manifest['cases']}
    for case in manifest['cases']:
        case['notes']['visibility']=observed[case['id']]
        directory=Path(case['directory']);images={k:Image.open(OUT/v).convert('RGB') for k,v in case['images'].items()}
        case_board(case,images,directory/'comparison.png')
    write_review(manifest['cases']);manifest['visual_observations_pending']=False
    manifest['visual_observation_note']='Subjective static inspection of native images and local zooms; not a blinded perceptual test, new metric, threshold or product decision.'
    (OUT/'review-manifest.json').write_text(json.dumps(manifest,ensure_ascii=True,indent=2),encoding='utf-8')
    print('Captions updated; product choices still unset. No fits/renders/scores.',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--captions-only',action='store_true')
    caption_review() if parser.parse_args().captions_only else main()
