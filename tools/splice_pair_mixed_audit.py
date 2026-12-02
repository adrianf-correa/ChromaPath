"""Locate the saved P5/P1 tangent/parameter mixed term without fits or renders."""
import argparse
from decimal import Decimal, localcontext
import hashlib
import json
from pathlib import Path

import numpy as np

from tools.splice_pair_algebra_audit import (FIELDS, all_orders, audit_channel,
    baseline_hashes, beta, coefficients, numerator_denominator, solve)


REGIMES = ('00', '10', '01', '11')
REMOVALS = {'P5':(5,), 'P1':(1,), 'P5P1':(5,1)}


def mixed(values):
    # This order also preserves exact zero for equal-tangent aliases.
    return (values['11']-values['01'])-(values['10']-values['00'])


def decompose(v):
    interaction = mixed(v)
    additive = v['11']-interaction
    actual = mixed({k:beta(x) for k,x in v.items()})
    nonlinear = (beta(additive)-beta(v['01']))-(beta(v['10'])-beta(v['00']))
    def group_value(selected):
        x = additive.copy()
        if 'matrix' in selected: x[:3] = v['11'][:3]
        if 'rhs' in selected: x[3:] = v['11'][3:]
        return beta(x)
    game = all_orders(('matrix','rhs'),group_value)
    details = {}
    for group,names in (('matrix',FIELDS[:3]),('rhs',FIELDS[3:])):
        other = list(range(3,5)) if group == 'matrix' else list(range(3))
        contexts = {}
        for context in (0,1):
            def evaluate(selected):
                x = additive.copy()
                if context: x[other] = v['11'][other]
                for name in selected:
                    i = FIELDS.index(name); x[i] = v['11'][i]
                return beta(x)
            contexts[str(context)] = all_orders(names,evaluate)
        contexts['symmetric'] = {n:float(np.mean([contexts[c]['shapley'][n]
            for c in ('0','1')])) for n in names}
        np.testing.assert_allclose(sum(contexts['symmetric'].values()),game['shapley'][group],rtol=0,atol=1e-12)
        details[group] = contexts
    nd = {str(c):numerator_denominator(additive,v['11'][1],
        (additive,v['11'])[c][3:]) for c in (0,1)}
    nd['symmetric'] = {n:float(np.mean([nd[c]['decomposition']['shapley'][n]
        for c in ('0','1')])) for n in ('numerator','determinant')}
    np.testing.assert_allclose(sum(nd['symmetric'].values()),details['matrix']['symmetric']['a01'],rtol=0,atol=1e-12)
    contributions = {'coefficient_matrix':game['shapley']['matrix'],
        'coefficient_rhs':game['shapley']['rhs'],'nonlinear_additive_solve':nonlinear}
    residual = actual-sum(contributions.values())
    np.testing.assert_allclose(residual,0,atol=1e-12,rtol=0)
    return {'coefficient_interaction':dict(zip(FIELDS,map(float,interaction))),
        'additive_coefficients':dict(zip(FIELDS,map(float,additive))),
        'additive_system':solve(additive), 'mixed_beta_px':actual,
        'contributions_px':contributions, 'closure_residual_px':residual,
        'coefficient_correction_game':game,'components':details,'a01_channels':nd}


def high_precision(v):
    with localcontext() as context:
        context.prec = 80
        def response(x):
            a,c,d,p,q = (Decimal.from_float(float(z)) for z in x)
            return (a*q-c*p)/(a*d-c*c)
        values = {k:response(x) for k,x in v.items()}
        return str(mixed(values))


def stats(values, indices):
    rows = []
    for j,name in enumerate(FIELDS):
        column = values[:,j]; size = float(np.sum(abs(column)))
        order = sorted(range(len(indices)),key=lambda i:abs(column[i]),reverse=True)
        rows.append((name,{'sum':float(sum(column)), 'l1':size,
            'positive_sum':float(sum(column[column>0])), 'negative_sum':float(sum(column[column<0])),
            'top3':[{'index':indices[i],'value':float(column[i])} for i in order[:3]],
            'top3_l1_fraction':float(sum(abs(column[order[:3]]))/size) if size else 0.}))
    return dict(rows)


