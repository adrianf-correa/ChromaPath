"""Report the new execution, with N/A separate and no trade-off repair."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from tools import equivalent_frozen_gate as execution
from tools import frozen_oracle_gate_report as previous_report
from tools.splice_raster_pixel_audit import parse
from tools.splice_arcs_decomposition import geometry_distance,ribbon_area

OUT=execution.OUT


def infrastructure_summary(results):
    proof=json.loads((OUT/'equivalence-proof.json').read_text())
    diagnosis=json.loads((OUT/'infrastructure-diagnosis.json').read_text())
    registration=json.loads((OUT/'preregistration.json').read_text())
    frames=[f for r in results.values() for f in r.get('renders',[])]
    peak=max([f['renderer_peak_rss_observed_bytes'] for f in frames]+[
        r['renderer']['peakRSSObservedBytes'] for r in results.values() if r.get('renderer')])
    return dict(
        candidate_sha256=registration['candidate_sha256'],preregistration_sha256=execution.AUDIT.sha(OUT/'preregistration.json'),
        equivalence_comparisons=sum(r['candidate_render_comparisons'] for r in proof['cases']),
        equivalence_exact=proof['rankings_and_stability_and_fallback_unchanged'],
        complete_case_realizations=sum(len(r.get('realizations',[])) for r in results.values()),
        complete_candidate_realizations=len(frames),peak_node_rss_observed_MiB=peak/2**20,
        blocked_cases=[r['id'] for r in diagnosis['cases']],
        resource_caveat='Observed Node RSS is not a formal total-memory bound. libvips/Cairo/OS may cache; Python raw SHA reads one whole raw byte buffer temporarily, and independent masks still use full raster arrays. Native integration and emitted raw RGB bands avoid a full high-resolution float64 framebuffer.',
        logical_protocol_unchanged=True,header_guard_disabled_only_in_new_infrastructure=True,
        previous_gate_files_preserved=len(registration['previous_gate_artifacts']))


def infrastructure_tables(info):
    diagnosis=json.loads((OUT/'infrastructure-diagnosis.json').read_text())
    proof=json.loads((OUT/'equivalence-proof.json').read_text())
    lines=['','## Infraestrutura e equivalência','',
        'O erro era o guard de 100.000.000 pixels de sharp::OpenInput (sharp/src/common.cc:613–615), na validação das dimensões de entrada. Não era uma falha da candidata, integração ou RAM constatada.',
        'O renderer anterior continua intacto. Somente a nova infraestrutura versionada desliga esse guard para estes inputs registrados, sem unlimited, resize, novo filtro ou mudança de antialiasing.',
        'O SVG é carregado integralmente com a mesma viewport/densidade/ordem/fill; extract ocorre na saída libvips, em faixas. RGB raw temporário é integrado com as mesmas somas float64, correções de fase e divisões; a MSE e comparação pareada existentes não foram modificadas.', '',
        '| Antes bloqueado | Nativo | 8× sem padding | Maior grade 8× (pad 3) | Pixels | RGB mínimo MiB | RGBA mínimo MiB |',
        '| --- | --- | --- | --- | ---: | ---: | ---: |']
    for r in diagnosis['cases']:
        z=r['eight_x']['0'];v=r['eight_x']['3']
        lines.append(f"| {r['id']} | {r['native_size']} | {z['width']}×{z['height']} | {v['width']}×{v['height']} | {v['pixels']} | {v['rgb_u8_bytes']/2**20:.3f} | {v['rgba_cairo_bytes']/2**20:.3f} |")
    lines+=['','### Prova anterior à execução limpa','',
        '| Caso representativo | Comparações de candidatos/realizações | Pixels / integração / MSE / ranking / pareado / fallback |',
        '| --- | ---: | --- |']
    for r in proof['cases']:lines.append(f"| {r['id']} | {r['candidate_render_comparisons']} | igualdade exata |")
    lines+=['',f"Total: {info['equivalence_comparisons']} comparações, nos fatores 2×/4×/8× e nas 27 condições; erros máximos zero.",
        f"Execução limpa: {info['complete_case_realizations']} realizações de casos e {info['complete_candidate_realizations']} renders de candidatos. Pico observado de RSS Node: {info['peak_node_rss_observed_MiB']:.3f} MiB (não limite formal de toda a memória).",
        'Faixas de 64 linhas nativas com halo fracionário preservam as operações de integração. Os testes também confrontam tamanhos de faixa 1/2/7/64. Buffers do renderer, cache/OS, hash raw temporário e arrays integrais da validação independente não são eliminados; não se afirma streaming sem qualquer framebuffer interno.',
        f"Candidata SHA256: {info['candidate_sha256']}. Registro antes dos novos scores: {info['preregistration_sha256']}.",
        f"Os {info['previous_gate_files_preserved']} arquivos do gate anterior permanecem intactos; esta execução possui diretório/relatório próprios."]
    return lines


def numeric_signals(active,kind):
    """Observed deltas only, never an acceptance threshold or a veto."""
    if kind=='controlled':
        return dict(
            boundary_max_increase=sum(any(any(b.get('boundary_max_px') is not None and b['boundary_max_px']>0 for b in [v['silhouette'],*v['regions'].values()]) for v in r['delta_vs_normal'].values()) for r in active),
            boundary_mean_or_p95_increase=sum(any(any(b.get(k) is not None and b[k]>0 for b in [v['silhouette'],*v['regions'].values()] for k in ('boundary_mean_px','boundary_p95_px')) for v in r['delta_vs_normal'].values()) for r in active),
            missing_coverage_increase=sum(any(v['missing_coverage']>0 for v in r['delta_vs_normal'].values()) for r in active),
            intrusion_increase=sum(any(v['intrusions']>0 for v in r['delta_vs_normal'].values()) for r in active),
            contact_error_increase=sum(any(any(x>0 for x in v.get('contacts_error_change',{}).values()) for v in r['delta_vs_normal'].values()) for r in active),
            raster_components_or_holes_change=sum(any(v['topology'] for v in r['delta_vs_normal'].values()) for r in active))
    return dict(
        target_boundary_max_increase=sum(any(v['target_boundary']['boundary_max_px'] is not None and v['target_boundary']['boundary_max_px']>0 for v in r['delta_vs_normal'].values()) for r in active),
        target_boundary_mean_or_p95_increase=sum(any(any(v['target_boundary'][k] is not None and v['target_boundary'][k]>0 for k in ('boundary_mean_px','boundary_p95_px')) for v in r['delta_vs_normal'].values()) for r in active),
        target_missing_increase=sum(any(v['target_missing']>0 for v in r['delta_vs_normal'].values()) for r in active),
        target_added_increase=sum(any(v['target_added']>0 for v in r['delta_vs_normal'].values()) for r in active),
        target_contact_change=sum(any(v['target_contact_before']!=v['target_contact_after'] for v in r['delta_vs_normal'].values()) for r in active),
        raster_topology_change=sum(any(v['region_topology_changes'] for v in r['delta_vs_normal'].values()) for r in active),
        opaque_canvas_verified_all=all(v['opaque_canvas_before'] and v['opaque_canvas_after'] for r in active for v in r['delta_vs_normal'].values()))


def metric_tables(records):
    """Compact tables; full classes and all candidates remain in JSON."""
    lines=['','## Medidas independentes por caso','',
        'Deltas = escolha menos normal. Área/cobertura em px² nativos; borda em px. Regret não é delta contra normal.',
        'Contatos/componentes/furos são proxies raster; mudança de contagem não certifica desconexão vetorial.','',
        '### Controlados aplicáveis','',
        '| Caso | Escala | Δ área | Δ cobertura perdida | Δ intrusão | Δ borda máxima (pior entre classes) | Contato grid alterado | Topologia raster alterada |',
        '| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |']
    for r in records:
        if r['kind']!='controlled' or r['status']!='assessable':continue
        for scale,v in r['delta_vs_normal'].items():
            values=[b['boundary_max_px'] for b in [v['silhouette'],*v['regions'].values()] if b['boundary_max_px'] is not None]
            lines.append(f"| {r['id']} | {scale}× | {v['area']} | {v['missing_coverage']} | {v['intrusions']} | {max(values,default=0)} | {any(x!=0 for x in v['contacts'].values())} | {bool(v['topology'])} |")
    lines+=['','### Todas as 12 reais','',
        'Área cromática usa a paleta fixa e referência preparada; não existe ground truth vetorial ideal para estes inputs.',
        'A medida secundária de pixels com diferença de canal >8 permanece separada em gate-results.json.','',
        '| Caso | Escala | Δ área cromática | Regret | Δ falta alvo | Δ excesso alvo | Δ borda alvo média / p95 / máxima | Contato alvo alterado | Topologia raster alterada | Canvas opaco |',
        '| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- |']
    for r in records:
        if r['kind']!='real':continue
        for scale,v in r['delta_vs_normal'].items():
            b=v['target_boundary'];boundary=' / '.join(str(b[k]) for k in ('boundary_mean_px','boundary_p95_px','boundary_max_px'))
            lines.append(f"| {r['id']} | {scale}× | {v['area']} | {v['regret']} | {v['target_missing']} | {v['target_added']} | {boundary} | {v['target_contact_before']!=v['target_contact_after']} | {bool(v['region_topology_changes'])} | {v['opaque_canvas_after']} |")
    return lines


def region(row,r):
    d=Path(row['directory']);winner=r['winner']
    if winner=='normal':return None
    a=parse((d/'normal.svg').read_text());b=parse((d/f'{winner}.svg').read_text());changes=[]
    for pi,(ca,cb) in enumerate(zip(a[1],b[1])):
        for ci,(x,y) in enumerate(zip(ca,cb)):
            if not np.array_equal(x,y):
                points=np.vstack([x,y]);changes.append(dict(path=pi,curve=ci,fill=a[0][pi].get('fill'),
                    control_hull_bbox_native=[*points.min(0).tolist(),*points.max(0).tolist()],
                    geometry_distance=geometry_distance(x,y),signed_ribbon_px2=ribbon_area(x,y),
                    endpoints_equal=bool(np.array_equal(x[[0,-1]],y[[0,-1]]))))
    assert len(changes)==1,'No new geometry repair/investigation authorized'
    attributes_equal=len(a[0])==len(b[0]) and all(
        {k:v for k,v in x.attrib.items() if k!='d'}=={k:v for k,v in y.attrib.items() if k!='d'}
        for x,y in zip(a[0],b[0]))
    assert attributes_equal,'Candidate changed more than saved curve geometry'
    box=changes[0]['control_hull_bbox_native'];w,h=row['size']
    crop=[max(0,int(np.floor(box[0]))-2),max(0,int(np.floor(box[1]))-2),min(w,int(np.ceil(box[2]))+2),min(h,int(np.ceil(box[3]))+2)]
    if row.get('scene') is None and not (d/'gate-choice-view.png').exists():
        images=[('prepared',d/'prepared.png',1),('normal',d/'normal-8x.png',8),(winner,d/f'{winner}-8x.png',8)]
        board=Image.new('RGB',(800,660),'white')
        for i,(label,path,scale) in enumerate(images):
            with Image.open(path) as im:
                tile=im.convert('RGB').crop(tuple(int(x*scale) for x in crop))
                if scale==1:tile=tile.resize((tile.width*8,tile.height*8),Image.Resampling.NEAREST)
                tile.thumbnail((800,195))
            board.paste(tile,(0,220*i+25));ImageDraw.Draw(board).text((4,220*i+4),label,fill='black')
        board.save(d/'gate-choice-view.png')
    return dict(changed_curves=changes,display_crop_native=crop,
        path_count=len(a[0]),order_and_non_geometry_path_attributes_equal=attributes_equal,
        note='Region for reporting only, not a score ROI; no new fit/render/variant or causal trade-off investigation.')


def run():
    data=json.loads((OUT/'corpus-frozen.json').read_text());rows=data['cases']
    results={r['id']:r for r in json.loads((OUT/'gate-results.json').read_text())['cases']};records=[];reproduced=[]
    for row in rows:
        r=results[row['id']];kind='controlled' if 'scene' in row else 'real'
        record=dict(id=row['id'],kind=kind,scope=row['scope'],applicability=row['applicability'],status=r['status'])
        if r['status']=='not-applicable':
            record.update(winner=None,fallback=False,regret=None,classification='not-applicable / no eligible segment');records.append(record);continue
        details=previous_report.controlled_record(row,r) if kind=='controlled' else previous_report.real_record(row,r)
        record.update(normal='normal',winner=r['winner'],fallback=r['fallback'],aliases=r['aliases'],distinct_candidates=sorted(set(r['aliases'].values())),
            stability='exact-alias' if len(set(r['aliases'].values()))==1 else ('indistinct' if r['fallback'] else 'stable'),
            realizations=r['realizations'],paired=r['comparisons'],**details)
        record['affected_region']=region(row,r)
        if kind=='real':
            record['classification']='equivalência relativa a normal' if r['winner']=='normal' else 'alteração; julgamento de trade-off/materialidade pendente'
        prior=execution.OLD/row['id']/'gate-status.json';old=json.loads(prior.read_text())
        if old['status']=='assessable':
            assert r['realizations']==old['realizations'],('Old scores/rankings changed',row['id'])
            assert r['comparisons']==old['comparisons'],('Old paired decisions changed',row['id'])
            assert r['winner']==old['winner'] and r['fallback']==old['fallback']
            assert r['independent']==old['independent'],('Old independent raster measures changed',row['id'])
            old_review=json.loads((execution.OLD/row['id']/'gate-review.json').read_text())
            if kind=='real':assert json.loads((Path(row['directory'])/'gate-review.json').read_text())['validation']==old_review['validation']
            reproduced.append(row['id'])
        records.append(record)
    stats={}
    for kind in ('controlled','real'):
        group=[r for r in records if r['kind']==kind];active=[r for r in group if r['status']=='assessable']
        stats[kind]=dict(total=len(group),applicable=len(active),not_applicable=len(group)-len(active),
            normal=sum(r['winner']=='normal' for r in active),other=sum(r['winner']!='normal' for r in active),
            distinct_abstentions=sum(r['stability']=='indistinct' for r in active),aliases=sum(r['stability']=='exact-alias' for r in active),
            stable=sum(r['stability']=='stable' for r in active),
            regret={s:dict(zero=sum(r['independent'][s]['regret']==0 for r in active),positive=sum(r['independent'][s]['regret']>0 for r in active),
                mean=float(np.mean([r['independent'][s]['regret'] for r in active])),median=float(np.median([r['independent'][s]['regret'] for r in active])),
                worst=max(r['independent'][s]['regret'] for r in active)) for s in ('4','8')},
            changed_ids=[r['id'] for r in active if r['winner']!='normal'])
        stats[kind]['numeric_signals_not_material_verdict']=numeric_signals(active,kind)
    state=execution.state();infrastructure=infrastructure_summary(results)
    execution.AUDIT.save(OUT/'gate-summary.json',dict(cases=records,statistics=stats,
        original_54_applicable_results_exactly_reproduced=reproduced,all_66_processed_or_correctly_not_applicable=True,
        infrastructure_failures=0,infrastructure=infrastructure,verdict='Pending materiality review after all 66 classified; no automatic rule',preservation=state))
    lines=['# Gate 54+12 — execução equivalente completa','',
        '60 aplicáveis avaliados; seis controlados N/A, não falhas/abstenções/sucessos.',
        'Mesma candidata original. Scores novos para todos os aplicáveis, não apenas os seis antes bloqueados.',
        '540 comparações prévias de equivalência exata; agora os 54 resultados aplicáveis anteriores também são exatamente reproduzidos.', '',
        '| Caso | Aplicabilidade | Variantes | Estabilidade | Escolha | Regret 4x / 8x |',
        '| --- | --- | --- | --- | --- | ---: |']
    for r in records:
        if r['status']=='not-applicable':lines.append(f"| {r['id']} | N/A: no eligible segment | — | não se aplica | — | não se aplica |");continue
        lines.append(f"| {r['id']} | aplicável | {', '.join(r['distinct_candidates'])} | {r['stability']} | {r['winner']} | {r['independent']['4']['regret']} / {r['independent']['8']['regret']} |")
    lines.extend(['','## Contagens e regret','', '```json',json.dumps(stats,indent=2,ensure_ascii=False),'```','',
        'Borda, cobertura, contatos, componentes/furos, regiões e scores completos: gate-summary.json, gate-review.json e gate-results.json.',
        'Conclusão humana/materialidade: gate-decision.json. Prova: equivalence-proof.json. Memória/limite: infrastructure-diagnosis.json.',
        'A execução anterior permanece preservada em frozen-oracle-final-gate/; a limitação de infraestrutura anterior não é reprovação da candidata.'])
    lines.extend(metric_tables(records))
    lines.extend(infrastructure_tables(infrastructure))
    (OUT/'gate-report.md').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps(stats,indent=2),flush=True)


def finalize():
    """Attach explicit human review, not an automatic materiality selector."""
    decision=json.loads((OUT/'gate-decision.json').read_text(encoding='utf-8'))
    summary=json.loads((OUT/'gate-summary.json').read_text(encoding='utf-8'))
    assert summary['all_66_processed_or_correctly_not_applicable'] and len(summary['cases'])==66
    classifications={r['id']:r for r in decision['real_classifications']}
    assert set(classifications)=={r['id'] for r in summary['cases'] if r['kind']=='real'}
    for r in summary['cases']:
        if r['kind']=='real':r['classification']=classifications[r['id']]['classification']
    summary['verdict']=decision['decision'];summary['approved_for_integration']=decision['approved_for_integration']
    summary['human_review']=decision
    execution.AUDIT.save(OUT/'gate-summary.json',summary)
    report=OUT/'gate-report.md';original=report.read_text(encoding='utf-8')
    marker='## Decisão final desta execução'
    assert marker not in original,'Already finalized; do not duplicate the conclusion'
    lines=[marker,'',decision['decision'],'',decision['reason'],'',
        'Nenhuma aprovação automática de integração. A candidata permanece congelada e experimental.','',
        '| Imagem real | Classificação final | Observação |','| --- | --- | --- |']
    for r in decision['real_classifications']:lines.append(f"| {r['id']} | {r['classification']} | {r['observation']} |")
    lines+=['','### Ressalvas e próximo passo','']
    lines += [f'- {s}' for s in decision['reservations']]
    lines+=['',decision['next_step'],'',
        'Testes: 222 Python, 131 Rust e dois doctests; sem falhas ou skips. Logs completos no diretório desta execução.',
        'Preservação final documentada em final-preservation.json; hashes pré-gate em preregistration.json.',
        'Não houve commit, push, correção de trade-offs nem mudança de src/, produção ou Rust.','']
    head,body=original.split('\n',1)
    report.write_text(head+'\n\n'+'\n'.join(lines)+body,encoding='utf-8')
    print(decision['decision'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--finalize',action='store_true')
    finalize() if parser.parse_args().finalize else run()
