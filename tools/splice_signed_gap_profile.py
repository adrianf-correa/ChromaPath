"""Signed physical-gap profiles from saved ablations; diagnostic only."""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import cv2
import numpy as np
from PIL import Image

from tools.geometry_fixtures import PALETTE
from tools.geometry_metrics import palette_labels
from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_event_budget_audit import select_records, trace_catalog
from tools.splice_resampling_audit import cubic, length_data

CASES = ("thin-neck-96-phase0.5:c1:s17", "thin-neck-192-phase0.5:c1:s16",
         "thin-neck-384-phase0:c1:s20", "thin-neck-384-phase0.5:c1:s28",
         "seam-384-phase0:c3:s9", "curved-stroke-96-phase0:c1:s6",
         "curved-stroke-192-phase0.5:c3:s6", "arcs-192-phase0.5:c1:s13",
         "arcs-384-phase0.5:c4:s10")
STATES = ("original", "initial", "arc-25", "arc-50", "arc-75")


def physical_profile(points, gap, count=201):
    arc, _ = length_data(points)
    start, end = (arc[i] for i in gap)
    s = np.linspace(0, 1, count)
    def interpolate(distance):
        return np.column_stack([np.interp(distance, arc, points[:, k]) for k in (0, 1)])
    distances = start+s*(end-start)
    p = interpolate(distances)
    epsilon = (end-start)/(8*count)
    tangent = interpolate(np.minimum(end, distances+epsilon))-interpolate(np.maximum(start, distances-epsilon))
    tangent /= np.maximum(np.linalg.norm(tangent, axis=1)[:, None], 1e-30)
    return s, p, tangent, float(end-start)


