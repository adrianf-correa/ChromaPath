"""Causal gap / rest-of-cubic / painter decomposition of saved arcs ablations.

Only diagnostic SVGs are constructed. Physical gap boundaries define ownership;
no backend, sample selector or production decision is changed.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import cv2
import numpy as np
from PIL import Image

from tools.geometry_experiment import render
from tools.geometry_fixtures import PALETTE
from tools.geometry_metrics import palette_labels
from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_composite_context_audit import (binary, components_holes,
    max_boundary_distance, path_translation, svg_parts, values)
from tools.splice_event_budget_audit import select_records, trace_catalog
from tools.splice_resampling_audit import cubic, distances_to_polyline, length_data
from tools.splice_signed_gap_profile import physical_profile, outward, project_cubic, stats


IDS = ('arcs-192-phase0.5:c1:s13', 'arcs-384-phase0.5:c4:s10')


def derivative(controls, t):
    t = np.asarray(t)[:, None]
    edges = np.diff(controls, axis=0)
    return 3*((1-t)**2*edges[0]+2*(1-t)*t*edges[1]+t*t*edges[2])


def project_parameters(controls, positions):
    dense_t = np.linspace(0, 1, 16385)
    dense = cubic(controls, dense_t)
    nearest = np.argmin(np.sum((positions[:, None]-dense[None])**2, axis=2), axis=1)
    t = dense_t[nearest]
    for _ in range(8):
        p = cubic(controls, t)
        d = derivative(controls, t)
        second = 6*((1-t)[:, None]*(controls[2]-2*controls[1]+controls[0])+
                    t[:, None]*(controls[3]-2*controls[2]+controls[1]))
        denominator = np.sum(d*d+(p-positions)*second, axis=1)
        step = np.divide(np.sum((p-positions)*d, axis=1), denominator,
                         out=np.zeros(len(t)), where=abs(denominator)>1e-20)
        t = np.clip(t-step, 0, 1)
    return t


def fragment(controls, start, end):
    endpoints = cubic(controls, np.asarray([start, end]))
    tangents = derivative(controls, np.asarray([start, end]))*(end-start)/3
    return np.asarray([endpoints[0], endpoints[0]+tangents[0],
                       endpoints[1]-tangents[1], endpoints[1]])


def cross(a, b):
    return float(a[0]*b[1]-a[1]*b[0])


def curve_integral(controls):
    nodes, weights = np.polynomial.legendre.leggauss(8)
    t = (nodes+1)/2
    p, d = cubic(controls, t), derivative(controls, t)
    return float(np.sum(weights*(p[:, 0]*d[:, 1]-p[:, 1]*d[:, 0]))/4)


def ribbon_area(original, variant):
    return (curve_integral(original)+cross(original[-1], variant[-1])/2-
            curve_integral(variant)+cross(variant[0], original[0])/2)


def coords(points):
    return ' '.join(format(float(x), '.17g') for x in np.asarray(points).ravel())


def curve_command(controls):
    return 'C'+coords(controls[1:])+' '


def curve_d(controls):
    return 'M'+coords(controls[0])+' '+curve_command(controls)


def ribbon_d(original, variant):
    return (curve_d(original)+'L'+coords(variant[-1])+' '+
            curve_command(variant[::-1])+'Z')


def svg_document(paths, box):
    x, y, width, height = box
    root = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg',
        'width': str(width), 'height': str(height),
        'viewBox': f'{x} {y} {width} {height}'})
    root.extend(deepcopy(paths))
    return ET.tostring(root, encoding='unicode')


def diagnostic_path(d, stroke=False):
    attrs = {'d': d, 'fill': 'none' if stroke else '#000000'}
    if stroke:
        attrs.update({'stroke': '#000000', 'stroke-width': '1'})
    return ET.Element('path', attrs)


def geometry_distance(original, variant):
    p = cubic(original, np.linspace(0, 1, 257))
    q = cubic(variant, np.linspace(0, 1, 2049))
    forward, _ = distances_to_polyline(p, q)
    reverse, _ = distances_to_polyline(cubic(variant, np.linspace(0, 1, 257)),
                                       cubic(original, np.linspace(0, 1, 2049)))
    return {'bidirectional_max_px': float(max(forward.max(), reverse.max())),
            'same_parameter_max_px': float(np.max(np.linalg.norm(
                cubic(original, np.linspace(0, 1, 1025))-
                cubic(variant, np.linspace(0, 1, 1025)), axis=1)))}


def vector_subpaths(paths, parts, index, count=257):
    """Dense vector contours; winding signs preserve holes in nonzero fill."""
    result = []
    for part in parts:
        if part[0] != index:
            continue
        start = values(part[1].group().split('C')[0])[:2]
        pieces = []
        for command in part[2]:
            controls = np.vstack((start, values(command.group())[:6].reshape(3, 2)))
            pieces.append(cubic(controls, np.linspace(0, 1, count))[:-1])
            start = controls[-1]
        polygon = np.vstack(pieces)+path_translation(paths[index])
        signed = np.sum(polygon[:, 0]*np.roll(polygon[:, 1], -1)-
                        polygon[:, 1]*np.roll(polygon[:, 0], -1))
        result.append((polygon.astype(np.float32), int(np.sign(signed))))
    return result


def path_contains(polygons, points):
    winding = np.zeros(len(points), dtype=int)
    for polygon, sign in polygons:
        winding += sign*np.asarray([cv2.pointPolygonTest(polygon, tuple(map(float, point)), False)>0
                                    for point in points], dtype=int)
    return winding != 0


def continuous_exposure(original, variant, higher_paths, area_sign, t_count=513, u_count=16):
    """Integrate a curve-to-curve ribbon against higher vector fill boundaries.

    This is vector quadrature, not raster coverage. Straight attribution caps
    follow the same partition as ribbon_area. Sample density is reported.
    """
    t = np.linspace(0, 1, t_count)
    u, weights = np.polynomial.legendre.leggauss(u_count)
    u, weights = (u+1)/2, weights/2
    a, b = cubic(original, t), cubic(variant, t)
    da, db = derivative(original, t), derivative(variant, t)
    points = a[:, None]+u[None, :, None]*(b-a)[:, None]
    dt = da[:, None]+u[None, :, None]*(db-da)[:, None]
    du = (b-a)[:, None]
    jacobian = dt[:, :, 0]*du[:, :, 1]-dt[:, :, 1]*du[:, :, 0]
    hidden = np.zeros(len(points.reshape(-1, 2)), dtype=bool)
    for polygons in higher_paths:
        hidden |= path_contains(polygons, points.reshape(-1, 2))
    hidden = hidden.reshape(jacobian.shape)
    def integral(field):
        return float(np.trapezoid(field@weights, t))
    return {'t_samples': t_count, 'cross_ribbon_samples': u_count,
            'signed_total_px2': area_sign*integral(jacobian),
            'signed_hidden_px2': area_sign*integral(jacobian*hidden),
            'signed_exposed_px2': area_sign*integral(jacobian*~hidden),
            'absolute_total_px2': integral(abs(jacobian)),
            'absolute_hidden_px2': integral(abs(jacobian)*hidden),
            'absolute_exposed_px2': integral(abs(jacobian)*~hidden)}


def stage_documents(paths, part, controls, original_controls, cuts, original_cuts, box):
    target = part[0]
    clone = deepcopy(paths[target])
    clone.attrib.update({'d': part[1].group(), 'fill': '#000000'})
    full_black = deepcopy(paths[target])
    full_black.attrib['fill'] = '#000000'
    stroke_subpath = deepcopy(clone)
    stroke_subpath.attrib.update({'fill': 'none', 'stroke': '#000000', 'stroke-width': '1'})
    gap = fragment(controls, *cuts)
    original_gap = fragment(original_controls, *original_cuts)
    result = {'gap_stroke': [diagnostic_path(curve_d(gap), True)],
              'curve_stroke': [diagnostic_path(curve_d(controls), True)],
              'subpath_stroke': [stroke_subpath], 'subpath_fill': [clone],
              'path_fill': [full_black], 'gap_ribbon': [diagnostic_path(ribbon_d(original_gap, gap))],
              'final': paths, 'target_last': [p for i, p in enumerate(paths) if i != target]+[paths[target]]}
    evenodd = deepcopy(paths)
    for p in evenodd:
        p.attrib['fill-rule'] = 'evenodd'
    result['final_evenodd'] = evenodd
    contrast = deepcopy(paths)
    contrast[target].attrib['fill'] = '#00FF00'
    result['contrast_final'] = contrast
    result['contrast_prefix'] = contrast[:target+1]
    result['contrast_target_last'] = [p for i, p in enumerate(contrast) if i != target]+[contrast[target]]
    coverage = deepcopy(paths)
    for p in coverage:
        p.attrib['fill'] = '#000000'
    result['coverage'] = coverage
    for layer in range(target, len(paths)):
        result[f'prefix-{layer}'] = paths[:layer+1]
    for layer, p in enumerate(paths):
        if layer != target:
            result[f'without-{layer}'] = [item for i, item in enumerate(paths) if i != layer]
        alone = deepcopy(p)
        alone.attrib['fill'] = '#000000'
        result[f'layer-{layer}'] = [alone]
    return {name: svg_document(items, box) for name, items in result.items()}


def counterfactual_paths(original_paths, original_part, segment, original,
                         variant, cuts_original, cuts_variant, kind, displacement):
    """Exchange one physical interval, with straight attribution caps at cuts.

    Caps close ribbons and cancel in the signed area sum. They are not a
    proposed geometry reconstruction or a production splice.
    """
    source = original if kind == 'gap-only' else variant
    middle = variant if kind == 'gap-only' else original
    source_cuts = cuts_original if kind == 'gap-only' else cuts_variant
    middle_cuts = cuts_variant if kind == 'gap-only' else cuts_original
    before = fragment(source, 0, source_cuts[0])-displacement
    inner = fragment(middle, *middle_cuts)-displacement
    after = fragment(source, source_cuts[1], 1)-displacement
    changed = (curve_command(before)+'L'+coords(inner[0])+' '+curve_command(inner)+
               'L'+coords(after[0])+' '+curve_command(after))
    paths = deepcopy(original_paths)
    path_index, subpath, commands = original_part
    command = commands[segment]
    d = paths[path_index].attrib['d']
    start, end = subpath.start()+command.start(), subpath.start()+command.end()
    paths[path_index].attrib['d'] = d[:start]+changed+d[end:]
    return paths


def area(mask, scale):
    return float(np.count_nonzero(mask)/scale**2)


def compare_mask(original, variant, scale):
    return {'lost_px2': area(original & ~variant, scale),
            'added_px2': area(variant & ~original, scale),
            'divergent_px2': area(original ^ variant, scale),
            'coverage_px2': area(variant, scale),
            'topology': components_holes(variant),
            'boundary_max_raster_px': max_boundary_distance(original, variant, scale)}


def run(root, output, node, scales=(4, 8), reuse_renders=False):
    output.mkdir(parents=True, exist_ok=reuse_renders)
    catalog, _, _ = trace_catalog(root)
    records = {row['id']: row for row in select_records(root, catalog)}
    saved = json.loads((root/'splice-gap-position-pairs-8x-final/report.json').read_text())
    cases = []
    for identifier in IDS:
        case = next(row for row in saved['cases'] if row['id'] == identifier)
        folder = root/'splice-gap-position-pairs-8x-final'/identifier.replace(':', '_')
        points = geometric_vertices(np.asarray(records[identifier]['points']))
        displacement = np.asarray(case['offset'])+np.asarray(case['translation'])
        world_physical = points+displacement
        original = np.asarray(case['rows'][0]['emitted_controls'])+displacement
        original_cuts = project_parameters(original, world_physical[case['gap']])
        s, p, tangent, gap_length = physical_profile(points, case['gap'])
        mask_original = binary(folder/'original-path.png').astype(float)
        normals, _ = outward(tangent, project_cubic(original, p+displacement),
                             mask_original, case['box'], 8)
        left = np.column_stack((-tangent[:, 1], tangent[:, 0]))
        area_sign = float(np.sign(np.mean(np.sum(normals*left, axis=1))))
        original_svg = (folder/'original.svg').read_text()
        original_paths, original_parts = svg_parts(original_svg)
        original_part = original_parts[case['contour']]
        higher_vector = [vector_subpaths(original_paths, original_parts, index)
                         for index in range(case['path_index']+1, len(original_paths))]
        directory = output/identifier.replace(':', '_')
        directory.mkdir(exist_ok=reuse_renders)
        states, jobs = {}, []
        for row in case['rows']:
            state = row['state']
            svg = (folder/f'{state}.svg').read_text()
            paths, parts = svg_parts(svg)
            part = parts[case['contour']]
            # The only mutated object must remain exactly the one saved cubic.
            unchanged_paths = all(p.attrib == q.attrib for i, (p, q) in
                                  enumerate(zip(original_paths, paths)) if i != part[0])
            unchanged_subpaths = all(a[1].group() == b[1].group() for i, (a, b) in
                                     enumerate(zip(original_parts, parts)) if i != case['contour'])
            unchanged_commands = all(a.group() == b.group() for i, (a, b) in
                enumerate(zip(original_part[2], part[2])) if i != case['segment'])
            assert unchanged_paths and unchanged_subpaths and unchanged_commands
            controls = np.asarray(row['emitted_controls'])+displacement
            cuts = project_parameters(controls, world_physical[case['gap']])
            intervals_o = (0., *original_cuts, 1.)
            intervals_v = (0., *cuts, 1.)
            fragments_o = [fragment(original, a, b) for a, b in zip(intervals_o[:-1], intervals_o[1:])]
            fragments_v = [fragment(controls, a, b) for a, b in zip(intervals_v[:-1], intervals_v[1:])]
            signed_areas = [area_sign*ribbon_area(a, b) for a, b in zip(fragments_o, fragments_v)]
            curve_shift = np.sum((project_cubic(controls, p+displacement)-
                                  project_cubic(original, p+displacement))*normals, axis=1)
            states[state] = {'position': row.get('position'), 'cuts_t': cuts.tolist(),
                'controls_world': controls.tolist(), 'control_delta_from_original': (controls-original).tolist(),
                'continuous_gap': geometry_distance(fragments_o[1], fragments_v[1]),
                'continuous_before_gap': geometry_distance(fragments_o[0], fragments_v[0]),
                'continuous_curve': geometry_distance(original, controls),
                'signed_gap_shift': stats(curve_shift, gap_length),
                'signed_gap_shift_profile_px': curve_shift.tolist(),
                'filled_area_delta_exact_px2': {'before_gap': signed_areas[0], 'gap': signed_areas[1],
                    'after_gap': signed_areas[2], 'total': area_sign*ribbon_area(original, controls),
                    'sum_residual': sum(signed_areas)-area_sign*ribbon_area(original, controls)},
                'unchanged_other_paths': unchanged_paths, 'unchanged_other_subpaths': unchanged_subpaths,
                'unchanged_other_commands': unchanged_commands, 'raster': {}}
            states[state]['continuous_composition'] = {
                'gap': continuous_exposure(fragments_o[1], fragments_v[1], higher_vector, area_sign),
                'before_gap': continuous_exposure(fragments_o[0], fragments_v[0], higher_vector, area_sign),
                'whole_changed_curve': continuous_exposure(original, controls, higher_vector, area_sign)}
            if state in ('initial', 'arc-75'):
                refined = [vector_subpaths(original_paths, original_parts, index, 513)
                           for index in range(case['path_index']+1, len(original_paths))]
                states[state]['continuous_composition']['refined_whole_curve'] = continuous_exposure(
                    original, controls, refined, area_sign, 1025, 32)
            docs = stage_documents(paths, part, controls, original, cuts, original_cuts, case['box'])
            for kind in ('gap-only', 'rest-only'):
                altered = counterfactual_paths(original_paths, original_part, case['segment'],
                    original, controls, original_cuts, cuts, kind, np.asarray(case['translation']))
                docs[kind] = svg_document(altered, case['box'])
            for stage, text_svg in docs.items():
                path = directory/f'{state}-{stage}.svg'
                if reuse_renders and path.exists():
                    assert path.read_text(encoding='utf-8') == text_svg, path
                else:
                    path.write_text(text_svg, encoding='utf-8')
                for scale in scales:
                    png = directory/f'{state}-{stage}-{scale}x.png'
                    if reuse_renders and png.exists():
                        continue
                    jobs.append({'input': str(path.resolve()),
                                 'output': str(png.resolve()),
                                 'scale': scale})
        if jobs:
            render(node, directory, 'decomposition-contrast' if reuse_renders else 'decomposition', jobs)
        for scale in scales:
            x, y, width, height = case['box']
            grid_y, grid_x = np.indices((height*scale, width*scale))
            world = np.column_stack((x+(grid_x.ravel()+0.5)/scale,
                                     y+(grid_y.ravel()+0.5)/scale))
            _, projected = distances_to_polyline(world, world_physical)
            arc, _ = length_data(points)
            gap_owned = ((projected >= arc[case['gap'][0]]/arc[-1]) &
                         (projected <= arc[case['gap'][1]]/arc[-1])).reshape(grid_x.shape)
            def rgb(state, stage):
                return np.asarray(Image.open(directory/f'{state}-{stage}-{scale}x.png').convert('RGB'))
            def mask(state, stage):
                return binary(directory/f'{state}-{stage}-{scale}x.png')
            original_final = rgb('original', 'final')
            if scale == 8:
                assert np.array_equal(original_final, np.asarray(Image.open(folder/'original.png').convert('RGB')))
                reference = np.asarray(Image.open(folder/'reference-full.png').convert('RGB'))
            else:
                reference = np.asarray(Image.open(root/case['family']/case['case']/'reference.png').convert('RGB'))
            reference = reference[y*scale:(y+height)*scale, x*scale:(x+width)*scale]
            reference_labels = palette_labels(reference, PALETTE)
            original_labels = palette_labels(original_final, PALETTE)
            original_error = original_labels != reference_labels
            original_path_mask = mask('original', 'path_fill')
            stages = [key for key in docs if key not in ('gap_ribbon',) and not key.startswith('layer-')]
            higher_covered = np.zeros_like(original_path_mask)
            for index in range(case['path_index']+1, len(original_paths)):
                higher_covered |= mask('original', f'layer-{index}')
            for state, entry in states.items():
                stage_rows = {}
                for stage in stages:
                    image = rgb(state, stage)
                    baseline = rgb('original', stage)
                    changed = np.any(image != baseline, axis=2)
                    stage_rows[stage] = {'rgb_divergent_px2': area(changed, scale),
                        'palette_divergent_px2': area(palette_labels(image, PALETTE) !=
                                                      palette_labels(baseline, PALETTE), scale)}
                    if stage in ('gap_stroke', 'curve_stroke', 'subpath_stroke', 'subpath_fill', 'path_fill', 'coverage'):
                        stage_rows[stage].update(compare_mask(mask('original', stage), mask(state, stage), scale))
                final = rgb(state, 'final')
                labels = palette_labels(final, PALETTE)
                changed_rgb = np.any(final != original_final, axis=2)
                changed_path = mask(state, 'path_fill') ^ original_path_mask
                error = labels != reference_labels
                attribution = {}
                for name, owner in (('gap', gap_owned), ('rest', ~gap_owned)):
                    attribution[name] = {'path_change_px2': area(changed_path & owner, scale),
                        'path_change_hidden_px2': area(changed_path & owner & ~changed_rgb, scale),
                        'path_change_exposed_px2': area(changed_path & owner & changed_rgb, scale),
                        'path_change_covered_by_higher_px2': area(changed_path & owner & higher_covered, scale),
                        'new_wrong_color_px2': area(error & ~original_error & owner, scale),
                        'fixed_wrong_color_px2': area(original_error & ~error & owner, scale),
                        'wrong_color_delta_px2': area(error & owner, scale)-area(original_error & owner, scale)}
                occluding_layers = {str(index): area(changed_path & mask('original', f'layer-{index}'), scale)
                                    for index in range(case['path_index']+1, len(original_paths))}
                layer_opacity = {}
                for index in range(case['path_index']+1, len(original_paths)):
                    gray = rgb('original', f'layer-{index}')[:, :, 0]
                    partial = changed_path & (gray > 0) & (gray < 255)
                    layer_opacity[str(index)] = {'fully_opaque_change_px2': area(changed_path & (gray == 0), scale),
                        'partial_change_px2': area(partial, scale),
                        'uncovered_change_px2': area(changed_path & (gray == 255), scale),
                        'partial_hidden_final_px2': area(partial & ~changed_rgb, scale)}
                hybrid_errors = {kind: area(palette_labels(rgb(state, kind), PALETTE) != reference_labels, scale)
                                 for kind in ('gap-only', 'rest-only')}
                hybrid_baselines = {kind: area(palette_labels(rgb('original', kind), PALETTE) != reference_labels, scale)
                                    for kind in ('gap-only', 'rest-only')}
                contrast_changed = np.any(rgb(state, 'contrast_final') != rgb('original', 'contrast_final'), axis=2)
                baseline_error = area(original_error, scale)
                total_error = area(error, scale)
                entry['raster'][str(scale)] = {'stages': stage_rows, 'physical_ownership': attribution,
                    'higher_layer_cover_px2': occluding_layers,
                    'higher_layer_opacity': layer_opacity,
                    'contrast_fill_path_change_exposed_px2': area(changed_path & contrast_changed, scale),
                    'contrast_fill_path_change_hidden_px2': area(changed_path & ~contrast_changed, scale),
                    'wrong_color_px2': total_error,
                    'missing_target_px2': area((reference_labels == case['target_palette_index']) &
                                               (labels != case['target_palette_index']), scale),
                    'extra_target_px2': area((reference_labels != case['target_palette_index']) &
                                             (labels == case['target_palette_index']), scale),
                    'hybrid_wrong_color_px2': hybrid_errors,
                    'hybrid_original_wrong_color_px2': hybrid_baselines,
                    'hybrid_original_rgb_difference_px2': {kind: area(np.any(rgb('original', kind) != original_final, axis=2), scale)
                                                         for kind in ('gap-only', 'rest-only')},
                    'hybrid_error_interaction_px2': total_error-baseline_error-
                        sum(value-hybrid_baselines[kind] for kind, value in hybrid_errors.items()),
                    'evenodd_equals_nonzero': bool(np.array_equal(rgb(state, 'final_evenodd'), final)),
                    'final_8x_equals_saved': bool(np.array_equal(final, np.asarray(Image.open(folder/f'{state}.png').convert('RGB')))) if scale==8 else None}
        cases.append({'id': identifier, 'box': case['box'], 'gap': case['gap'],
            'original_cuts_t': original_cuts.tolist(),
            'path_index': case['path_index'], 'paths': [{'index': i, 'fill': p.attrib['fill'],
                'fill_rule': p.attrib.get('fill-rule', 'nonzero'),
                'subpaths': sum(part[0] == i for part in original_parts)} for i, p in enumerate(original_paths)],
            'states': states})
    report = {'cases': cases, 'scales': list(scales),
        'method': 'Saved single-command ablations only. Exact cubic fragments at nearest physical gap stations; signed ribbon area via polynomial quadrature. Raster ownership is nearest projection to physical polyline (gap vs remainder), a diagnostic partition distinct from capped vector ribbons. Progressive outline/subpath/path/prefix/full renders, layer removal/order and evenodd counterfactuals. Hybrid gap/rest exchange has straight caps at diagnostic boundaries; no proposed splice rule.'}
    (output/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('outputs/backend-investigation'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--node', default='node')
    parser.add_argument('--reuse-renders', action='store_true', help='Validate/reuse saved renders, render only added diagnostics')
    args = parser.parse_args()
    report = run(args.root, args.output, args.node, reuse_renders=args.reuse_renders)
    for case in report['cases']:
        print(case['id'])
        for name in ('initial', 'arc-50', 'arc-75'):
            state = case['states'][name]
            print(name, state['filled_area_delta_exact_px2'], state['raster']['8']['physical_ownership'])
