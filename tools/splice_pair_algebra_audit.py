"""Algebra-only attribution of saved P5/P1 systems; never invokes a fitter."""
import argparse
import hashlib
from itertools import combinations, permutations
import json
from pathlib import Path

import numpy as np


FIELDS = ('a00', 'a01', 'a11', 'b0', 'b1')


def coefficients(observation):
    a, b = observation['C'], observation['X']
    assert a[0][1] == a[1][0]
    return np.asarray([a[0][0], a[0][1], a[1][1], b[0], b[1]])


def solve(v):
    a, c, d, p, q = np.asarray(v, dtype=float)
    matrix = np.asarray([[a, c], [c, d]])
    rhs = np.asarray([p, q])
    determinant = a*d-c*c
    numerator = a*q-c*p
    closed = np.asarray([(d*p-c*q)/determinant, numerator/determinant])
    solution = np.linalg.solve(matrix, rhs)
    inverse = np.asarray([[d, -c], [-c, a]])/determinant
    np.testing.assert_allclose(closed, solution, rtol=0, atol=1e-12)
    np.testing.assert_allclose(inverse @ matrix, np.eye(2), rtol=0, atol=1e-12)
    alpha, beta = solution
    gradient = np.asarray([(q-beta*d)/determinant,
        (-p+2*c*beta)/determinant, -a*beta/determinant,
        -c/determinant, a/determinant])
    return {'coefficients':dict(zip(FIELDS, map(float, v))),
        'matrix':matrix.tolist(), 'rhs':rhs.tolist(),
        'determinant':float(determinant), 'numerator':float(numerator),
        'inverse':inverse.tolist(), 'solution':solution.tolist(),
        'closed_solution':closed.tolist(), 'condition_2':float(np.linalg.cond(matrix)),
        'gradient_beta':dict(zip(FIELDS, map(float, gradient))),
        'equation_residual_max':float(np.max(abs(matrix @ solution-rhs)))}


def beta(v):
    a, c, d, p, q = v
    return float((a*q-c*p)/(a*d-c*c))


def all_orders(names, evaluate):
    """Exact small-game Shapley values, retaining every sequential attribution."""
    names = tuple(names)
    subsets = [frozenset(s) for n in range(len(names)+1) for s in combinations(names,n)]
    values = {s:float(evaluate(s)) for s in subsets}
    orders = []
    shares = {name:0. for name in names}
    for order in permutations(names):
        selected = frozenset()
        steps = {}
        for name in order:
            following = selected | {name}
            steps[name] = values[following]-values[selected]
            shares[name] += steps[name]
            selected = following
        orders.append({'order':list(order), 'contributions':steps})
    shares = {k:v/len(orders) for k,v in shares.items()}
    total = values[frozenset(names)]-values[frozenset()]
    residual = total-sum(shares.values())
    np.testing.assert_allclose(residual, 0, rtol=0, atol=1e-12)
    main = {n:values[frozenset([n])]-values[frozenset()] for n in names}
    return {'base':values[frozenset()], 'final':values[frozenset(names)],
        'total':total, 'main_effects':main, 'interaction_beyond_main':total-sum(main.values()),
        'shapley':shares, 'closure_residual':residual, 'orders':orders,
        'coalitions':{'|'.join(n for n in names if n in s) or 'base':v for s,v in values.items()}}


def numerator_denominator(old, new_cross, rhs):
    v0 = np.asarray(old).copy(); v0[3:] = rhs
    v1 = v0.copy(); v1[1] = new_cross
    s0, s1 = solve(v0), solve(v1)
    n0, n1 = s0['numerator'], s1['numerator']
    d0, d1 = s0['determinant'], s1['determinant']
    game = all_orders(('numerator','determinant'), lambda s:
        (n1 if 'numerator' in s else n0)/(d1 if 'determinant' in s else d0))
    return {'original_numerator':n0,'new_numerator':n1,'delta_numerator':n1-n0,
        'original_determinant':d0,'new_determinant':d1,'delta_determinant':d1-d0,
        'decomposition':game}


