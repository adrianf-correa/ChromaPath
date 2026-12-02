"""Contextual single-contour mask surrogate for saved subarc fits.

Other subarcs remain smoothed polylines, not their SVG Beziers. This can show
local area, spacing and connectivity but cannot validate final SVG topology.
"""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_event_budget_audit import select_records, trace_catalog
from tools.splice_resampling_audit import cubic, distances_to_polyline, length_data


IDS = ("thin-neck-192-phase0.5:c1:s16", "inclined-neck-192-phase0.5:c1:s25",
       "triple-junction-384-phase0:c3:s10", "Mickey_Mouse:c8:s63",
       "small-regions-clean:c1:s55")


def fit_paths(root, record):
    path = (root/'junction-representation-decisions-forward-zero'/record['family']/
            record['case']/'curvature-back.jsonl')
    with path.open(encoding='utf-8') as stream:
        paths = [np.asarray(item['points'], dtype=float)
                 for line in stream if (item := json.loads(line)).get('event') == 'fit_path']
    return paths


def locate(path, subarc):
    if len(path)>1 and np.array_equal(path[0], path[-1]):
        path = path[:-1]
    for start in range(len(path)):
        if all(np.allclose(path[(start+j)%len(path)], point, rtol=0, atol=1e-7)
               for j, point in enumerate(subarc)):
            return path, start
    raise ValueError('subarc is not contiguous in saved fit_path')


def contextual_path(path, start, subarc_length, controls=None):
    rotated = np.concatenate((path[start:], path[:start]))
    if controls is None:
        return rotated
    curve = cubic(np.asarray(controls), np.linspace(0, 1, 2049))
    return np.vstack((curve[:-1], rotated[subarc_length-1:]))


def mask_for(path, low, shape, scale):
    mask = np.zeros(shape, np.uint8)
    contour = np.rint((path-low)*scale).astype(np.int32).reshape(-1, 1, 2)
    cv2.fillPoly(mask, [contour], 1)
    return mask


def topology(mask):
    count, _ = cv2.connectedComponents(mask, connectivity=8)
    _, hierarchy = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    holes = 0
    if hierarchy is not None:
        parents = hierarchy[0, :, 3]
        holes = int(np.count_nonzero(parents>=0))
    return {'components': count-1, 'holes': holes, 'area_pixels': int(mask.sum())}


def opposite_spacing(curve, remainder):
    # Interior 20-80% avoids the adjacent edges at the two subarc endpoints.
    samples = cubic(np.asarray(curve), np.linspace(0.2, 0.8, 129))
    distances, _ = distances_to_polyline(samples, remainder)
    return {'minimum': float(distances.min()), 'median': float(np.median(distances)),
            'maximum': float(distances.max())}


def longest_edge_pair_width(path, masks, low, scale):
    """Diagnostic only: width at midpoint between the two longest path edges."""
    closed = np.vstack((path, path[0]))
    edges = np.diff(closed, axis=0)
    lengths = np.linalg.norm(edges, axis=1)
    if len(lengths)<2:
        return None
    indices = np.argsort(lengths)[-2:]
    a, b = (closed[i]+closed[i+1] for i in indices)
    center = (a+b)/4
    angle_cos = float(np.dot(edges[indices[0]], edges[indices[1]]) /
                      max(lengths[indices[0]]*lengths[indices[1]], 1e-30))
    pixel = np.rint((center-low)*scale).astype(int)
    widths = {}
    for name, mask in masks.items():
        if 0<=pixel[1]<mask.shape[0] and 0<=pixel[0]<mask.shape[1]:
            distance = cv2.distanceTransform(mask, cv2.DIST_L2,
                                             cv2.DIST_MASK_PRECISE)
            widths[name] = float(2*distance[pixel[1], pixel[0]]/scale)
        else:
            widths[name] = None
    return {'edge_indices': indices.tolist(), 'edge_lengths': lengths[indices].tolist(),
            'parallel_cosine': angle_cos, 'center': center.tolist(),
            'width_proxy_px': widths}