def points_report(saved, name, rows):
    indices = [i for i in range(len(saved['points'])) if i not in REMOVALS[name]]
    points = np.asarray(saved['points'])[indices]
    terms = {k:np.asarray(r['observation']['point_terms']) for k,r in rows.items()}
    mi = mixed(terms)
    deltas = {t:terms[t+'1']-terms[t+'0'] for t in ('0','1')}
    for k,row in rows.items():
        np.testing.assert_allclose(np.sum(terms[k],axis=0),coefficients(row['observation']),atol=1e-13,rtol=0)
    tin0,tend = np.asarray(rows['00']['observation']['tangents'])
    tin1 = np.asarray(rows['10']['observation']['tangents'][0]); dtin = tin1-tin0
    assert rows['00']['observation']['tangents'] == rows['01']['observation']['tangents']
    assert rows['10']['observation']['tangents'] == rows['11']['observation']['tangents']
    t = [np.asarray(rows[k]['observation']['t']) for k in ('00','01')]
    basis = []; residual = []
    for u in t:
        w = 1-u; b0,b1,b2,b3 = w**3,3*u*w*w,3*u*u*w,u**3
        basis.append((b1,b2))
        residual.append(points-(b0+b1)[:,None]*points[0]-(b2+b3)[:,None]*points[-1])
    wb0,wb1 = basis[0][0],basis[1][0]
    matrix_formula = np.dot(dtin,tend)*(basis[1][0]*basis[1][1]-basis[0][0]*basis[0][1])
    rhs_formula = ((wb1[:,None]*residual[1]-wb0[:,None]*residual[0]) @ dtin)
    # Symmetric split of changed B1 weight and changed endpoint residual.
    weight_part = ((wb1-wb0)[:,None]*(residual[0]+residual[1])/2) @ dtin
    residual_part = ((wb0+wb1)[:,None]*(residual[1]-residual[0])/2) @ dtin
    np.testing.assert_allclose(matrix_formula,mi[:,1],atol=1e-14,rtol=0)
    np.testing.assert_allclose(rhs_formula,mi[:,3],atol=1e-14,rtol=0)
    np.testing.assert_allclose(weight_part+residual_part,rhs_formula,atol=1e-14,rtol=0)
    entries = []
    for j,i in enumerate(indices):
        entries.append({'index':i,'point':points[j].tolist(),'t_original':float(t[0][j]),
            't_native':float(t[1][j]),'delta_t':float(t[1][j]-t[0][j]),
            'terms':{k:dict(zip(FIELDS,map(float,value[j]))) for k,value in terms.items()},
            'parameter_deltas':{k:dict(zip(FIELDS,map(float,value[j]))) for k,value in deltas.items()},
            'mixed':dict(zip(FIELDS,map(float,mi[j]))),
            'b0_mixed_weight':float(weight_part[j]),'b0_mixed_residual':float(residual_part[j])})
    return {'rows':entries,'mixed_statistics':stats(mi,indices),
        'parameter_statistics':{k:stats(value,indices) for k,value in deltas.items()},
        'b0_weight_residual_totals':{'weight':float(sum(weight_part)),'residual':float(sum(residual_part))},
        'sum_mixed_coefficients':dict(zip(FIELDS,map(float,np.sum(mi,axis=0))))}