def audit_channel(old_row, new_row):
    old, new = (coefficients(r['observation']) for r in (old_row,new_row))
    endpoint = np.asarray(old_row['controls'][-1])
    direction = np.asarray(old_row['observation']['tangents'][1])
    assert list(direction) == new_row['observation']['tangents'][1]
    np.testing.assert_allclose(np.linalg.norm(direction),1,atol=1e-15,rtol=0)
    hybrids = {}
    swaps = {'original':(), 'cross_only':(1,), 'matrix_only':(0,1,2),
        'rhs_only':(3,4), 'cross_and_rhs':(1,3,4), 'full':(0,1,2,3,4)}
    for name, indices in swaps.items():
        v = old.copy(); v[list(indices)] = new[list(indices)]
        row = solve(v); change = row['solution'][1]-beta(old)
        row.update(beta_delta_px=change, C2=(endpoint+row['solution'][1]*direction).tolist(),
                   C2_delta=(change*direction).tolist())
        hybrids[name] = row
    def group_value(selected):
        v = old.copy()
        if 'matrix' in selected: v[:3] = new[:3]
        if 'rhs' in selected: v[3:] = new[3:]
        return beta(v)
    attribution = all_orders(('matrix','rhs'),group_value)
    components = {}; nd = {}
    for context, rhs in (('old_rhs',old[3:]),('new_rhs',new[3:])):
        def matrix_value(selected):
            v = old.copy(); v[3:] = rhs
            for i, name in enumerate(FIELDS[:3]):
                if name in selected: v[i] = new[i]
            return beta(v)
        components[context] = all_orders(FIELDS[:3],matrix_value)
        nd[context] = numerator_denominator(old,new[1],rhs)
    # Hierarchical Shapley: split the matrix share internally at BOTH RHS contexts.
    components['symmetric'] = {n:float(np.mean([components[c]['shapley'][n]
        for c in ('old_rhs','new_rhs')])) for n in FIELDS[:3]}
    np.testing.assert_allclose(sum(components['symmetric'].values()),
        attribution['shapley']['matrix'],rtol=0,atol=1e-12)
    nd['symmetric'] = {n:float(np.mean([nd[c]['decomposition']['shapley'][n]
        for c in ('old_rhs','new_rhs')])) for n in ('numerator','determinant')}
    nd['cross_vs_hierarchical_roundoff'] = sum(nd['symmetric'].values())-components['symmetric']['a01']
    np.testing.assert_allclose(nd['cross_vs_hierarchical_roundoff'],0,rtol=0,atol=1e-12)
    gradient = np.asarray(list(hybrids['original']['gradient_beta'].values()))
    linear = gradient*(new-old)
    return {'coefficient_changes':dict(zip(FIELDS,map(float,new-old))), 'hybrids':hybrids,
        'matrix_rhs':attribution, 'matrix_components':components,'cross_numerator_determinant':nd,
        'first_order_prediction':dict(zip(FIELDS,map(float,linear))),
        'first_order_total':float(sum(linear)),
        'nonlinear_remainder':attribution['total']-float(sum(linear))}


def baseline_hashes(root):
    """Read previously generated SVGs; do not execute production or regenerate any fit."""
    manifest = json.loads(Path('outputs/geometry-baseline-20260908/baseline.json').read_text())['reports']
    prior = json.loads((root/'splice-factorial-production-audit/report.json').read_text())
    rows = []
    for row in prior['rows']:
        reference = Path(manifest[row['input']][row['stage']]['path'])
        retained = root/'splice-pair-production-audit'/Path(row['input']).stem/reference.name
        fresh_from_previous_round = Path(row['fresh_svg'])
        paths = {'baseline':reference,'retained':retained,'previous_fresh':fresh_from_previous_round}
        hashes = {k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in paths.items()}
        assert all(h == row['baseline_sha256'] for h in hashes.values())
        rows.append({'input':row['input'],'stage':row['stage'],'hashes':hashes})
    assert len(rows) == 36
    return {'count':len(rows),'rows':rows,'new_production_execution':False}


