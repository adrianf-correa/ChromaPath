"""Convergence of saved candidates on the native pixel grid; no fits or renders.

Reuse the verified resolution audit and exact area means, without changing
RGB MSE or introducing a tie/stability threshold or a production selector.
"""
import argparse
from pathlib import Path
import json
import numpy as np
from tools.splice_pair_algebra_audit import baseline_hashes
from tools.splice_raster_oracle_audit import rgb,sha
from tools.splice_raster_stability_audit import block_mean,rankings,labels


SCALES=(1,2,4,8)
PROTOCOL={
    'metric':'Same RGB MSE, equal channel weights, full composed image',
    'reference':'Same prepared image on the native grid',
    'reduction':'Exact nonoverlapping s by s area mean, float64; no requantization',
    'supersampling_factors':list(SCALES),
    'native_role':'Reference measurement; agreement with supersampled rankings not required',
    'selection':'Existing exact-score ordering, no new tie tolerance or abstention',
    'independent_validation':'Saved ideal-reference geometry at 4x/8x; never used to select',
    'new_fits':0,'new_candidates':0,'new_renders':0,
}


def change(before,after):
    delta=after-before
    return {'signed_rgb2':delta,'absolute_rgb2':abs(delta),
            'signed_percent':100*delta/before if before else None,
            'absolute_percent':100*abs(delta)/abs(before) if before else None}


def independent_values(record):
    geometry=record['independent_ideal']; full=record['full_topology_contacts']
    values={'local_incorrect_area_px2':geometry['mismatch_area_px'],
            'full_incorrect_area_px2':full['mismatch_px2'],
            'local_missing_foreground_px2':geometry['uncovered_area_px'],
            'full_missing_foreground_px2':full['gaps_px2'],
            'full_added_foreground_px2':full['intrusions_px2']}
    for name,region in {'silhouette':geometry['silhouette'],**geometry['regions']}.items():
        for stat in ('mean','p95','max'):
            values[f'boundary_{name}_{stat}_px']=region[f'boundary_{stat}_px']
    return values


def independent_comparison(case,winner,scale):
    records={n:rs[str(scale)] for n,rs in case['records'].items()}
    values={n:independent_values(r) for n,r in records.items()}
    chosen=values[winner]; normal=values['normal']
    best={metric:min(v[metric] for v in values.values()) for metric in chosen}
    full=records[winner]['full_topology_contacts']
    brief=lambda r:{color:{'components':v['components'],'holes':v['holes']}
                   for color,v in r['full_topology_contacts']['topology'].items()}
    return {'winner':winner,'independent_scale':scale,'candidate_values':values,
            'winner_minus_normal':{m:v-normal[m] for m,v in chosen.items()},
            'best_available':best,'regret':{m:v-best[m] for m,v in chosen.items()},
            'opaque_canvas':records[winner]['coverage_full_canvas'],
            'topology_normal':brief(records['normal']),'topology_winner':brief(records[winner]),
            'blue_components_8connectivity':records[winner]['blue_components_8connectivity'],
            'contacts_normal':records['normal']['full_topology_contacts']['contacts_grid_length_px'],
            'contacts_winner':full['contacts_grid_length_px']}


def paired_pixels(case):
    """Magnitude of existing near-equivalent arcs-192 results, no tie decision."""
    rows={}
    for s in SCALES:
        normal=block_mean(rgb(case['paths']['normal'][str(s)]),s)
        normal_labels=labels(normal); rows[str(s)]={}
        for name,paths in case['paths'].items():
            actual=block_mean(rgb(paths[str(s)]),s)
            delta=actual-normal; changed=np.any(delta!=0,axis=2)
            coordinates=np.argwhere(changed)
            box=None
            if len(coordinates):
                lo,hi=coordinates.min(axis=0),coordinates.max(axis=0)
                box=[int(lo[1]),int(lo[0]),int(hi[1]-lo[1]+1),int(hi[0]-lo[0]+1)]
            rows[str(s)][name]={'changed_native_pixels':int(changed.sum()),
                'max_absolute_rgb_level':float(np.max(np.abs(delta))),
                'sum_absolute_rgb_levels':float(np.sum(np.abs(delta))),
                'label_changes_against_normal':int(np.count_nonzero(labels(actual)!=normal_labels)),
                'bbox_native':box}
    return rows


