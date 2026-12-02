"""Read saved gate results; diagnostic flags are not selection rules."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from tools import frozen_oracle_final_gate as gate
from tools import development_oos_review as review
from tools.geometry_metrics import palette_labels
from tools.geometry_fixtures import PALETTE
from tools.splice_tangent_oracle_audit import label_metrics
from tools.splice_raster_pixel_audit import parse
from tools.splice_raster_pixel_audit import paint_label,line_crossings
from tools.splice_arcs_decomposition import geometry_distance,ribbon_area

OUT=gate.OUT


def boundary_delta(a,b):
    return {k:None if a.get(k) is None or b.get(k) is None else b[k]-a[k]
            for k in ('boundary_mean_px','boundary_p95_px','boundary_max_px','xor_area_px')}


def topology_delta(a,b):
    return {color:{k:[a[color][k],b[color][k]] for k in ('components','holes') if a[color][k]!=b[color][k]}
            for color in a if any(a[color][k]!=b[color][k] for k in ('components','holes'))}


def controlled_record(row,r):
    independent=r['independent'];d=Path(row['directory']);deltas={}
    for s,v in independent.items():
        a=v['records']['normal'];b=v['records'][r['winner']]
        geo_a,geo_b=a['geometry'],b['geometry'];full_a,full_b=a['full'],b['full']
        deltas[s]=dict(area=v['winner_minus_normal'],regret=v['regret'],
            best=[n for n,x in v['areas'].items() if x==min(v['areas'].values())],
            silhouette=boundary_delta(geo_a['silhouette'],geo_b['silhouette']),
            regions={k:boundary_delta(geo_a['regions'][k],geo_b['regions'][k]) for k in geo_a['regions']},
            missing_coverage=geo_b['uncovered_area_px']-geo_a['uncovered_area_px'],
            intrusions=full_b['intrusions_px2']-full_a['intrusions_px2'],
            topology=topology_delta(full_a['topology'],full_b['topology']),
            contacts={k:full_b['contacts_grid_length_px'][k]-full_a['contacts_grid_length_px'][k] for k in full_a['contacts_grid_length_px']},
            per_color={k:{v:full_b['per_color'][k][v]-full_a['per_color'][k][v] for v in ('lost_px2','added_px2')} for k in full_a['per_color']})
        if r['winner']!='normal':
            ref=palette_labels(gate.audit.rgb(d/f'reference-{s}x.png'),PALETTE)
            contacts=label_metrics(ref,ref,int(s))['contacts_grid_length_px']
            deltas[s]['contacts_reference']=contacts
            deltas[s]['contacts_error_change']={k:abs(full_b['contacts_grid_length_px'][k]-contacts[k])-abs(full_a['contacts_grid_length_px'][k]-contacts[k]) for k in contacts}
    return dict(independent=independent,delta_vs_normal=deltas,
        new_numeric_worsening_not_material_verdict=any(x['area']>0 or x['missing_coverage']>0 or bool(x['topology']) or
            any(v is not None and v>0 for k,v in x['silhouette'].items() if k!='xor_area_px') or
            any(v is not None and v>0 for region in x['regions'].values() for k,v in region.items() if k!='xor_area_px') for x in deltas.values()))


def real_record(row,r):
    d=Path(row['directory']);saved=json.loads((d/'gate-review.json').read_text())['validation']
    proxy=saved['proxy'];details=saved['details'];deltas={}
    for s,v in proxy['scales'].items():
        a=v['records']['normal'];b=v['records'][r['winner']];aa=details[s]['records']['normal'];bb=details[s]['records'][r['winner']]
        deltas[s]=dict(area=v['winner_minus_normal'],regret=v['regret'],best=[n for n,x in v['areas'].items() if x==min(v['areas'].values())],
            target_boundary=boundary_delta(a['target_boundary'],b['target_boundary']),
            target_missing=b['target_missing_px2']-a['target_missing_px2'],target_added=b['target_added_px2']-a['target_added_px2'],
            target_contact_before=a['target_contact'],target_contact_after=b['target_contact'],
            target_topology_before=a['target_topology'],target_topology_after=b['target_topology'],
            silhouette=boundary_delta(aa['silhouette'],bb['silhouette']),
            region_topology_changes={k:[x['topology'],bb['regions'][k]['topology']] for k,x in aa['regions'].items() if x['topology']!=bb['regions'][k]['topology']},
            opaque_canvas_before=aa['opaque_canvas_coverage_vector_verified'],opaque_canvas_after=bb['opaque_canvas_coverage_vector_verified'])
    return dict(independent=proxy['scales'],full_independent=saved,delta_vs_normal=deltas,
        transparency_reference_caveat=row['transparent_pixels']>0,
        classification='alteração visualmente neutra relativa a normal' if r['winner']=='normal' else 'alteração; requer leitura das medidas proxy, sem ground truth vetorial')


def diagnose(row,r,independent):
    """Bounded geometry and saved-raster evidence, no new candidates/fits."""
    d=Path(row['directory']);best=independent['8']['areas'];alternative=min(best,key=best.get)
    modes=list(dict.fromkeys(['normal',r['winner'],alternative]));sources={n:parse((d/f'{n}.svg').read_text()) for n in modes}
    original=sources['normal'];geometry={}
    for n,p in sources.items():
        changes=[]
        for i,(a,b) in enumerate(zip(original[1],p[1])):
            for j,(ca,cb) in enumerate(zip(a,b)):
                if not np.array_equal(ca,cb):changes.append(dict(path=i,curve=j,distance=geometry_distance(ca,cb),signed_ribbon_px2=ribbon_area(ca,cb),normal_controls=ca.tolist(),candidate_controls=cb.tolist()))
        geometry[n]=dict(changed_curves=changes,path_count=len(p[0]),all_other_path_attributes_unchanged=all({k:v for k,v in a.attrib.items() if k!='d'}=={k:v for k,v in b.attrib.items() if k!='d'} for a,b in zip(original[0],p[0])))
    scales={}
    fit=json.loads((d/'candidate-fit.json').read_text())
    if 'scene' not in row:
        fill=json.loads((d/'gate-review.json').read_text())['validation']['proxy']['fixed_palette']
        palette=[tuple(int(f[i:i+2],16) for i in (1,3,5)) for f in fill]
    for s in (4,8):
        images={n:gate.audit.rgb(d/f'{n}-{s}x.png') for n in modes}
        ref=(gate.audit.rgb(d/f'reference-{s}x.png') if 'scene' in row else np.repeat(np.repeat(gate.audit.rgb(d/'prepared.png'),s,0),s,1))
        labs={n:palette_labels(im,PALETTE) if 'scene' in row else review.nearest_colors(im,palette) for n,im in images.items()}
        ref_labels=palette_labels(ref,PALETTE) if 'scene' in row else review.nearest_colors(ref,palette)
        diffs={};any_changed=np.zeros(ref.shape[:2],bool)
        for n in modes:
            changed=np.any(images[n]!=images['normal'],axis=2);any_changed|=changed
            corrected=(labs['normal']!=ref_labels)&(labs[n]==ref_labels)
            created=(labs['normal']==ref_labels)&(labs[n]!=ref_labels)
            diffs[n]=dict(changed_rgb_area_px2=float(changed.sum()/s**2),corrected_px2=float(corrected.sum()/s**2),new_incorrect_px2=float(created.sum()/s**2))
        ys,xs=np.where(any_changed);box=None
        if len(xs):
            box=[max(0,int(xs.min())-2*s),max(0,int(ys.min())-2*s),min(ref.shape[1],int(xs.max())+1+2*s),min(ref.shape[0],int(ys.max())+1+2*s)]
            board=Image.new('RGB',(800,220*(len(modes)+1)),'white')
            for i,(name,im) in enumerate([('reference',ref),*images.items()]):
                tile=Image.fromarray(im).crop(box);tile.thumbnail((800,195));board.paste(tile,(0,220*i+25));ImageDraw.Draw(board).text((4,220*i+4),name,fill='black')
            board.save(d/f'gate-diagnostic-{s}x.png')
        scales[str(s)]=dict(differences=diffs,changed_roi_native=None if box is None else [x/s for x in box])
    return dict(id=row['id'],winner=r['winner'],area_best8=alternative,geometry=geometry,scales=scales,
        caveat='Controls and continuous curve distance diagnose movement; raster topology alone is not proof of vector disconnection.')


def topology_witnesses(row,r):
    """Numerical winding/link check on affected one-cell raster components.

    Uses the already established analytic boundary crossings, not another
    renderer or a modified candidate. One-cell witnesses are diagnostics,
    never a veto, epsilon, or a selection policy.
    """
    import cv2
    d=Path(row['directory']);chosen=r['winner'];witnesses=[]
    parsed={n:parse((d/f'{n}.svg').read_text()) for n in ('normal',chosen)}
    for scale in (4,8):
        ims={n:gate.audit.rgb(d/f'{n}-{scale}x.png') for n in parsed}
        labs={n:palette_labels(im,PALETTE) for n,im in ims.items()}
        for color in (1,2):
            a=cv2.connectedComponentsWithStats((labs['normal']==color).astype('uint8'),connectivity=4)
            b=cv2.connectedComponentsWithStats((labs[chosen]==color).astype('uint8'),connectivity=4)
            if a[0]==b[0]:continue
            changed=np.any(ims['normal']!=ims[chosen],axis=2)
            affected=np.unique(b[1][changed & (labs[chosen]==color)])
            for component in affected:
                if component==0 or b[2][component,4]!=1:continue
                y,x=map(int,np.argwhere(b[1]==component)[0]);start=(np.array([x,y])+.5)/scale
                links=[]
                for dy,dx in ((-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)):
                    yy,xx=y+dy,x+dx
                    if not (0<=yy<b[1].shape[0] and 0<=xx<b[1].shape[1]):continue
                    other=int(b[1][yy,xx])
                    if other in (0,int(component)):continue
                    end=(np.array([xx,yy])+.5)/scale;proof={}
                    for n,(paths,groups) in parsed.items():
                        crossings=line_crossings(groups,start,end)
                        labels=[paint_label(paths,groups,start+t*(end-start)) for t in (0,.25,.5,.75,1)]
                        proof[n]=dict(crossings=crossings,vector_labels=labels,continuous_same_fill_link=not crossings and all(v==color for v in labels))
                    links.append(dict(to_native=end.tolist(),neighbor_component_area_px2=float(b[2][other,4]/scale**2),proof=proof))
                witnesses.append(dict(scale=scale,color=color,component_area_px2=1/scale**2,pixel_center_native=start.tolist(),
                    old_component=int(a[1][y,x]),reference_rgb=gate.audit.rgb(d/f'reference-{scale}x.png')[y,x].tolist(),
                    normal_rgb=ims['normal'][y,x].tolist(),chosen_rgb=ims[chosen][y,x].tolist(),
                    vector_center_labels={n:paint_label(*parsed[n],start) for n in parsed},links=links))
    return dict(id=row['id'],witnesses=witnesses,
        caveat='Numerical analytic-ray evidence at affected cells; not a formal global topology proof. No raster fragment is automatically a vector disconnection.')


def run():
    rows=json.loads((OUT/'corpus-frozen.json').read_text())['cases'];results={r['id']:r for r in json.loads((OUT/'gate-results.json').read_text())['cases']}
    records=[];diagnostics=[]
    for row in rows:
        r=results[row['id']]
        record=dict(id=r['id'],kind='controlled' if 'scene' in row else 'real',scope=row['scope'],status=r['status'])
        if r['status']!='assessable':record.update(reason=r['reason'],assessment='inconclusivo; sem escolha/regret atribuídos');records.append(record);continue
        detail=controlled_record(row,r) if 'scene' in row else real_record(row,r)
        aliases=r['aliases'];record.update(normal='normal',distinct_candidates=sorted(set(aliases.values())),aliases=aliases,winner=r['winner'],fallback=r['fallback'],
            stability='exact-alias' if len(set(aliases.values()))==1 else ('indistinct' if r['fallback'] else 'stable'),realizations=r['realizations'],paired=r['comparisons'],**detail)
        if r['winner']!='normal' or any(v['regret']>0 for v in detail['independent'].values()):
            target=Path(row['directory'])/'gate-diagnostic.json'
            if target.exists():diag=json.loads(target.read_text())
            else:diag=diagnose(row,r,detail['independent']);gate.audit.save(target,diag)
            diagnostics.append(diag)
        if 'scene' in row and r['winner']!='normal' and any(x['topology'] for x in detail['delta_vs_normal'].values()):
            t=Path(row['directory'])/'gate-topology-witnesses.json'
            if not t.exists():gate.audit.save(t,topology_witnesses(row,r))
            record['topology_witnesses']=json.loads(t.read_text())
        records.append(record)
    stats={}
    for kind in ('controlled','real'):
        group=[r for r in records if r['kind']==kind];assessed=[r for r in group if r['status']=='assessable'];others=[r for r in assessed if r['winner']!='normal']
        stats[kind]=dict(total=len(group),assessed=len(assessed),unassessed=len(group)-len(assessed),
            normal=sum(r['winner']=='normal' for r in assessed),other=len(others),abstention=sum(r['fallback'] and r['stability']!='exact-alias' for r in assessed),
            exact_alias_controls=sum(r['stability']=='exact-alias' for r in assessed),
            area_regret={s:dict(zero=sum(r['independent'][s]['regret']==0 for r in assessed),positive=sum(r['independent'][s]['regret']>0 for r in assessed),
                mean=float(np.mean([r['independent'][s]['regret'] for r in assessed])),median=float(np.median([r['independent'][s]['regret'] for r in assessed])),
                worst=max(r['independent'][s]['regret'] for r in assessed)) for s in ('4','8')},
            changed_ids=[r['id'] for r in others])
        if kind=='controlled':
            stats[kind]['numeric_signals_not_material_verdict']=dict(
                boundary_max_increase=sum(any(any(b.get('boundary_max_px') is not None and b['boundary_max_px']>0 for b in [v['silhouette'],*v['regions'].values()]) for v in r['delta_vs_normal'].values()) for r in assessed),
                boundary_mean_or_p95_increase=sum(any(any(b.get(k) is not None and b[k]>0 for b in [v['silhouette'],*v['regions'].values()] for k in ('boundary_mean_px','boundary_p95_px')) for v in r['delta_vs_normal'].values()) for r in assessed),
                missing_coverage_increase=sum(any(v['missing_coverage']>0 for v in r['delta_vs_normal'].values()) for r in assessed),
                intrusion_increase=sum(any(v['intrusions']>0 for v in r['delta_vs_normal'].values()) for r in assessed),
                contact_error_increase=sum(any(any(x>0 for x in v.get('contacts_error_change',{}).values()) for v in r['delta_vs_normal'].values()) for r in assessed),
                raster_components_or_holes_change=sum(any(v['topology'] for v in r['delta_vs_normal'].values()) for r in assessed),
                unstable_distinct=[r['id'] for r in assessed if r['stability']=='indistinct'])
        else:
            stats[kind]['numeric_signals_not_material_verdict']=dict(
                target_boundary_max_increase=sum(any(v['target_boundary']['boundary_max_px'] is not None and v['target_boundary']['boundary_max_px']>0 for v in r['delta_vs_normal'].values()) for r in assessed),
                target_missing_increase=sum(any(v['target_missing']>0 for v in r['delta_vs_normal'].values()) for r in assessed),
                target_contact_change=sum(any(v['target_contact_before']!=v['target_contact_after'] for v in r['delta_vs_normal'].values()) for r in assessed),
                raster_topology_change=sum(any(v['region_topology_changes'] for v in r['delta_vs_normal'].values()) for r in assessed),
                unstable_distinct=[r['id'] for r in assessed if r['stability']=='indistinct'])
    gate.audit.save(OUT/'gate-summary.json',dict(cases=records,statistics=stats,diagnostics=diagnostics,
        conclusion='Pending explicit materiality review; no automatic threshold/verdict',isolation=gate.verify()))
    lines=['# Gate reservado 54+12 — candidata congelada','',
        'Avaliação de uma intervenção local por input. Nenhuma alteração à candidata ou produção.',
        'Resultados indisponíveis NÃO contam como regret zero, normal escolhido ou aprovação.', '',
        '| Caso | Escopo | Variantes | Estabilidade | Escolha | Regret 4x / 8x |',
        '| --- | --- | --- | --- | --- | ---: |']
    for r in records:
        if r['status']!='assessable':lines.append(f"| {r['id']} | {r['scope']} | — | {r['status']} | indisponível | indisponível |");continue
        lines.append(f"| {r['id']} | {r['scope']} | {', '.join(r['distinct_candidates'])} | {r['stability']} | {r['winner']} | {r['independent']['4']['regret']} / {r['independent']['8']['regret']} |")
    lines.extend(['','## Estatísticas verificadas','', '```json',json.dumps(stats,indent=2,ensure_ascii=False),'```','',
        'Scores pareados, borda, cobertura, contatos, componentes e furos: gate-summary.json e gate-review.json.',
        'Diagnósticos mínimos: gate-diagnostic.json e imagens gate-diagnostic-4x/8x.png por caso relevante.',
        'Classificações e conclusão humana: gate-decision.json. Registro anterior a scores: preregistration.json.'])
    (OUT/'gate-report.md').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps(stats,indent=2),flush=True)


if __name__=='__main__':run()