def run(source, output):
    if output.exists(): raise FileExistsError('Keep completed algebra evidence; use a new output directory.')
    raw = source.read_bytes(); saved = json.loads(raw)
    state_rows = {'original':saved['original'],**saved['states']}
    states = {}; max_error = 0.
    for name, row in state_rows.items():
        system = solve(coefficients(row['observation']))
        points = np.asarray(row['controls'])
        t0,t1 = np.asarray(row['observation']['tangents'])
        alpha,b = system['solution']
        controls = np.asarray([points[0],points[0]+alpha*t0,points[-1]+b*t1,points[-1]])
        error = float(np.max(abs(controls-points)))
        np.testing.assert_allclose(controls,points,atol=1e-11,rtol=0)
        np.testing.assert_allclose(system['solution'],row['observation']['alpha'],atol=1e-11,rtol=0)
        np.testing.assert_allclose(system['determinant'],row['observation']['determinant'],atol=1e-14,rtol=0)
        system.update(reconstructed_controls=controls.tolist(),control_error_max_px=error)
        states[name] = system; max_error = max(max_error,error)
    channels = {name:audit_channel(saved['states'][name+'-00'],saved['states'][name+'-10'])
        for name in ('P1','P5P1')}
    old = [coefficients(saved['states'][name+'-00']['observation']) for name in ('P1','P5P1')]
    changes = [coefficients(saved['states'][name+'-10']['observation'])-v for name,v in zip(('P1','P5P1'),old)]
    np.testing.assert_allclose(old[0]-old[1],saved['original']['observation']['point_terms'][5],atol=1e-14,rtol=0)
    # Same coefficient increment on either baseline: algebraic intervention only.
    context = all_orders(('base_system','coefficient_increment'),lambda s:
        beta(old[int('base_system' in s)]+changes[int('coefficient_increment' in s)])-
        beta(old[int('base_system' in s)]))
    mechanism = {}
    for name, removed in (('P1',(1,)),('P5P1',(5,1))):
        row = saved['states'][name+'-00']['observation']
        other = saved['states'][name+'-10']['observation']
        points = np.asarray([p for i,p in enumerate(saved['points']) if i not in removed])
        t = np.asarray(row['t']); w = 1-t
        b0,b1,b2,b3 = w**3,3*t*w*w,3*t*t*w,t**3
        residual = points-(b0+b1)[:,None]*points[0]-(b2+b3)[:,None]*points[-1]
        h = np.sum(b1[:,None]*residual,axis=0); k = float(sum(b1*b2))
        start,end = np.asarray(row['tangents']); following = np.asarray(other['tangents'][0])
        np.testing.assert_allclose([k*np.dot(start,end),np.dot(start,h)],
            [row['C'][0][1],row['X'][0]],atol=1e-13,rtol=0)
        da01 = k*np.dot(following-start,end); db0 = np.dot(following-start,h)
        delta = channels[name]['coefficient_changes']
        np.testing.assert_allclose([da01,db0],[delta['a01'],delta['b0']],atol=1e-13,rtol=0)
        angle_derivative = np.asarray([-start[1],start[0]])
        g = states[name+'-00']['gradient_beta']
        angle_terms = [g['a01']*k*np.dot(angle_derivative,end),g['b0']*np.dot(angle_derivative,h)]
        mechanism[name] = {'sum_B1_B2':k,'sum_B1_residual':h.tolist(),
            'delta_a01_from_rotation':float(da01),'delta_b0_from_rotation':float(db0),
            'angle_delta_rad':float(np.arctan2(np.linalg.det([start,following]),np.dot(start,following))),
            'beta_angle_derivative_channels_px_per_rad':list(map(float,angle_terms)),
            'beta_angle_derivative_total_px_per_rad':float(sum(angle_terms))}
    contribution_difference = {n:channels['P5P1']['matrix_rhs']['shapley'][n]-
        channels['P1']['matrix_rhs']['shapley'][n] for n in ('matrix','rhs')}
    target = saved['amplification']['projected_on_original_handle_axes']['tangent'][1]
    np.testing.assert_allclose(sum(contribution_difference.values()),target,atol=1e-12,rtol=0)
    np.testing.assert_allclose(context['total'],target,atol=1e-12,rtol=0)
    root = source.parent.parent
    hashes = baseline_hashes(root)
    assert hashlib.sha256(source.read_bytes()).hexdigest() == hashlib.sha256(raw).hexdigest()
    report = {'case':saved['case'],'method':'Saved equations only; hybrid systems are formal algebra, not native fits.',
        'source':str(source),'source_sha256':hashlib.sha256(raw).hexdigest(),
        'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'systems':states,'channels':channels,'rotation_mechanism':mechanism,
        'without_minus_with_P5':{'original_coefficient_changes':dict(zip(FIELDS,map(float,old[1]-old[0]))),
            'matrix_rhs_shapley_changes':contribution_difference,'total_beta_response_change':target,
            'context_vs_increment':context},
        'production_hashes':hashes,
        'validation':{'reconstructed_states':len(states),'max_control_error_px':max_error,
            'new_fits':0,'new_renders':0,'production_svgs_unchanged':36,
            'max_attribution_residual_px':max(abs(c['matrix_rhs']['closure_residual']) for c in channels.values())}}
    output.mkdir(parents=True)
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    lines = ['# Saved-system algebra audit','', 'All C2 displacements use the unchanged final handle direction.','',
        '| State | a00 | a01 | a11 | b0 | b1 | determinant | alpha | beta |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for name,s in states.items():
        numbers = [*s['coefficients'].values(),s['determinant'],*s['solution']]
        lines.append('| '+name+' | '+' | '.join(f'{v:.12f}' for v in numbers)+' |')
    for name,c in channels.items():
        lines += ['', '## '+name,'', '| Hybrid | beta | delta beta |','| --- | ---: | ---: |']
        for key,h in c['hybrids'].items():
            lines.append(f"| {key} | {h['solution'][1]:.12f} | {h['beta_delta_px']:+.12f} |")
        lines += ['', 'Matrix/RHS symmetric attribution: '+json.dumps(c['matrix_rhs']['shapley']),
            '', 'Unallocated main-effect interaction: '+str(c['matrix_rhs']['interaction_beyond_main']),
            '', 'Matrix components (RHS-averaged): '+json.dumps(c['matrix_components']['symmetric']),
            '', 'Numerator/determinant (RHS-averaged): '+json.dumps(c['cross_numerator_determinant']['symmetric'])]
    (output/'tables.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(report['validation']))
    print(json.dumps({'contribution_difference':contribution_difference,'context_vs_increment':context['shapley']}))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path('outputs/backend-investigation/splice-pair-factorial/report.json'))
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    run(args.source,args.output)