def write_tables(report,output):
    lines=['# Supersampling integrated on the native grid', '',
        'N=normal, I=start, F=end, A=both. Aliases do not count as new candidates.',
        'Scores are unchanged full-image RGB MSE. Reduction is exact area mean, no rounding.',
        'Relative change uses the previous factor as denominator. Native agreement is not required.', '']
    short={'normal':'N','start':'I','end':'F','both':'A'}
    for case in report['cases']:
        lines.extend(['## '+case['id'],'',
            '| Candidate | MSE 1x | MSE 2x→1x | MSE 4x→1x | MSE 8x→1x | Δ1→2 (%) | Δ2→4 (%) | Δ4→8 (%) |',
            '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |'])
        for name,data in case['convergence'].items():
            scores=[data['scores'][str(s)] for s in SCALES]
            steps=[data['steps'][pair] for pair in ('1->2','2->4','4->8')]
            cells=[f'{v:.12f}' for v in scores]+[f"{v['signed_rgb2']:+.12f} ({v['signed_percent']:+.9f}%)" for v in steps]
            lines.append('| '+short[name]+' | '+' | '.join(cells)+' |')
        lines.extend(['','| Factor | Full ranking | Margin RGB² |', '| --- | --- | ---: |'])
        for s,d in case['decisions'].items():
            margin=d['margin_rgb2']
            lines.append(f"| {s} | {' < '.join(short[n] for n in d['ranking'])} | {margin if margin is not None else 'single candidate'} |")
        lines.extend(['', '| Selection factor | Validation scale | Winner | Local area / regret | Full area / regret | Missing local foreground / regret |',
            '| --- | --- | --- | --- | --- | --- |'])
        for factor,validations in case['independent_choices'].items():
            for scale,v in validations.items():
                values=v['candidate_values'][v['winner']]; reg=v['regret']
                cells=[f"{values[m]} / {reg[m]}" for m in ('local_incorrect_area_px2','full_incorrect_area_px2','local_missing_foreground_px2')]
                lines.append('| '+factor+' | '+scale+' | '+short[v['winner']]+' | '+' | '.join(cells)+' |')
        lines.append('')
    lines.extend(['## Integrated coverage versus intra-pixel variance', '',
        'All differences below are F−N in arcs-384. Direct = integrated mean + within-block variance.', '',
        '| Factor | Integrated MSE difference | Variance difference | Direct difference |', '| --- | ---: | ---: | ---: |'])
    for s,states in report['cases'][0]['paired_against_normal'].items():
        p=states['end']
        lines.append(f"| {s} | {p['integrated_mean_rgb2']:.12f} | {p['intra_pixel_variance_rgb2']:.12f} | {p['direct_rgb2']:.12f} |")
    lines.extend(['', 'Per-region boundary regrets, contacts, topology and pixel differences are in report.json.',
        'Original full side-by-side independent measurements remain in splice-raster-stability/tables.md.', ''])
    (output/'tables.md').write_text('\n'.join(lines),encoding='utf-8')