def run(source, previous, output):
    if output.exists(): raise FileExistsError('Preserve previous evidence; output must be new.')
    source_bytes,previous_bytes = source.read_bytes(),previous.read_bytes()
    saved,prior = json.loads(source_bytes),json.loads(previous_bytes)
    assert prior['source_sha256'] == hashlib.sha256(source_bytes).hexdigest()
    cases = {}; reconstruction_error = 0.
    for name in REMOVALS:
        rows = {k:saved['states'][name+'-'+k] for k in REGIMES}
        v = {k:coefficients(r['observation']) for k,r in rows.items()}
        systems = {}
        for k,row in rows.items():
            system = solve(v[k]); c = np.asarray(row['controls'])
            t = np.asarray(row['observation']['tangents']); lengths = np.asarray(system['solution'])
            restored = c.copy(); restored[1:3] = c[[0,3]]+lengths[:,None]*t
            error = float(np.max(abs(restored-c))); reconstruction_error = max(reconstruction_error,error)
            np.testing.assert_allclose(restored,c,atol=1e-11,rtol=0)
            system.update(controls_saved=c.tolist(),controls_reconstructed=restored.tolist(),max_control_error_px=error)
            systems[k] = system
        result = decompose(v)
        points = points_report(saved,name,rows)
        np.testing.assert_allclose(list(points['sum_mixed_coefficients'].values()),
            list(result['coefficient_interaction'].values()),atol=1e-13,rtol=0)
        result.update(systems=systems,points=points,high_precision_mixed_beta=high_precision(v))
        # Complementary bookkeeping: difference of tangent-channel Shapley shares
        # at native vs frozen t, reusing the previous frozen-t audit.
        if name != 'P5':
            native = audit_channel(rows['01'],rows['11'])
            frozen = prior['channels'][name]
            result['tangent_channels_at_native_t'] = native
            result['tangent_channel_change'] = {g:native['matrix_rhs']['shapley'][g]-
                frozen['matrix_rhs']['shapley'][g] for g in ('matrix','rhs')}
            np.testing.assert_allclose(sum(result['tangent_channel_change'].values()),result['mixed_beta_px'],atol=1e-12,rtol=0)
        else:
            result['tangent_channel_change'] = {'matrix':0.,'rhs':0.}
        cases[name] = result
    def contrast(get): return get(cases['P5P1'])-get(cases['P1'])-get(cases['P5'])
    contributions = {k:contrast(lambda c:c['contributions_px'][k]) for k in cases['P1']['contributions_px']}
    aggregate = contrast(lambda c:c['mixed_beta_px'])
    target = saved['amplification']['projected_on_original_handle_axes']['mixed'][1]
    np.testing.assert_allclose(aggregate,target,atol=1e-12,rtol=0)
    np.testing.assert_allclose(sum(contributions.values()),aggregate,atol=1e-12,rtol=0)
    matrix_parts = {k:contrast(lambda c:c['components']['matrix']['symmetric'][k]) for k in FIELDS[:3]}
    rhs_parts = {k:contrast(lambda c:c['components']['rhs']['symmetric'][k]) for k in FIELDS[3:]}
    nd_parts = {k:contrast(lambda c:c['a01_channels']['symmetric'][k]) for k in ('numerator','determinant')}
    point_maps = {n:{r['index']:np.array(list(r['mixed'].values())) for r in c['points']['rows']} for n,c in cases.items()}
    indices = list(range(len(saved['points'])))
    point_contrast = np.asarray([point_maps['P5P1'].get(i,np.zeros(5))-
        point_maps['P1'].get(i,np.zeros(5))-point_maps['P5'].get(i,np.zeros(5)) for i in indices])
    np.testing.assert_allclose(np.sum(point_contrast,axis=0),
        [contrast(lambda c:c['coefficient_interaction'][k]) for k in FIELDS],atol=1e-13,rtol=0)
    with localcontext() as context:
        context.prec = 80
        high = Decimal(cases['P5P1']['high_precision_mixed_beta'])-Decimal(cases['P1']['high_precision_mixed_beta'])-Decimal(cases['P5']['high_precision_mixed_beta'])
    high_error = abs(float(high)-aggregate)
    report = {'case':saved['case'],'cases':cases,'aggregate':{'mixed_beta_px':aggregate,
        'previous_target_px':target,'contributions_px':contributions,'matrix_components':matrix_parts,
        'rhs_components':rhs_parts,'a01_channels':nd_parts,
        'tangent_channel_change':{k:contrast(lambda c:c['tangent_channel_change'][k]) for k in ('matrix','rhs')},
        'point_coefficient_contrast':[{'index':i,**dict(zip(FIELDS,map(float,point_contrast[i])))} for i in indices],
        'point_contrast_statistics':stats(point_contrast,indices)},
        'numerical_checks':{'decimal_precision':80,'decimal_mixed_beta_px':str(high),
            'float_vs_decimal_error_px':high_error,'reconstruction_max_error_px':reconstruction_error,
            'mixed_over_reconstruction_error':abs(aggregate)/reconstruction_error,
            'mixed_over_float_decimal_error':abs(aggregate)/high_error if high_error else None,
            'reconstruction_tolerance_px':1e-11,'algebra_closure_tolerance_px':1e-12,
            'point_sum_tolerance':1e-13},
        'production_hashes':baseline_hashes(source.parent.parent),
        'provenance':{'source':str(source),'source_sha256':hashlib.sha256(source_bytes).hexdigest(),
            'previous':str(previous),'previous_sha256':hashlib.sha256(previous_bytes).hexdigest(),
            'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        'validation':{'new_fits':0,'new_renders':0,'new_leave_one_out':0,'reconstructed_states':12,
            'production_svgs_preserved':36}}
    assert source.read_bytes() == source_bytes and previous.read_bytes() == previous_bytes
    output.mkdir(parents=True)
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    lines = ['# Saved tangent/parameter mixed term','',
        '| Removal | Explicit matrix interaction | Explicit RHS interaction | Nonlinear additive solve | Total |',
        '| --- | ---: | ---: | ---: | ---: |']
    for n,c in [*cases.items(),('pair contrast',report['aggregate'])]:
        lines.append('| '+n+' | '+' | '.join(f'{x:+.12f}' for x in [*c['contributions_px'].values(),c['mixed_beta_px']])+' |')
    for n,c in cases.items():
        lines += ['', '## '+n,'', '| Point | I(a01) | I(b0) |', '| --- | ---: | ---: |']
        lines += [f"| {r['index']} | {r['mixed']['a01']:+.12g} | {r['mixed']['b0']:+.12g} |" for r in c['points']['rows']]
    (output/'tables.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({'aggregate':contributions,'total':aggregate,'numerical':report['numerical_checks']}))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path('outputs/backend-investigation/splice-pair-factorial/report.json'))
    parser.add_argument('--previous',type=Path,default=Path('outputs/backend-investigation/splice-pair-algebra/report.json'))
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args(); run(args.source,args.previous,args.output)
