"""Move a saved adaptive fit sample within its original physical arc interval."""
import argparse
import json
from pathlib import Path

import numpy as np

from tools.splice_canonical_sampling_audit import geometric_vertices
from tools.splice_event_budget_audit import describe_events, select_records, trace_catalog
from tools.splice_joint_event_audit import points_at_arc, selected_indices, stroke_raster
from tools.splice_metric_divergence_audit import profile
from tools.splice_resampling_audit import length_data, metric, refit_all, variants


# Diagnostic counterexamples, not IDs consulted by a runtime decision.
CASES = (
    ("seam-192-phase0.5:candidate:s0", 0),
    ("triple-junction-384-phase0:c3:s10", 1),
    ("inclined-neck-192-phase0.5:c1:s25", 0),
    ("Mickey_Mouse:c8:s63", 4),
    ("small-regions-clean:c1:s55", 0),
    ("small-regions-clean:c1:s55", 1),
    ("curved-stroke-192-phase0:c4:s6", 0),
)
FRACTIONS = (0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 0.9)


def locate_interval(positions, point):
    index = int(np.searchsorted(positions, point))
    if not 0 < index < len(positions):
        raise ValueError((positions, point))
    return positions[index-1], positions[index]


def jobs_for_case(record, row, polygons, step):
    physical = geometric_vertices(np.asarray(record['points'], dtype=float))
    arc, _ = length_data(physical)
    own = record.get('contour', -1) if record['family'] != 'seam-resegmented' else -1
    events = describe_events(physical, polygons, own)
    mandatory = sorted(set([0, len(physical)-1,
                            *selected_indices(events, 'peaks_contact')]))
    positions = sorted(float(arc[i]) for i in mandatory)
    for previous in row['attempts'][:step]:
        if previous['accepted']:
            positions.append(float(previous['physical_s']*arc[-1]))
            positions.sort()
    attempt = row['attempts'][step]
    point = float(attempt['physical_s']*arc[-1])
    left, right = locate_interval(positions, point)
    proposals = {f'f{fraction:g}': left+fraction*(right-left)
                 for fraction in FRACTIONS}
    proposals['recorded'] = point
    jobs = {name: points_at_arc(physical, sorted([*positions, value]))
            for name, value in proposals.items()}
    expected = points_at_arc(physical, positions)
    for name, (variant, exact) in variants(physical).items():
        if exact:
            np.testing.assert_allclose(geometric_vertices(variant), physical,
                                       rtol=0, atol=1e-9, err_msg=name)
    return physical, expected, jobs, proposals, (left, right)


def run(root, saved, probe):
    catalog, contours, _ = trace_catalog(root)
    records = {record['id']: record for record in select_records(root, catalog)}
    saved_rows = {row['id']: row for row in
                  json.loads(saved.read_text(encoding='utf-8'))['rows']}
    jobs, metadata, before_jobs = {}, {}, {}
    for case_id, step in CASES:
        if case_id not in saved_rows or step >= len(saved_rows[case_id]['attempts']):
            continue
        record = records[case_id]
        physical, before, proposals, positions, interval = jobs_for_case(
            record, saved_rows[case_id], contours.get(record['case'], []), step)
        label = f'{case_id}::step{step+1}'
        before_jobs[label] = before
        metadata[label] = (physical, positions, interval, saved_rows[case_id]['attempts'][step])
        for key, value in proposals.items():
            jobs[f'{label}::{key}'] = value
    fitted = refit_all(probe, {**before_jobs, **jobs})
    backward = refit_all(probe, {name: points[::-1].copy()
                                 for name, points in jobs.items()})
    rows = []
    for label, (physical, positions, interval, attempt) in metadata.items():
        baseline = fitted[label]['controls']
        baseline_raster = stroke_raster(baseline, physical)
        alternatives = []
        for name, position in positions.items():
            key = f'{label}::{name}'
            controls = fitted[key]['controls']
            reverse_controls = backward[key]['controls'][::-1]
            alternatives.append({'name': name, 'physical_s': position/length_data(physical)[0][-1],
                'point': points_at_arc(physical, [position])[0].tolist(),
                'selection_error': metric(controls, physical)['bidirectional_max'],
                'continuous': profile(controls, physical),
                'raster4': stroke_raster(controls, physical),
                'raster8': stroke_raster(controls, physical, scale=8),
                'controls': controls.tolist(), 'returned_curves': fitted[key]['returned_curves'],
                'reverse_control_delta': float(np.linalg.norm(
                    controls-reverse_controls, axis=1).max())})
        rows.append({'id': label, 'interval': list(interval),
                     'recorded_point': attempt['physical_point'],
                     'recorded_accepted': attempt['accepted'],
                     'before': {'selection_error': metric(baseline, physical)['bidirectional_max'],
                                'continuous': profile(baseline, physical),
                                'raster4': baseline_raster,
                                'raster8': stroke_raster(baseline, physical, scale=8),
                                'controls': baseline.tolist()},
                     'alternatives': alternatives})
    return {'rows': rows, 'method': 'Same mandatory/preexisting samples; move exactly one candidate within its original physical interval. Raw flo_curves; 4x/8x local stroke, continuous fit, no new acceptance rule.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('outputs/backend-investigation'))
    parser.add_argument('--saved', type=Path, default=Path(
        'outputs/backend-investigation/splice-vertex-rescue-audit/report.json'))
    parser.add_argument('--probe', type=Path, default=Path(
        'outputs/backend-investigation/target-fit-sampling/debug/chromapath-fit-sampling-probe.exe'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = run(args.root, args.saved, args.probe)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'cases': [row['id'] for row in report['rows']]}, indent=2))