def run(root,output):
    output.mkdir(parents=True,exist_ok=True)
    source=root/'splice-raster-stability/report.json'
    saved=json.loads(source.read_text())
    previous=json.loads((root/'splice-raster-oracle/report.json').read_text())
    originals={c['id']:c for c in previous['cases']}
    pixel_source=root/'splice-raster-pixels/report.json'
    pixels=json.loads(pixel_source.read_text())
    rows=[]; checked_renders=0
    for case in saved['cases']:
        prior=originals[case['id']]
        assert prior['prepared_backend_rgba_equal']
        assert sha(case['prepared'])==prior['prepared_sha256']
        for n,path in case['native_svg_paths'].items():
            assert sha(path)==prior['candidates'][n]['final_svg_sha256']
        convergence={}; paired={str(s):{} for s in SCALES}
        for name,records in case['records'].items():
            scores={str(s):records[str(s)]['mse_common'] for s in SCALES}
            steps={f'{a}->{b}':change(scores[str(a)],scores[str(b)]) for a,b in zip(SCALES,SCALES[1:])}
            step_24=steps['2->4']['absolute_rgb2']; step_48=steps['4->8']['absolute_rgb2']
            convergence[name]={'scores':scores,'steps':steps,
                'changes_from_native':{str(s):change(scores['1'],scores[str(s)]) for s in SCALES},
                'changes_to_8x':{str(s):change(scores[str(s)],scores['8']) for s in SCALES},
                'tail_step_ratio_48_over_24':step_48/step_24 if step_24 else None}
            for s in SCALES:
                rec=records[str(s)]; normal=case['records']['normal'][str(s)]
                assert sha(case['paths'][name][str(s)])==rec['render_sha256']; checked_renders+=1
                variance=pixels['variance_identity'][case['id']]
                integrated=rec['mse_common']-normal['mse_common']
                intra=variance[name][str(s)]['within_native_pixel_rgb_variance']-variance['normal'][str(s)]['within_native_pixel_rgb_variance']
                direct=rec['mse_direct']-normal['mse_direct']
                paired[str(s)][name]={'integrated_mean_rgb2':integrated,
                    'intra_pixel_variance_rgb2':intra,'direct_rgb2':direct,
                    'identity_residual_rgb2':direct-integrated-intra}
        decisions={str(s):rankings({n:v['scores'][str(s)] for n,v in convergence.items()}) for s in SCALES}
        assert all(decisions[s]==case['decisions'][s]['common'] for s in decisions)
        independent={str(s):{str(v):independent_comparison(case,decisions[str(s)]['winner'],v) for v in (4,8)} for s in (2,4,8)}
        row={'id':case['id'],'equivalence_groups':case['equivalence_groups'],
            'convergence':convergence,'decisions':decisions,'paired_against_normal':paired,
            'supersampled_winners_equal':len({decisions[str(s)]['winner'] for s in (2,4,8)})==1,
            'supersampled_full_rankings_equal':all(decisions[str(s)]['ranking']==decisions['2']['ranking'] for s in (4,8)),
            'margin_changes':{f'{a}->{b}':change(decisions[str(a)]['margin_rgb2'],decisions[str(b)]['margin_rgb2'])
                              for a,b in ((2,4),(4,8)) if decisions[str(a)]['margin_rgb2'] is not None},
            'independent_choices':independent,
            'prepared_sha256':sha(case['prepared']),
            'source_paths':{'prepared':case['prepared'],'renders':case['paths'],'svgs':case['native_svg_paths']}}
        if case['case'].startswith('arcs-192'):row['integrated_rgb_differences_vs_normal']=paired_pixels(case)
        rows.append(row)
    assert checked_renders==68
    result={'protocol':PROTOCOL,'cases':rows,'verified_saved_renders':checked_renders,
        'source_sha256':sha(source),'oracle_source_sha256':sha(root/'splice-raster-oracle/report.json'),
        'pixel_source_sha256':sha(pixel_source),'script_sha256':sha(Path(__file__)),
        'production_hashes':baseline_hashes(root),
        'existing_triple_vector_certificate':pixels['triple_split_pixels'],
        'opaque_canvas_verified':pixels['coverage_verified_by_opaque_canvas_geometry'],
        'decision':'B - partially robust: stable supersampled winners; practical ties still not resolved',
        'convergence_limit':'Finite factors only; no mathematical limit or stability threshold inferred',
        'new_fits':0,'new_candidates':0,'new_renders':0}
    (output/'protocol.json').write_text(json.dumps(PROTOCOL,indent=2),encoding='utf-8')
    (output/'report.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    write_tables(result,output)
    print('verified saved renders',checked_renders,'production hashes',result['production_hashes']['count'],flush=True)
    for c in rows:
        print(c['id'],'winners stable',c['supersampled_winners_equal'],'rankings stable',c['supersampled_full_rankings_equal'],flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();run(args.root,args.output)