def midpoint_column_runs(path, masks, low, scale):
    """Filled vertical intervals halfway across the contour's x extent."""
    x = float((path[:, 0].min()+path[:, 0].max())/2)
    column = int(round((x-low[0])*scale))
    result = {'physical_x': x, 'runs': {}}
    for name, mask in masks.items():
        indices = np.flatnonzero(mask[:, column])
        groups = np.split(indices, np.flatnonzero(np.diff(indices)>1)+1)
        result['runs'][name] = [
            {'y0': float(low[1]+group[0]/scale),
             'y1': float(low[1]+group[-1]/scale),
             'width_px': float(len(group)/scale)}
            for group in groups if len(group)]
    return result


def run(root, saved, output, scale):
    catalog, _, _ = trace_catalog(root)
    records = {r['id']: r for r in select_records(root, catalog)}
    saved_rows = {r['id']: r for r in json.loads(saved.read_text(encoding='utf-8'))['rows']}
    rows = []
    for case_id in IDS:
        record = records[case_id]
        row = saved_rows[case_id]
        path, start = locate(fit_paths(root, record)[record['contour']],
                             np.asarray(record['points'], dtype=float))
        original_subarc = np.asarray(record['points'], dtype=float)
        initial = row['attempts'][0]['controls_before'] if row['attempts'] else row['final_controls']
        controls = {'original': record['raw_controls'], 'initial': initial,
                    'final': row['final_controls']}
        rotated = contextual_path(path, start, len(original_subarc))
        shapes = {'reference_polyline': rotated}
        shapes.update({name: contextual_path(path, start, len(original_subarc), value)
                       for name, value in controls.items()})
        all_points = np.vstack(list(shapes.values()))
        low = all_points.min(axis=0)-3
        high = all_points.max(axis=0)+3
        size = np.ceil((high-low)*scale).astype(int)+1
        if np.prod(size)>25_000_000:
            raise ValueError((case_id, size))
        canvas = (int(size[1]), int(size[0]))
        masks = {name: mask_for(points, low, canvas, scale)
                 for name, points in shapes.items()}
        reference = masks['reference_polyline'].astype(bool)
        compare = {}
        # The complement of the replaced arc, including the endpoint, is a
        # reference for opposing-boundary spacing, not an SVG path.
        remainder = rotated[len(original_subarc)-1:]
        if len(remainder)<2:
            remainder = rotated
        for name, value in controls.items():
            measured = masks[name].astype(bool)
            compare[name] = {'lost_px2': float(np.count_nonzero(reference & ~measured)/scale**2),
                             'added_px2': float(np.count_nonzero(measured & ~reference)/scale**2),
                             'topology': topology(masks[name]),
                             'opposite_spacing': opposite_spacing(value, remainder)}
        union = np.any([masks[name].astype(bool) for name in shapes], axis=0)
        roi = union.astype(np.uint8)
        lost = reference & ~masks['final'].astype(bool)
        added = masks['final'].astype(bool) & ~reference
        picture = np.repeat((roi*230)[:, :, None], 3, axis=2)
        picture[lost] = (0, 120, 245)
        picture[added] = (245, 55, 50)
        image_path = output/(case_id.replace(':','_').replace(' ','_')+'.png')
        Image.fromarray(picture).save(image_path)
        rows.append({'id': case_id, 'canvas': list(canvas),
                     'reference_topology': topology(masks['reference_polyline']),
                     'variants': compare,
                     'longest_edge_pair': longest_edge_pair_width(path, masks, low, scale),
                     'midpoint_column': midpoint_column_runs(path, masks, low, scale),
                     'view': str(image_path)})
    return {'scale': scale, 'rows': rows,
            'method': 'Single smoothed fit_path polygon; replace only one subarc with raw/initial/final cubic, leaving other segments as straight polyline. Filled mask is contextual surrogate, not final SVG or vector ground truth.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('outputs/backend-investigation'))
    parser.add_argument('--saved', type=Path, default=Path(
        'outputs/backend-investigation/splice-vertex-rescue-audit/report.json'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--scale', type=int, default=4)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    report = run(args.root, args.saved, args.output, args.scale)
    (args.output/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'cases': [r['id'] for r in report['rows']]}, indent=2))