def project_cubic(controls, points):
    curve = cubic(np.asarray(controls), np.linspace(0, 1, 8193))
    edges = np.diff(curve, axis=0)
    denominator = np.maximum(np.sum(edges**2, axis=1), 1e-30)
    result = []
    for block in np.array_split(points, max(1, (len(points)+31)//32)):
        offset = block[:, None]-curve[None, :-1]
        fraction = np.clip(np.einsum('ijk,jk->ij', offset, edges)/denominator, 0, 1)
        projection = curve[None, :-1]+fraction[:, :, None]*edges
        choice = np.argmin(np.sum((projection-block[:, None])**2, axis=2), axis=1)
        result.append(projection[np.arange(len(block)), choice])
    return np.vstack(result)


def grid_at(grid, world, box, scale):
    xy = (world-np.asarray(box[:2]))*scale-0.5
    return cv2.remap(np.asarray(grid, dtype=np.float32), xy[:, 0].astype(np.float32)[None],
                     xy[:, 1].astype(np.float32)[None], cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REPLICATE)[0].astype(float)


def outward(tangent, boundary, mask, box, scale):
    left = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    trials = []
    for radius in (0.25, 0.5, 0.75, 1, 1.5):
        plus = grid_at(mask, boundary+radius*left, box, scale)
        minus = grid_at(mask, boundary-radius*left, box, scale)
        trials.append((float(np.mean(plus-minus)), radius))
    evidence, radius = max(trials, key=lambda x: abs(x[0]))
    if abs(evidence) < 0.01:
        raise ValueError(f'ambiguous fill side: {trials}')
    return (-left if evidence > 0 else left), {'fill_difference': evidence, 'probe_px': radius}


def stats(profile, length):
    p = np.asarray(profile)
    s = np.linspace(0, 1, len(p))
    # Widths integrate sign linearly between samples; no selection threshold.
    positive = negative = 0.0
    for a, b, x, y in zip(p[:-1], p[1:], s[:-1], s[1:]):
        if a*b < 0:
            split = x+(y-x)*abs(a)/(abs(a)+abs(b))
            positive += (split-x if a > 0 else y-split)
            negative += (split-x if a < 0 else y-split)
        else:
            positive += y-x if a > 0 or b > 0 else 0
            negative += y-x if a < 0 or b < 0 else 0
    return {'mean_px': float(np.trapezoid(p, s)), 'abs_mean_px': float(np.trapezoid(abs(p), s)),
            'rms_px': float(np.sqrt(np.trapezoid(p*p, s))),
            'signed_integral_px2': float(np.trapezoid(p, s)*length),
            'absolute_integral_px2': float(np.trapezoid(abs(p), s)*length),
            'max_out_px': float(p.max()), 'max_out_s': float(s[np.argmax(p)]),
            'max_in_px': float(p.min()), 'max_in_s': float(s[np.argmin(p)]),
            'out_width_px': float(positive*length), 'in_width_px': float(negative*length)}


def cumulative(profile, length):
    values = np.asarray(profile)
    step = length/(len(values)-1)
    return np.r_[0., np.cumsum((values[:-1]+values[1:])*step/2)].tolist()


def locate(root, identifier):
    for folder in ('splice-gap-position-pairs-8x-final', 'splice-gap-curved-negative-8x'):
        base = root/folder
        report = json.loads((base/'report.json').read_text(encoding='utf-8'))
        for case in report['cases']:
            if case['id'] == identifier:
                return case, base/identifier.replace(':', '_').replace(' ', '_')
    raise KeyError(identifier)


def reference_primitives(reference_svg):
    """Read the controlled SVG's circle, ellipse and cubic boundary primitives."""
    root = ET.fromstring(reference_svg.read_text(encoding='utf-8'))
    box = [float(x) for x in root.attrib['viewBox'].split()]
    scale = np.asarray([float(root.attrib['width'])/box[2],
                        float(root.attrib['height'])/box[3]])
    primitives = []
    def visit(element, translation):
        match = re.fullmatch(r'translate\(([-+\d.eE]+)[ ,]+([-+\d.eE]+)\)',
                             element.attrib.get('transform', ''))
        if match:
            translation = translation+np.asarray([float(match[1]), float(match[2])])
        tag = element.tag.split('}')[-1]
        def xy(x, y):
            return (np.asarray([float(x), float(y)])+translation-np.asarray(box[:2]))*scale
        if tag == 'circle':
            center = xy(element.attrib['cx'], element.attrib['cy'])
            primitives.append(('circle', center, float(element.attrib['r'])*scale[0]))
        elif tag == 'ellipse':
            center = xy(element.attrib['cx'], element.attrib['cy'])
            radii = np.asarray([float(element.attrib['rx']), float(element.attrib['ry'])])*scale
            width = float(element.attrib.get('stroke-width', 0))*scale[0]
            theta = np.linspace(0, 2*np.pi, 16385)
            poly = center+np.column_stack((radii[0]*np.cos(theta), radii[1]*np.sin(theta)))
            primitives.append(('ellipse-stroke', poly, width/2))
        elif tag == 'path' and 'C' in element.attrib.get('d', ''):
            before, after = element.attrib['d'].split('C', 1)
            start = [float(x) for x in re.findall(r'[-+]?\d+(?:\.\d+)?', before)]
            coords = [float(x) for x in re.findall(r'[-+]?\d+(?:\.\d+)?', after)]
            if len(start) >= 2 and len(coords) >= 6:
                controls = np.asarray([xy(*start[:2]), xy(*coords[0:2]),
                                       xy(*coords[2:4]), xy(*coords[4:6])])
                primitives.append(('cubic', cubic(controls, np.linspace(0, 1, 16385)), 0))
        for child in element:
            visit(child, translation)
    visit(root, np.zeros(2))
    return primitives


def primitive_distance(primitive, world):
    kind, geometry, width = primitive
    if kind == 'circle':
        return abs(np.linalg.norm(world-geometry, axis=1)-width)
    # Dense vector reference sampling, independent of the SVG raster grid.
    distances = []
    for block in np.array_split(world, max(1, (len(world)+31)//32)):
        best = np.full(len(block), np.inf)
        for piece in np.array_split(geometry, max(1, (len(geometry)+2047)//2048)):
            best = np.minimum(best, np.min(np.linalg.norm(block[:, None]-piece[None], axis=2), axis=1))
        distances.extend(best.tolist())
    return abs(np.asarray(distances)-width)


def vector_reference_profile(primitive, world, raster_signed, target):
    kind, geometry, width = primitive
    if kind == 'circle':
        radius_difference = np.linalg.norm(world-geometry, axis=1)-width
        orientation = np.sign(np.nanmedian(np.where(abs(raster_signed) > 0.125,
                                                  raster_signed*radius_difference, np.nan)))
        if not np.isfinite(orientation) or orientation == 0:
            orientation = np.sign(np.mean(raster_signed*radius_difference))
        return orientation*radius_difference
    if kind == 'ellipse-stroke':
        centerline = primitive_distance((kind, geometry, 0), world)
        signed = centerline-width
        return -signed if target == 0 else signed
    magnitude = primitive_distance(primitive, world)
    return np.sign(raster_signed)*magnitude


def analyze(root, identifier, records):
    case, folder = locate(root, identifier)
    points = geometric_vertices(np.asarray(records[identifier]['points'], dtype=float))
    s, physical, tangent, length = physical_profile(points, case['gap'])
    rows = {row['state']: row for row in case['rows']}
    offset = np.asarray(case['offset'])+np.asarray(case['translation'])
    original = project_cubic(rows['original']['emitted_controls'], physical)+offset
    mask = (np.asarray(Image.open(folder/'original-path.png').convert('L')) < 128).astype(np.float32)
    normal, side = outward(tangent, original, mask, case['box'], 8)
    reversed_normal, _ = outward(-tangent, original, mask, case['box'], 8)
    side['reversal_max_normal_delta'] = float(np.max(abs(normal-reversed_normal)))
    image = np.asarray(Image.open(folder/'reference-full.png').convert('RGB'))
    x, y, w, h = case['box']
    image = image[y*8:(y+h)*8, x*8:(x+w)*8]
    inside = (palette_labels(image, PALETTE) == case['target_palette_index']).astype(np.uint8)
    if not inside.any() or inside.all():
        raise ValueError('reference has no boundary in crop')
    field = (cv2.distanceTransform(1-inside, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)-
             cv2.distanceTransform(inside, cv2.DIST_L2, cv2.DIST_MASK_PRECISE))/8
    reference_svg = root/case['family']/case['case']/'reference.svg'
    primitives = reference_primitives(reference_svg)
    candidate_errors = [float(np.median(primitive_distance(primitive, original)))
                        for primitive in primitives]
    choice = int(np.argmin(candidate_errors))
    primitive = primitives[choice]
    states = {}
    for name in STATES:
        if name not in rows:
            continue
        row = rows[name]
        curve = project_cubic(row['emitted_controls'], physical)+offset
        profile = np.sum((curve-physical-offset)*normal, axis=1)
        reference = grid_at(field, curve, case['box'], 8)
        vector_reference = vector_reference_profile(primitive, curve, reference,
                                                    case['target_palette_index'])
        shift = np.sum((curve-original)*normal, axis=1)
        states[name] = {'position': row.get('position'), 'polyline_px': profile.tolist(),
                        'reference_px': reference.tolist(), 'shift_from_original_px': shift.tolist(),
                        'vector_reference_px': vector_reference.tolist(),
                        'polyline_absolute_px': abs(profile).tolist(),
                        'polyline_cumulative_signed_px2': cumulative(profile, length),
                        'polyline_cumulative_absolute_px2': cumulative(abs(profile), length),
                        'reference_absolute_px': abs(reference).tolist(),
                        'reference_cumulative_signed_px2': cumulative(reference, length),
                        'reference_cumulative_absolute_px2': cumulative(abs(reference), length),
                        'vector_reference_absolute_px': abs(vector_reference).tolist(),
                        'vector_reference_cumulative_signed_px2': cumulative(vector_reference, length),
                        'vector_reference_cumulative_absolute_px2': cumulative(abs(vector_reference), length),
                        'polyline_stats': stats(profile, length), 'reference_stats': stats(reference, length),
                        'vector_reference_stats': stats(vector_reference, length),
                        'vector_raster_max_delta_px': float(np.max(abs(vector_reference-reference))),
                        'shift_stats': stats(shift, length),
                        'wrong_color_px2': row.get('reference_wrong_color_px2'),
                        'missing_px2': row.get('reference_target_missing_px2'),
                        'extra_px2': row.get('reference_target_extra_px2'),
                        'hidden_path_change_px2': row.get('path_difference_hidden_px2'),
                        'exposed_path_change_px2': row.get('path_difference_exposed_px2')}
    invariant_names = {'thin-neck-192-phase0.5:c1:s16': 'thin-neck',
                       'seam-384-phase0:c3:s9': 'seam',
                       'curved-stroke-192-phase0.5:c3:s6': 'curved',
                       'arcs-384-phase0.5:c4:s10': 'arcs'}
    representations = []
    if identifier in invariant_names:
        saved = json.loads((root/'splice-gap-invariance'/
                            (invariant_names[identifier]+'-report.json')).read_text())
        for representation in saved['rows']:
            if representation['result'] != 'matched':
                raise AssertionError(representation)
            vertices = np.asarray(representation['physical_interval_vertices'])
            _, other_world, other_tangent, _ = physical_profile(vertices,
                                                                  (0, len(vertices)-1))
            reversed_order = np.linalg.norm(other_world[0]-(physical[-1]+offset)) < 1e-6
            if reversed_order:
                other_world = other_world[::-1]
                other_tangent = other_tangent[::-1]
            other_normal, _ = outward(other_tangent, original, mask, case['box'], 8)
            representations.append({'name': representation['representation'],
                                    'reversed_physical_order': bool(reversed_order),
                                    'max_physical_delta_px': float(np.max(np.linalg.norm(
                                        other_world-(physical+offset), axis=1))),
                                    'max_outward_normal_delta': float(np.max(abs(other_normal-normal)))})
    return {'id': identifier, 'gap_length_px': length, 's': s.tolist(), 'side': side,
            'states': states, 'box': case['box'], 'representations': representations,
            'vector_reference_primitive': {'kind': primitive[0], 'index': choice,
                                           'original_median_boundary_distance_px': candidate_errors[choice],
                                           'other_median_distances_px': candidate_errors}}


def run(root, identifiers=CASES):
    catalog, _, _ = trace_catalog(root)
    records = {row['id']: row for row in select_records(root, catalog)}
    return {'method': 'Cubic-to-polyline projection at 8192 intervals; positive outward via target path fill, invariant to traversal reversal. Reference signed distance uses SVG circles/ellipses/cubic geometry sampled at 16384 intervals, cross-checked with SVG 8x raster signed distance field. Full 201-sample profiles over physical gap, no selector.',
            'cases': [analyze(root, name, records) for name in identifiers]}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('outputs/backend-investigation'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = run(args.root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    for case in report['cases']:
        print(case['id'], {k: round(v['reference_stats']['mean_px'], 3) for k, v in case['states'].items()})
