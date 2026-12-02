"""Diagnose saved fit/coverage divergence; isolated, never a production rule."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_event_budget_audit import (describe_events, distance_to_other_contours,
                                             select_records, trace_catalog)
from tools.splice_joint_event_audit import selected_indices, stroke_raster
from tools.splice_resampling_audit import (cubic, distances_to_polyline, length_data,
                                           sample_polyline)
from tools.splice_direction_audit import curve_locus_distance


DETAIL_IDS = (
    "seam-96-phase0.5:candidate:s0", "seam-192-phase0.5:candidate:s0",
    "seam-384-phase0.5:candidate:s0", "triple-junction-384-phase0:c3:s10",
    "thin-neck-192-phase0.5:c1:s16",
    "inclined-neck-192-phase0.5:c1:s25", "inclined-neck-384-phase0:c1:s23",
    "Mickey_Mouse:c8:s63", "small-regions-clean:c1:s55",
    "small-regions-clean:c12:s7", "Cubo mágico:c7:s46",
    "curved-stroke-192-phase0:c4:s6")


def signed_projection(samples, polyline):
    arc, lengths = length_data(polyline)
    edges = np.diff(polyline, axis=0)
    distances, signs, positions = [], [], []
    for block in np.array_split(samples, max(1, (len(samples)+127)//128)):
        offset = block[:, None, :]-polyline[None, :-1, :]
        fractions = np.clip(np.einsum('ijk,jk->ij', offset, edges) /
                            np.maximum(lengths**2, 1e-30), 0, 1)
        residual = offset-fractions[:, :, None]*edges[None, :, :]
        squared = np.einsum('ijk,ijk->ij', residual, residual)
        nearest = squared.argmin(axis=1)
        rows = np.arange(len(block))
        chosen = residual[rows, nearest]
        tangent = edges[nearest]
        distances.extend(np.sqrt(squared[rows, nearest]).tolist())
        signs.extend(((tangent[:, 0]*chosen[:, 1]-tangent[:, 1]*chosen[:, 0]) /
                      np.maximum(lengths[nearest], 1e-30)).tolist())
        positions.extend(((arc[nearest]+fractions[rows, nearest]*lengths[nearest]) /
                          max(arc[-1], 1e-30)).tolist())
    return np.asarray(distances), np.asarray(signs), np.asarray(positions)


def distribution(values):
    return {"max": float(values.max()), "mean": float(values.mean()),
            "rms": float(np.sqrt(np.mean(values**2))),
            **{f"p{p}": float(np.percentile(values, p)) for p in (90, 95, 99)}}


def curvature(controls):
    t = np.linspace(0, 1, 1025)
    p0, p1, p2, p3 = controls
    velocity = (3*(1-t)[:, None]**2*(p1-p0)+6*((1-t)*t)[:, None]*(p2-p1)+
                3*t[:, None]**2*(p3-p2))
    acceleration = 6*(1-t)[:, None]*(p2-2*p1+p0)+6*t[:, None]*(p3-2*p2+p1)
    speed = np.linalg.norm(velocity, axis=1)
    signed = ((velocity[:, 0]*acceleration[:, 1]-velocity[:, 1]*acceleration[:, 0]) /
              np.maximum(speed, 1e-12)**3)
    index = int(np.abs(signed).argmax())
    return {"maximum": float(abs(signed[index])), "maximum_t": float(t[index]),
            "p95": float(np.percentile(np.abs(signed), 95)),
            "total_abs_turn": float(np.trapezoid(np.abs(signed)*speed, t)),
            "sign_changes": int(np.count_nonzero(signed[:-1]*signed[1:] < 0))}


def crossings(curve, physical):
    """Strict interior intersections; endpoint touches are not crossings."""
    a, r = curve[:-1], np.diff(curve, axis=0)
    b, s = physical[:-1], np.diff(physical, axis=0)
    cross = lambda x, y: x[..., 0]*y[..., 1]-x[..., 1]*y[..., 0]
    denominator = cross(r[:, None, :], s[None, :, :])
    delta = b[None, :, :]-a[:, None, :]
    safe = np.where(abs(denominator)>1e-12, denominator, 1.0)
    t = cross(delta, s[None, :, :])/safe
    u = cross(delta, r[:, None, :])/safe
    return int(((abs(denominator)>1e-12) & (t>1e-6) & (t<1-1e-6) &
                (u>1e-6) & (u<1-1e-6)).sum())


def profile(controls, physical, count=512):
    controls = np.asarray(controls, dtype=float)
    curve = sample_polyline(cubic(controls, np.linspace(0, 1, 2049)), count)
    reference = sample_polyline(physical, count)
    forward, signed, physical_s = signed_projection(curve, physical)
    backward, _, _ = signed_projection(reference, curve)
    curve_arc, _ = length_data(curve)
    start, end = controls[1]-controls[0], controls[3]-controls[2]
    tangent = np.diff(curve, axis=0)
    return {"forward": distribution(forward), "backward": distribution(backward),
            "bidirectional_max": float(max(forward.max(), backward.max())),
            "max_forward_physical_s": float(physical_s[forward.argmax()]),
            "max_backward_reference_s": float(backward.argmax()/count),
            "absolute_area_proxy": float(np.trapezoid(abs(signed), curve_arc)),
            "signed_area_proxy": float(np.trapezoid(signed, curve_arc)),
            "side_max": float(signed.max()), "side_min": float(signed.min()),
            "crossings": crossings(curve, physical),
            "handle_lengths": [float(np.linalg.norm(v)) for v in (start, end)],
            "handle_angles_deg": [float(np.degrees(np.arctan2(v[1], v[0])))
                                  for v in (start, end)],
            "endpoint_tangent_angles_deg": [float(np.degrees(np.arctan2(v[1], v[0])))
                                            for v in (tangent[0], tangent[-1])],
            "curvature": curvature(controls)}


def tangent_near_point(controls, physical, point):
    controls = np.asarray(controls, dtype=float)
    point = np.asarray(point, dtype=float)
    t_grid = np.linspace(0, 1, 2049)
    curve = cubic(controls, t_grid)
    index = int(np.linalg.norm(curve-point, axis=1).argmin())
    t = float(t_grid[index])
    p0, p1, p2, p3 = controls
    velocity = (3*(1-t)**2*(p1-p0)+6*(1-t)*t*(p2-p1)+3*t**2*(p3-p2))
    edges = np.diff(physical, axis=0)
    offset = point-physical[:-1]
    fractions = np.clip(np.einsum('ij,ij->i', offset, edges) /
                        np.maximum(np.einsum('ij,ij->i', edges, edges), 1e-30), 0, 1)
    nearest = int(np.linalg.norm(offset-fractions[:, None]*edges, axis=1).argmin())
    reference = edges[nearest]
    curve_angle = float(np.degrees(np.arctan2(velocity[1], velocity[0])))
    reference_angle = float(np.degrees(np.arctan2(reference[1], reference[0])))
    difference = (curve_angle-reference_angle+180)%360-180
    return {'curve_t': t, 'curve_angle_deg': curve_angle,
            'reference_angle_deg': reference_angle,
            'angle_difference_deg': difference,
            'curve_to_point': float(np.linalg.norm(curve[index]-point))}


def contact_profile(controls, physical, polygons, own):
    contacts = [e for e in describe_events(physical, polygons, own) if e['contact_exact']]
    if not contacts:
        return []
    curve = cubic(np.asarray(controls), np.linspace(0, 1, 1025))
    curve_s = signed_projection(curve, physical)[2]
    result = []
    for event in contacts:
        point = physical[event['index']]
        local = curve[abs(curve_s-event['s'])<=0.08]
        if not len(local):
            local = curve
        closest = local[np.linalg.norm(local-point, axis=1).argmin()]
        def window(radius, scale=8):
            margin = radius+2
            size = int(2*margin*scale+1)
            offset = point-margin
            def paint(points):
                image = Image.new('1', (size, size))
                ImageDraw.Draw(image).line(
                    [tuple((sample-offset)*scale) for sample in points],
                    fill=1, width=scale)
                return np.asarray(image, dtype=bool)
            ref = paint(sample_polyline(physical, 1024))
            fit = paint(curve)
            y, x = np.ogrid[:size, :size]
            disk = (x-margin*scale)**2+(y-margin*scale)**2 <= (radius*scale)**2
            return {'lost_px2': float(np.count_nonzero(ref & ~fit & disk)/scale**2),
                    'added_px2': float(np.count_nonzero(fit & ~ref & disk)/scale**2),
                    'overlap_px2': float(np.count_nonzero(fit & ref & disk)/scale**2)}
        result.append({"physical_s": event['s'], "point": point.tolist(),
                       "curve_to_contact": float(np.linalg.norm(closest-point)),
                       "global_curve_to_contact": float(np.linalg.norm(curve-point,
                                                                         axis=1).min()),
                       "curve_to_other": distance_to_other_contours(closest, polygons, own),
                       "local_stroke_windows": {str(radius): window(radius)
                                                for radius in (1, 2, 4)}})
    return result


def run(root, saved, reverse_saved=None):
    catalog, polygons, _ = trace_catalog(root)
    records = {r['id']: r for r in select_records(root, catalog)}
    saved_rows = json.loads(saved.read_text(encoding='utf-8'))['rows']
    rows, details = [], {}
    for saved_row in saved_rows:
        record = records[saved_row['id']]
        physical = geometric_vertices(np.asarray(record['points'], dtype=float))
        initial = (saved_row['attempts'][0]['controls_before'] if saved_row['attempts']
                   else saved_row['final_controls'])
        controls = {'original': record['raw_controls'], 'initial': initial,
                    'final': saved_row['final_controls']}
        metrics = {name: profile(value, physical) for name, value in controls.items()}
        raster = {'original': saved_row['baseline_raster'],
                  'initial': stroke_raster(np.asarray(initial), physical),
                  'final': saved_row['final_raster']}
        arc, _ = length_data(physical)
        own = record.get('contour', -1) if record['family'] != 'seam-resegmented' else -1
        events = describe_events(physical, polygons.get(record['case'], []), own)
        mandatory = set([0, len(physical)-1, *selected_indices(events, 'peaks_contact')])
        mandatory_arcs = [float(arc[index]) for index in sorted(mandatory)]
        accepted = [attempt for attempt in saved_row['attempts'] if attempt['accepted']]
        rows.append({'id': saved_row['id'], 'family': record['family'],
                     'physical_length': float(arc[-1]), 'physical_count': len(physical),
                     'selection_error_original': saved_row['baseline_error'],
                     'selection_error_initial': saved_row['start_error'],
                     'selection_error_final': saved_row['final_error'],
                     'sample_count_initial': saved_row['mandatory'],
                     'sample_count_final': saved_row['count'],
                     'total_abs_turn': float(sum(e['abs_turn'] for e in events)),
                     'contact_count': sum(e['contact_exact'] for e in events),
                     'accepted_points': [
                         {'physical_s': attempt['physical_s'],
                          'source': attempt['source'],
                          'nearest_mandatory_event_px': min(abs(
                              attempt['physical_s']*arc[-1]-position)
                              for position in mandatory_arcs)}
                         for attempt in accepted],
                     'controls': controls, 'metrics': metrics, 'raster': raster,
                     'original_to_initial_raster_delta':
                        raster['initial']['symmetric_area']-raster['original']['symmetric_area'],
                     'initial_to_final_raster_delta':
                        raster['final']['symmetric_area']-raster['initial']['symmetric_area'],
                     'handle_shift': float(np.linalg.norm(
                         np.asarray(controls['original'])[1:3]-
                         np.asarray(controls['final'])[1:3], axis=1).max())})
        if saved_row['id'] not in DETAIL_IDS:
            continue
        steps = []
        for attempt in saved_row['attempts']:
            before = np.asarray(attempt['controls_before'])
            after = np.asarray(attempt['controls_after'])
            steps.append({'accepted': attempt['accepted'], 'source': attempt['source'],
                          'physical_s': attempt['physical_s'],
                          'physical_point': attempt['physical_point'],
                          'count': attempt['count'],
                          'controls_before': before.tolist(), 'controls_after': after.tolist(),
                          'before': profile(before, physical), 'after': profile(after, physical),
                          'raster_before': stroke_raster(before, physical),
                          'raster_after': stroke_raster(after, physical),
                          'contacts_before': contact_profile(before, physical,
                              polygons.get(record['case'], []), own),
                          'contacts_after': contact_profile(after, physical,
                              polygons.get(record['case'], []), own),
                          'tangent_near_point_before': tangent_near_point(
                              before, physical, attempt['physical_point']),
                          'tangent_near_point_after': tangent_near_point(
                              after, physical, attempt['physical_point'])})
        details[saved_row['id']] = {'steps': steps,
            'contacts': {name: contact_profile(value, physical,
                polygons.get(record['case'], []), own) for name, value in controls.items()}}
    counts = Counter()
    for row in rows:
        if row['original_to_initial_raster_delta']>0:
            counts['initial_worse_than_original'] += 1
        if row['initial_to_final_raster_delta']>0:
            counts['adaptive_worse_than_initial'] += 1
        if row['raster']['final']['symmetric_area']>row['raster']['original']['symmetric_area']:
            counts['final_worse_than_original'] += 1
        if (row['selection_error_final']<row['selection_error_original']-0.01 and
                row['raster']['final']['symmetric_area']>row['raster']['original']['symmetric_area']):
            counts['selector_better_raster_worse'] += 1
        if (row['selection_error_final']<row['selection_error_original']-0.01 and
                row['metrics']['final']['forward']['mean']>
                row['metrics']['original']['forward']['mean']+1e-6):
            counts['selector_better_mean_worse'] += 1
    accepted_steps = []
    for detail in details.values():
        for step in detail['steps']:
            if step['accepted']:
                accepted_steps.append(step)
    counts['accepted_steps_detailed'] = len(accepted_steps)
    counts['accepted_steps_raster_worse_detailed'] = sum(
        step['raster_after']['symmetric_area']>step['raster_before']['symmetric_area']
        for step in accepted_steps)
    def ranks(values):
        array = np.asarray(values)
        unique, inverse, frequency = np.unique(array, return_inverse=True,
                                                return_counts=True)
        starts = np.cumsum(frequency)-frequency
        return (starts+(frequency-1)/2)[inverse].astype(float)
    raster_delta = [r['raster']['final']['symmetric_area']-
                    r['raster']['original']['symmetric_area'] for r in rows]
    features = {
        'physical_length': [r['physical_length'] for r in rows],
        'total_abs_turn': [r['total_abs_turn'] for r in rows],
        'contact_count': [r['contact_count'] for r in rows],
        'sample_count_final': [r['sample_count_final'] for r in rows],
        'handle_shift_over_length': [r['handle_shift']/max(r['physical_length'], 1e-9)
                                     for r in rows],
        'forward_mean_delta': [r['metrics']['final']['forward']['mean']-
                               r['metrics']['original']['forward']['mean'] for r in rows],
        'absolute_area_delta': [r['metrics']['final']['absolute_area_proxy']-
                                r['metrics']['original']['absolute_area_proxy'] for r in rows],
    }
    correlations = {name: float(np.corrcoef(ranks(values), ranks(raster_delta))[0, 1])
                    if np.std(ranks(values))>0 and np.std(ranks(raster_delta))>0 else None
                    for name, values in features.items()}
    invariance = None
    if reverse_saved is not None:
        reverse_rows = {row['id']: row for row in
                        json.loads(reverse_saved.read_text(encoding='utf-8'))['rows']}
        sample_mismatches, control_deltas, locus_deltas, mean_deltas = [], [], [], []
        for row in rows:
            source = saved_rows[[r['id'] for r in rows].index(row['id'])]
            reverse = reverse_rows[row['id']]
            normalize = lambda samples: sorted(tuple(round(float(x), 7) for x in point)
                                               for point in samples)
            if normalize(source['final_samples']) != normalize(reverse['final_samples']):
                sample_mismatches.append(row['id'])
            direct = np.asarray(source['final_controls'], dtype=float)
            backward = np.asarray(reverse['final_controls'], dtype=float)[::-1]
            control_deltas.append(float(np.linalg.norm(direct-backward, axis=1).max()))
            locus_deltas.append(curve_locus_distance(direct, backward))
            physical = geometric_vertices(np.asarray(records[row['id']]['points'], dtype=float))
            mean_deltas.append(abs(profile(backward, physical)['forward']['mean']-
                                   row['metrics']['final']['forward']['mean']))
        invariance = {'sample_mismatches': sample_mismatches,
                      'max_control_delta': max(control_deltas),
                      'max_locus_delta': max(locus_deltas),
                      'max_forward_mean_delta': max(mean_deltas)}
    return {'rows': rows, 'details': details, 'counts': dict(counts),
            'exploratory_spearman_vs_raster_delta': correlations,
            'reverse_invariance': invariance,
            'method': 'Saved original/initial/final single-cubic controls; continuous 512-sample bidirectional distances and local 1px 4x stroke raster. No acceptance rule or filled-SVG claim.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('outputs/backend-investigation'))
    parser.add_argument('--saved', type=Path, default=Path(
        'outputs/backend-investigation/splice-vertex-rescue-audit/report.json'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reverse-saved', type=Path, default=Path(
        'outputs/backend-investigation/splice-vertex-rescue-audit/report-reverse.json'))
    args = parser.parse_args()
    report = run(args.root, args.saved, args.reverse_saved)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'records': len(report['rows']), 'details': list(report['details']),
                      'counts': report['counts'],
                      'reverse_invariance': report['reverse_invariance']}, indent=2))
