"""Single pre-gap sample causality: unchanged flo_curves helpers and saved arcs.

Explicit saved IDs identify diagnostic subjects, never a runtime selection rule.
No thresholds, splice decisions, adaptive insertion or production paths change.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image

from tools.geometry_experiment import render
from tools.geometry_fixtures import PALETTE
from tools.geometry_metrics import palette_labels
from tools.splice_arcs_decomposition import (IDS, derivative, fragment, geometry_distance,
    project_parameters, ribbon_area, svg_document)
from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_composite_context_audit import (backend_retract, binary, components_holes,
    only_path, replace_command, svg_parts)
from tools.splice_event_budget_audit import select_records, trace_catalog
from tools.splice_gap_position_audit import at_arc, placements
from tools.splice_resampling_audit import cubic, length_data, refit_all, turn_at
from tools.splice_signed_gap_profile import outward


def ordered_samples(points, positions):
    arc, _ = length_data(points)
    positions = np.asarray(sorted(positions), dtype=float)
    if np.any(np.diff(positions) <= 0):
        raise ValueError('duplicate or unordered physical samples')
    return np.asarray([at_arc(points, arc, s) for s in positions]), positions


def observe(probe, jobs):
    lines = []
    for name, (points, tangents, parameters) in jobs.items():
        def pairs(p):
            return ';'.join(f'{x:.17g},{y:.17g}' for x, y in p)
        lines.append('|'.join((name, pairs(points), '-' if tangents is None else pairs(tangents),
            '-' if parameters is None else ','.join(f'{t:.17g}' for t in parameters))))
    result = subprocess.run([str(probe)], input='\n'.join(lines)+'\n', text=True,
                            capture_output=True, check=True)
    rows = {line.split('|', 1)[0]: json.loads(line.split('|', 1)[1])
            for line in result.stdout.splitlines()}
    assert rows.keys() == jobs.keys()
    return rows


def factorial_jobs(before, after, before_positions, after_positions, observations):
    """Diagnostic interventions only: tangent, common t, and sample weight.

    At old t, inserted sample receives physical-arc interpolation of common t;
    every old sample keeps its exact old t. At new t, use actual new chords.
    """
    old, new = observations
    old_t = np.interp(after_positions, before_positions, old['t'])
    common = np.flatnonzero(np.isin(after_positions, before_positions))
    assert np.array_equal(after[common], before)
    jobs = {}
    for tangent in (0, 1):
        for parameters in (0, 1):
            for weight in (0, 1):
                indices = np.arange(len(after)) if weight else common
                jobs[f'{tangent}{parameters}{weight}'] = (after[indices],
                    (old, new)[tangent]['tangents'],
                    (old_t if parameters == 0 else np.asarray(new['t']))[indices])
    return jobs, common


def handle_summary(controls, baseline):
    vectors = np.asarray([controls[1]-controls[0], controls[3]-controls[2]])
    delta = controls-baseline
    return {'controls': controls.tolist(), 'delta': delta.tolist(),
        'delta_lengths': np.linalg.norm(delta, axis=1).tolist(),
        'delta_angles_rad': np.arctan2(delta[:, 1], delta[:, 0]).tolist(),
        'handle_lengths': np.linalg.norm(vectors, axis=1).tolist(),
        'handle_angles_rad': np.arctan2(vectors[:, 1], vectors[:, 0]).tolist(),
        'endpoint_derivatives': (3*vectors).tolist()}


def projected_t(controls, positions):
    # Coarse nearest seed + Newton on the exact cubic. Monotonic projection is
    # checked; diagnostic seed resolution is not a geometric acceptance rule.
    grid = np.linspace(0, 1, 1025)
    curve = cubic(controls, grid)
    index = np.argmin(np.sum((positions[:, None]-curve[None])**2, axis=2), axis=1)
    t = grid[index]
    for _ in range(10):
        p, d = cubic(controls, t), derivative(controls, t)
        second = 6*((1-t)[:, None]*(controls[2]-2*controls[1]+controls[0])+
                    t[:, None]*(controls[3]-2*controls[2]+controls[1]))
        denominator = np.sum(d*d+(p-positions)*second, axis=1)
        t = np.clip(t-np.divide(np.sum((p-positions)*d, axis=1), denominator,
                    out=np.zeros(len(t)), where=abs(denominator)>1e-20), 0, 1)
    return t


def influence_profile(original, controls, area_sign):
    dense_t = np.linspace(0, 1, 8193)
    dense = cubic(original, dense_t)
    arc, _ = length_data(dense)
    s = np.linspace(0, 1, 1001)
    t = np.interp(s*arc[-1], arc, dense_t)
    p = cubic(original, t)
    matched = projected_t(controls, p)
    q = cubic(controls, matched)
    assert np.all(np.diff(matched) >= -1e-10)
    tangent = derivative(original, t)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    normal = area_sign*np.column_stack((-tangent[:, 1], tangent[:, 0]))
    signed = np.sum((q-p)*normal, axis=1)
    distance = np.linalg.norm(q-p, axis=1)
    integral = np.r_[0., np.cumsum((signed[:-1]+signed[1:])/2*np.diff(s)*arc[-1])]
    cumulative_distance = np.r_[0., np.cumsum((distance[:-1]+distance[1:])/2*np.diff(s)*arc[-1])]
    maximum = int(np.argmax(distance))
    first = 3*t[:,None]*(1-t[:,None])**2*(controls[1]-original[1])
    second = 3*t[:,None]**2*(1-t[:,None])*(controls[2]-original[2])
    return {'s_original_curve_arc': s.tolist(), 't_original': t.tolist(),
        't_projection': matched.tolist(), 'distance_px': distance.tolist(),
        'signed_normal_px': signed.tolist(), 'accumulated_normal_area_px2': integral.tolist(),
        'accumulated_distance_px2': cumulative_distance.tolist(),
        'max_distance_px': float(distance[maximum]), 'max_s': float(s[maximum]),
        'max_point': p[maximum].tolist(),
        'start_derivative_delta': (3*(controls[1]-original[1])).tolist(),
        'control1_contribution_same_t_px': first.tolist(),
        'control2_contribution_same_t_px': second.tolist(),
        'same_t_delta': (cubic(controls, t)-p).tolist(),
        'effect_support': 'Endpoints fixed. Nonzero control differences are polynomial throughout the interior; no finite onset cut or tolerance used.'}


def fit_term_details(observation):
    c = np.asarray(observation['C'])
    terms = np.asarray(observation['point_terms'])
    inverse = np.linalg.inv(c)
    # Per-observation statistical leverage in the two-handle linear problem.
    leverage = [float(np.trace(inverse@np.asarray([[a,b],[b,d]])))
                for a,b,d,_,_ in terms]
    return {'condition_number': float(np.linalg.cond(c)), 'point_leverage': leverage,
            'leverage_sum': sum(leverage), 'least_squares_weights': [1]*len(terms)}


def audit_production(baseline, prior, output):
    """No geometry gate: retained artifacts vs baseline and one fresh 36-SVG run.

    A mismatch is recorded, never retried until passing or overwritten. Raw
    VTracer repeatability evidence is limited to the first mismatching input.
    """
    from src.comparison import compare_vectorizations
    from src.vectorize import preprocess_image
    import vtracer

    output.mkdir(parents=True,exist_ok=False)
    reports=json.loads(baseline.read_text())['reports']
    rows=[]
    for filename, previous in reports.items():
        source=Path(filename)
        current=compare_vectorizations(source,output/source.stem)
        for stage,info in current.items():
            reference=Path(previous[stage]['path']).read_bytes()
            retained=(prior/source.stem/Path(previous[stage]['path']).name).read_bytes()
            actual=info['path'].read_bytes()
            rows.append({'input':filename,'stage':stage,
                'retained_equals_baseline':retained==reference,
                'fresh_equals_baseline':actual==reference,
                'baseline_sha256':hashlib.sha256(reference).hexdigest(),
                'retained_sha256':hashlib.sha256(retained).hexdigest(),
                'fresh_sha256':hashlib.sha256(actual).hexdigest(),
                'fresh_svg':str(info['path'])})
    repeatability=[]
    mismatch=next((r for r in rows if not r['fresh_equals_baseline']),None)
    if mismatch is not None:
        image=preprocess_image(Path(mismatch['input']))
        pixels=list(image.get_flattened_data())
        for repetition in range(4):
            svg=vtracer.convert_pixels_to_svg(pixels,image.size,mode='spline',filter_speckle=4,
                color_precision=5,hierarchical='stacked',corner_threshold=45)
            repeatability.append({'repetition':repetition,
                'input_rgba_sha256':hashlib.sha256(image.tobytes()).hexdigest(),
                'svg_utf8_sha256':hashlib.sha256(svg.encode()).hexdigest(),
                'same_as_saved_text':svg==Path(reports[mismatch['input']]['baseline']['path']).read_text()})
    report={'rows':rows,'retained_identical':sum(r['retained_equals_baseline'] for r in rows),
        'fresh_identical':sum(r['fresh_equals_baseline'] for r in rows),
        'raw_repeatability':repeatability,'repeatability_input':mismatch['input'] if mismatch else None,
        'note':'Single fresh run, not experimental 54+12 gate. Retained 36 artifacts independently checked. Repeatability does not select a favorable output.'}
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


def refresh_profiles(root, output):
    """Extend existing diagnostic evidence without repeating completed fits."""
    report=json.loads((output/'report.json').read_text())
    saved=json.loads((root/'splice-gap-position-pairs-8x-final/report.json').read_text())
    for case in report['cases']:
        old=next(c for c in saved['cases'] if c['id']==case['id'])
        displacement=np.asarray(old['offset'])+np.asarray(old['translation'])
        controls={n:np.asarray(r['controls'])+displacement for n,r in case['rows'].items()}
        # Original area's sign was established from its physical fill side.
        test=ribbon_area(controls['A'],controls['B'])
        area_sign=case['rows']['B']['area_total']/test
        for name in 'ABCDEF':
            case['rows'][name]['influence']=influence_profile(controls['A'],controls[name],area_sign)
        case['pair_influence']={f'{a}->{b}':influence_profile(controls[a],controls[b],area_sign)
            for a,b in (('B','D'),('C','E'),('A','F'),('B','C'),('D','E'))}
        directory=output/case['id'].replace(':','_')
        original_folder=root/'splice-gap-position-pairs-8x-final'/case['id'].replace(':','_')
        case['saved_render_equivalence_8x']={n:bool(np.array_equal(
            np.asarray(Image.open(directory/f'{n}-8x.png')),
            np.asarray(Image.open(original_folder/f'{s}.png'))))
            for n,s in (('A','original'),('B','initial'),('C','arc-75'))}
        assert all(case['saved_render_equivalence_8x'].values())
        context=[]
        original_paths, original_parts = svg_parts((original_folder/'original.svg').read_text())
        original_part=original_parts[old['contour']]
        for name,row in case['rows'].items():
            if not row['raster']:
                continue
            paths,parts=svg_parts((directory/f'{name}.svg').read_text())
            same=all(a.attrib==b.attrib for i,(a,b) in enumerate(zip(original_paths,paths)) if i!=old['path_index'])
            same &= all(a[1].group()==b[1].group() for i,(a,b) in enumerate(zip(original_parts,parts)) if i!=old['contour'])
            same &= all(a.group()==b.group() for i,(a,b) in enumerate(zip(original_part[2],parts[old['contour']][2])) if i!=old['segment'])
            assert same
            context.append(name)
        case['unchanged_other_commands_paths_and_subpaths']=context
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    # Keep the initial aborted production check as evidence, even if a later
    # one-shot check matches all 36. Never replace a mismatching generated SVG.
    production=root/'splice-pre-gap-production-audit/report.json'
    if production.exists():
        audit=json.loads(production.read_text())
        failed=root/'splice-pre-gap-production-check'
        evidence=[]
        for row in audit['rows']:
            candidate=failed/Path(row['input']).stem/Path(row['fresh_svg']).name
            if candidate.exists():
                sha=hashlib.sha256(candidate.read_bytes()).hexdigest()
                evidence.append({'input':row['input'],'stage':row['stage'],
                    'sha256':sha,'equals_baseline':sha==row['baseline_sha256'],
                    'artifact':str(candidate)})
        audit['initial_aborted_attempt']=evidence
        mismatch=next((row for row in evidence if not row['equals_baseline']),None)
        if mismatch is not None and not audit['raw_repeatability']:
            from src.vectorize import preprocess_image
            import vtracer
            image=preprocess_image(Path(mismatch['input']))
            pixels=list(image.get_flattened_data())
            audit['repeatability_input']=mismatch['input']
            for repetition in range(4):
                svg=vtracer.convert_pixels_to_svg(pixels,image.size,mode='spline',filter_speckle=4,
                    color_precision=5,hierarchical='stacked',corner_threshold=45)
                audit['raw_repeatability'].append({'repetition':repetition,
                    'input_rgba_sha256':hashlib.sha256(image.tobytes()).hexdigest(),
                    'svg_utf8_sha256':hashlib.sha256(svg.encode()).hexdigest()})
        production.write_text(json.dumps(audit,indent=2),encoding='utf-8')
    return report


def run(root, output, probe, terms_probe, node):
    if (output/'report.json').exists():
        raise FileExistsError('completed audit already exists; preserve its artifacts')
    output.mkdir(parents=True, exist_ok=True)
    catalog, _, _ = trace_catalog(root)
    records = {r['id']: r for r in select_records(root, catalog)}
    saved = json.loads((root/'splice-gap-position-pairs-8x-final/report.json').read_text())
    cases = []
    for identifier in reversed(IDS):
        case = next(c for c in saved['cases'] if c['id'] == identifier)
        physical = geometric_vertices(np.asarray(records[identifier]['points']))
        arc, _ = length_data(physical)
        selected, gap = case['selected_indices'], case['gap']
        omitted = [i for i in range(1, gap[0]) if i not in selected]
        suspect = omitted[0]
        variants, positions = placements(physical, selected, gap)
        gap75 = positions['arc-75']['s_whole_subarc']*arc[-1]
        base_positions = arc[selected]
        state_positions = {'A': arc, 'B': base_positions,
            'C': sorted([*base_positions, gap75]),
            'D': sorted([*base_positions, arc[suspect]]),
            'E': sorted([*base_positions, arc[suspect], gap75]),
            'F': np.delete(arc, suspect)}
        for i in omitted[1:]:
            state_positions[f'add-before-{i}'] = sorted([*base_positions, arc[i]])
        prior = max(i for i in selected if i < suspect)
        following = min(i for i in selected if i > suspect)
        inner = range(prior+1, following)
        peak = max(inner, key=lambda i: abs(turn_at(physical, i)))
        moves = {'original': arc[suspect], '25': arc[prior]+.25*(arc[following]-arc[prior]),
                 '50': arc[prior]+.5*(arc[following]-arc[prior]),
                 '75': arc[prior]+.75*(arc[following]-arc[prior]), 'max-turn': arc[peak]}
        # Extra interval sweep diagnoses smoothness vs piecewise tangent kinks;
        # never searches for a production optimum or changes a fit threshold.
        for fraction in np.linspace(.05, .95, 19):
            moves[f'sweep-{fraction:.2f}'] = arc[prior]+fraction*(arc[following]-arc[prior])
        for name, position in moves.items():
            state_positions[f'move-{name}'] = sorted([*base_positions, position])
            state_positions[f'move-{name}-with75'] = sorted([*base_positions, position, gap75])
        samples = {name: ordered_samples(physical, p) for name, p in state_positions.items()}
        fits = refit_all(probe, {n: p for n, (p, _) in samples.items()})
        observed = observe(terms_probe, {n: (p, None, None) for n, (p, _) in samples.items()})
        for name in samples:
            observation = observed[name]
            assert len(observation['actual_controls']) == fits[name]['returned_curves'] == 1
            assert not observation['would_reparameterize'] and not observation['would_split_after_initial'] and not observation['fallback']
            np.testing.assert_allclose(observation['initial_controls'], fits[name]['controls'], atol=1e-11, rtol=0)
            np.testing.assert_allclose(observation['actual_controls'][0], fits[name]['controls'], atol=1e-11, rtol=0)
        old_rows = {r['state']: r for r in case['rows']}
        for name, saved_name in (('A','original'),('B','initial'),('C','arc-75')):
            np.testing.assert_allclose(fits[name]['controls'], old_rows[saved_name]['raw_controls'], atol=1e-10, rtol=0)
        mechanisms = {}
        for before, after in (('B','D'),('C','E'),('F','A')):
            intervention, common = factorial_jobs(samples[before][0], samples[after][0],
                samples[before][1], samples[after][1], (observed[before],observed[after]))
            result = observe(terms_probe, intervention)
            np.testing.assert_allclose(result['000']['initial_controls'], fits[before]['controls'], atol=1e-10, rtol=0)
            np.testing.assert_allclose(result['111']['initial_controls'], fits[after]['controls'], atol=1e-10, rtol=0)
            controls = {k: np.asarray(v['initial_controls']) for k,v in result.items()}
            effects = {factor: {context: (controls[context[:index]+'1'+context[index+1:]]-
                controls[context[:index]+'0'+context[index+1:]]).tolist()
                for context in controls if context[index] == '0'}
                for index,factor in enumerate(('tangent','parameters','sample_weight'))}
            mechanisms[f'{before}->{after}'] = {'observer': result, 'effects': effects,
                'common_parameter_max_delta': float(np.max(abs(np.asarray(observed[before]['t'])-
                    np.asarray(observed[after]['t'])[common]))),
                'meaning': 'bits = tangent / chord parameters / inserted sample weight. Old-parameter insertion uses physical-arc interpolation, preserving every common t exactly.'}
        folder = root/'splice-gap-position-pairs-8x-final'/identifier.replace(':','_')
        source = (folder/'original.svg').read_text()
        paths, parts = svg_parts(source)
        part = parts[case['contour']]
        displacement = np.asarray(case['offset'])+np.asarray(case['translation'])
        original = backend_retract(fits['A']['controls'])+displacement
        world = physical+displacement
        cuts_o = project_parameters(original, world[gap])
        tangent = derivative(original, np.linspace(cuts_o[0],cuts_o[1],201))
        tangent /= np.linalg.norm(tangent,axis=1)[:,None]
        normal, _ = outward(tangent,cubic(original,np.linspace(cuts_o[0],cuts_o[1],201)),
                            binary(folder/'original-path.png'),case['box'],8)
        area_sign = float(np.sign(np.mean(np.sum(normal*np.column_stack((-tangent[:,1],tangent[:,0])),axis=1))))
        directory = output/identifier.replace(':','_')
        directory.mkdir(exist_ok=True)
        # Full raster confirmation for A..F, requested physical positions and all
        # omitted pre-gap vertices. Sweep states are fit-only sensitivity probes.
        raster_names = [n for n in samples if 'sweep-' not in n]
        jobs, rows = [], {}
        for name, (points, physical_positions) in samples.items():
            raw = fits[name]['controls']
            final = backend_retract(raw)+displacement
            np.testing.assert_allclose(final, raw+displacement, atol=1e-10, rtol=0)
            cuts = project_parameters(final,world[gap])
            intervals_o, intervals_v = (0.,*cuts_o,1.), (0.,*cuts,1.)
            areas = [area_sign*ribbon_area(fragment(original,a,b),fragment(final,c,d))
                for a,b,c,d in zip(intervals_o[:-1],intervals_o[1:],intervals_v[:-1],intervals_v[1:])]
            summary = handle_summary(raw, fits['A']['controls'])
            summary.update({'sample_count': len(points), 'points': points.tolist(),
                'physical_positions': physical_positions.tolist(), 'fit_observation': observed[name],
                'fit_statistics': fit_term_details(observed[name]),
                'cuts_t': cuts.tolist(), 'filled_area_delta_exact_px2': dict(zip(('before','gap','after'),areas)),
                'area_total': area_sign*ribbon_area(original,final),
                'max_distance_geometry': geometry_distance(original,final),
                'influence': influence_profile(original,final,area_sign), 'raster': {}})
            assert abs(sum(areas)-summary['area_total'])<1e-9
            rows[name] = summary
            if name in raster_names:
                # Saved source is already cropped; do not add a second viewBox.
                svg = replace_command(source,paths,part,case['segment'],backend_retract(raw),np.asarray(case['offset']))
                changed_paths, changed_parts = svg_parts(svg)
                assert all(a.attrib==b.attrib for i,(a,b) in enumerate(zip(paths,changed_paths)) if i!=part[0])
                assert all(a[1].group()==b[1].group() for i,(a,b) in enumerate(zip(parts,changed_parts)) if i!=case['contour'])
                assert all(a.group()==b.group() for i,(a,b) in enumerate(zip(part[2],changed_parts[case['contour']][2])) if i!=case['segment'])
                coverage_paths = deepcopy(svg_parts(svg)[0])
                for path in coverage_paths:
                    path.set('fill','#000000')
                coverage_svg = svg_document(coverage_paths,case['box'])
                for suffix, text in (('',svg),('-path',only_path(svg,part[0])),('-coverage',coverage_svg)):
                    path = directory/f'{name}{suffix}.svg'
                    path.write_text(text,encoding='utf-8')
                    for scale in (4,8):
                        jobs.append({'input':str(path.resolve()),'output':str((directory/f'{name}{suffix}-{scale}x.png').resolve()),'scale':scale})
        for scale in (4,8):
            jobs.append({'input':str((root/case['family']/case['case']/'reference.svg').resolve()),
                         'output':str((directory/f'reference-{scale}x.png').resolve()),'scale':scale})
        render(node,directory,'pre-gap-fit',jobs)
        fill = paths[part[0]].attrib['fill'].lstrip('#')
        rgb_fill = np.asarray([int(fill[i:i+2],16) for i in (0,2,4)])
        target = int(np.argmin(np.sum((np.asarray(PALETTE)-rgb_fill)**2,axis=1)))
        for scale in (4,8):
            box=case['box']; x,y,w,h=box
            reference=np.asarray(Image.open(directory/f'reference-{scale}x.png').convert('RGB'))[y*scale:(y+h)*scale,x*scale:(x+w)*scale]
            labels_ref=palette_labels(reference,PALETTE)
            original_rgb=np.asarray(Image.open(directory/f'A-{scale}x.png').convert('RGB'))
            mask_o=binary(directory/f'A-path-{scale}x.png')
            for name in raster_names:
                rgb=np.asarray(Image.open(directory/f'{name}-{scale}x.png').convert('RGB'))
                labels=palette_labels(rgb,PALETTE)
                mask=binary(directory/f'{name}-path-{scale}x.png')
                changed=mask^mask_o; visible=np.any(rgb!=original_rgb,axis=2)
                rows[name]['raster'][str(scale)] = {
                    'path_lost_px2':float((mask_o&~mask).sum()/scale**2),
                    'path_added_px2':float((mask&~mask_o).sum()/scale**2),
                    'path_hidden_px2':float((changed&~visible).sum()/scale**2),
                    'rgb_changed_px2':float(visible.sum()/scale**2),
                    'reference_wrong_px2':float((labels!=labels_ref).sum()/scale**2),
                    'reference_target_missing_px2':float(((labels_ref==target)&(labels!=target)).sum()/scale**2),
                    'reference_target_excess_px2':float(((labels_ref!=target)&(labels==target)).sum()/scale**2),
                    'topology':components_holes(mask),
                    'coverage':bool(np.all(binary(directory/f'{name}-coverage-{scale}x.png')))}
        interaction=fits['E']['controls']-fits['D']['controls']-fits['C']['controls']+fits['B']['controls']
        sample={'index':suspect,'point':physical[suspect].tolist(), 'world_point':world[suspect].tolist(),
            'physical_s_px':float(arc[suspect]),'normalized_s':float(arc[suspect]/arc[-1]),
            'distance_to_endpoints_px':[float(arc[suspect]),float(arc[-1]-arc[suspect])],
            'neighbor_events':[prior,following], 'event_distances_px':[float(arc[suspect]-arc[prior]),float(arc[following]-arc[suspect])],
            'distance_before_gap_px':float(arc[gap[0]]-arc[suspect]),
            'turn_rad':turn_at(physical,suspect),
            'neighbor_turns':{str(i):turn_at(physical,i) for i in inner},
            'local_interval_positions_px':[float(arc[prior]),float(arc[following])],
            'removed_indices_before_gap':omitted}
        cases.append({'id':identifier,'gap':gap,'gap_arc_positions_px':arc[gap].tolist(),
            'physical_arc_length_px':float(arc[-1]),'physical_vertices':physical.tolist(),
            'selected_indices':selected,'suspect':sample,'sample75':positions['arc-75'],
            'rows':rows,'mechanism_interventions':mechanisms,
            'controls_interaction_E_minus_D_minus_C_plus_B':interaction.tolist(),
            'interaction_control_norms':np.linalg.norm(interaction,axis=1).tolist(),
            'method': 'A original; B initial; C initial+gap75; D initial+first omitted pre-gap; E both; F original minus pre-gap. Moves only change physical support; no selector.'})
    source=root/'cargo-home/registry/src/index.crates.io-1949cf8c6b5b557f/flo_curves-0.3.1/src/bezier/fit.rs'
    report={'cases':cases,'original_fit_source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'terms_probe_sha256':hashlib.sha256(terms_probe.read_bytes()).hexdigest(),
        'observer': 'Original cached Rust fit.rs included unchanged; its private chord/tangent/generate/error helpers called directly. Actual output independently checked against existing fit-sampling probe. Factorial overrides diagnostic only.'}
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('outputs/backend-investigation'))
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--probe',type=Path,default=Path('outputs/backend-investigation/target-fit-sampling/debug/chromapath-fit-sampling-probe.exe'))
    parser.add_argument('--terms-probe',type=Path,default=Path('outputs/backend-investigation/target-fit-terms/debug/chromapath-fit-terms-probe.exe'))
    parser.add_argument('--node',default='node')
    parser.add_argument('--production-only',action='store_true')
    parser.add_argument('--refresh-profiles',action='store_true')
    args=parser.parse_args()
    if args.refresh_profiles:
        report=refresh_profiles(args.root,args.output)
        print(json.dumps({'updated_cases':len(report['cases'])}))
    elif args.production_only:
        report=audit_production(Path('outputs/geometry-baseline-20260908/baseline.json'),
            args.root/'splice-arcs-production-check',args.output)
        print(json.dumps({'retained_identical':report['retained_identical'],
                          'fresh_identical':report['fresh_identical']}))
    else:
        report=run(args.root,args.output,args.probe,args.terms_probe,args.node)
        print(json.dumps({'cases':[(c['id'],len(c['rows'])) for c in report['cases']],'report':str(args.output/'report.json')}))
