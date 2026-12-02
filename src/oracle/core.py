"""Shared frozen oracle primitives. Extracted unchanged; see provenance.json.

Numerical/contact constants below belong to the approved implementation, not
new integration heuristics. Historical probes remain read-only evidence.
"""
import json
import math
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
import numpy as np

ORDER = ("normal", "start", "end", "both")
SCALES = (2, 4, 8)
PHASES = ((0.,0.),(.5,0.),(0.,.5),(.5,.5),(.25,.25),(.75,.75),(.25,.75),(.75,.25))
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)

def length_data(points):
    edges = np.diff(points, axis=0)
    lengths = np.linalg.norm(edges, axis=1)
    return np.r_[0.0, np.cumsum(lengths)], lengths


def turn_at(points, i):
    a, b = points[i] - points[i - 1], points[i + 1] - points[i]
    return math.atan2(float(np.linalg.det(np.stack((a, b)))), float(np.dot(a, b)))


def geometric_vertices(points):
    """Remove only numerically collinear inserted samples, not actual bends."""
    kept = [np.asarray(points[0], dtype=float)]
    for i in range(1, len(points) - 1):
        p, q = np.asarray(points[i], dtype=float), np.asarray(points[i + 1], dtype=float)
        a = kept[-1]
        edge = q - a
        fraction = float(np.dot(p - a, edge) / max(np.dot(edge, edge), 1e-30))
        residual = np.linalg.norm(p - (a + np.clip(fraction, 0, 1) * edge))
        if residual > 1e-9:
            kept.append(p)
    kept.append(np.asarray(points[-1], dtype=float))
    return np.asarray(kept)


def distance_to_other_contours(point, contours, own):
    best = float("inf")
    for index, contour in enumerate(contours):
        if index == own or len(contour) < 2:
            continue
        start, end = contour[:-1], contour[1:]
        edge = end - start
        denom = np.einsum("ij,ij->i", edge, edge)
        t = np.clip(np.einsum("ij,ij->i", point - start, edge) /
                    np.maximum(denom, 1e-30), 0, 1)
        closest = start + t[:, None] * edge
        best = min(best, float(np.linalg.norm(closest - point, axis=1).min()))
    return best


def describe_events(points, contours=(), own=-1):
    arc, lengths = length_data(points)
    turns = np.asarray([turn_at(points, i) for i in range(1, len(points)-1)])
    descriptions = []
    for i, turn in enumerate(turns, 1):
        prior = turns[i-2] if i >= 2 else 0.0
        following = turns[i] if i < len(turns) else 0.0
        near = distance_to_other_contours(points[i], contours, own) if contours else float("inf")
        descriptions.append({"index": i, "point": points[i].tolist(),
                             "s": float(arc[i] / arc[-1]) if arc[-1] else 0.0,
                             "turn": float(turn), "abs_turn": abs(float(turn)),
                             "prior_turn": float(prior), "next_turn": float(following),
                             "sign_change": bool(prior * turn < 0 or turn * following < 0),
                             "turn_peak": bool(abs(turn) >= max(abs(prior), abs(following))),
                             "edge_before": float(lengths[i-1]),
                             "edge_after": float(lengths[i]),
                             "edge_ratio": float(max(lengths[i-1], lengths[i]) /
                                                 max(min(lengths[i-1], lengths[i]), 1e-30)),
                             "gap_prev_event": float(lengths[i-1]),
                             "gap_next_event": float(lengths[i]),
                             "other_contour_distance": near if math.isfinite(near) else None,
                             "contact_exact": bool(near <= 1e-6)})
    return descriptions


def trace_groups(path):
    groups = []
    for line in path.read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event["event"] == "fit_polygon":
            groups.append({"fits": [], "polygon": event})
        elif event["event"] == "fit_segment":
            groups[-1]["fits"].append(event)
    return groups


def svg_parts(svg):
    root = ET.fromstring(svg)
    paths = [element for element in root if element.tag.endswith("path")]
    parts = []
    for path_index, path in enumerate(paths):
        for subpath in re.finditer(r"M[^M]*", path.attrib["d"]):
            commands = list(re.finditer(r"C[^CMZ]*", subpath.group()))
            parts.append((path_index, subpath, commands))
    return paths, parts


def values(command):
    return np.asarray([float(x) for x in re.findall(
        r"[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?", command)], dtype=float)


def backend_retract(controls):
    """Diagnostic port of visioncortex 0.8.10 retract_handles; no backend edit."""
    a, b, c, d = np.asarray(controls, dtype=float)
    da, ab, bc = a-d, b-a, c-b
    if min(np.linalg.norm(da), np.linalg.norm(ab), np.linalg.norm(bc)) == 0:
        return np.asarray(controls, dtype=float)
    def angle(u):
        normalized = u/np.linalg.norm(u)
        value = float(np.arccos(np.clip(normalized[0], -1, 1)))
        return -value if np.signbit(normalized[1]) else value
    def turn(u, v):
        first, second = angle(u), angle(v)
        if first > second:
            second += 2*np.pi
        difference = second-first
        return float(difference-2*np.pi if difference > np.pi else difference)
    if np.signbit(turn(da, ab)) == np.signbit(turn(ab, bc)):
        return np.asarray(controls, dtype=float)
    denom = (d[1]-c[1])*(b[0]-a[0])-(d[0]-c[0])*(b[1]-a[1])
    numera = (d[0]-c[0])*(a[1]-c[1])-(d[1]-c[1])*(a[0]-c[0])
    numerb = (b[0]-a[0])*(a[1]-c[1])-(b[1]-a[1])*(a[0]-c[0])
    if abs(denom) < 1e-7:
        if abs(numera) < 1e-7 and abs(numerb) < 1e-7:
            intersection = (a+b)/2
        else:
            return np.asarray(controls, dtype=float)
    else:
        intersection = a+(numera/denom)*(b-a)
    return np.asarray([a, intersection, intersection, d])


def replace_command(svg, paths, part, segment, controls, offset):
    path_index, subpath, commands = part
    command = commands[segment]
    d = paths[path_index].attrib["d"]
    absolute = np.asarray(controls, dtype=float)[1:] + offset
    new = "C" + " ".join(format(float(x), ".17g") for x in absolute.ravel()) + " "
    start = subpath.start() + command.start()
    end = subpath.start() + command.end()
    changed = d[:start] + new + d[end:]
    matches = list(re.finditer(r'<path d="([^"]+)"', svg))
    target = matches[path_index]
    if target[1] != d:
        raise AssertionError("SVG path index mismatch")
    return svg[:target.start(1)] + changed + svg[target.end(1):]


def tangent_choice(original, native, mode):
    result = np.asarray(native).copy()
    if mode in ('start','both'): result[0] = original[0]
    if mode in ('end','both'): result[1] = original[1]
    return result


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


def sampling_svg(source,scale,phase,padding=1):
    """Shift the observation viewport, never the original scene coordinates."""
    scene=ET.fromstring(source)
    width,height=float(scene.get('width')),float(scene.get('height'))
    assert width.is_integer() and height.is_integer()
    assert scene.get('viewBox') in (None,f'0 0 {width:g} {height:g}')
    original_paths=[ET.tostring(p) for p in scene.iter() if p.tag.endswith('path')]
    scene.set('x','0');scene.set('y','0');scene.set('overflow','hidden')
    outer=ET.Element('{'+NS+'}svg',width=f'{width+2*padding/scale:g}',height=f'{height+2*padding/scale:g}',
        viewBox=f'{-(padding+phase[0])/scale:g} {-(padding+phase[1])/scale:g} {width+2*padding/scale:g} {height+2*padding/scale:g}')
    outer.append(scene)
    assert original_paths==[ET.tostring(p) for p in outer.iter() if p.tag.endswith('path')]
    return ET.tostring(outer,encoding='unicode')


def integrate_cells(image,scale,width,height,phase,padding=1):
    """Integrate uniform-cell RGB over the SAME native footprint, including partial cells.

    Native x=0 starts at high-res coordinate padding+phase_x; weighting a
    shifted array with ordinary blocks would translate or blur the scene.
    """
    if scale<1 or int(scale)!=scale or min(phase)<0 or max(phase)>=1:
        raise ValueError('Integral positive scale and phase in [0,1) required')
    if image.shape!=(height*scale+2*padding,width*scale+2*padding,3):
        raise ValueError('Viewport size does not match the registered grid')
    fx,fy=phase
    xstop=padding+width*scale
    columns=image[:,padding:xstop].reshape(len(image),width,scale,3).sum(axis=2,dtype=np.float64)
    if fx:
        columns+=fx*(image[:,padding+scale:xstop+scale:scale].astype(np.float64)
                     -image[:,padding:xstop:scale].astype(np.float64))
    columns/=scale
    ystop=padding+height*scale
    result=columns[padding:ystop].reshape(height,scale,width,3).sum(axis=1,dtype=np.float64)
    if fy:result+=fy*(columns[padding+scale:ystop+scale:scale]-columns[padding:ystop:scale])
    return result/scale


def distribution(values):
    a=np.asarray(values,dtype=np.float64)
    return {'count':len(a),'min':float(a.min()),'max':float(a.max()),
            'mean':float(a.mean()),'sd_population':float(a.std(ddof=0)),
            'observed_range':float(np.ptp(a))}


def comparisons(realizations,names):
    """No score is combined: describe matched and unmatched order separately."""
    distributions={n:distribution([r['scores'][n] for r in realizations]) for n in names}
    pairs={}
    for n in names:
        pairs[n]={}
        for other in names:
            if other==n:continue
            gaps=[r['scores'][other]-r['scores'][n] for r in realizations]
            pairs[n][other]={'paired_other_minus_candidate':distribution(gaps),
                'absolute_interval_separation':distributions[other]['min']-distributions[n]['max'],
                'strictly_better_in_every_matched_realization':min(gaps)>0,
                'exact_ties':sum(g==0 for g in gaps),
                'opposite_preference_count':sum(g<0 for g in gaps)}
    absolute=[n for n in names if len(names)>1 and all(v['absolute_interval_separation']>0 for v in pairs[n].values())]
    paired=[n for n in names if len(names)>1 and all(v['strictly_better_in_every_matched_realization'] for v in pairs[n].values())]
    return {'distributions':distributions,'pairwise':pairs,
        'absolute_separated_candidate':absolute[0] if absolute else None,
        'paired_dominant_candidate':paired[0] if paired else None,
        'unique_realization_winners':sorted({r['ranking']['winner'] for r in realizations})}


def mse(a,b):
    if a.shape!=b.shape: raise ValueError('Unaligned comparison')
    total=0.
    for i in range(0,len(a),64):
        d=a[i:i+64].astype(np.float64)-b[i:i+64].astype(np.float64)
        total+=float(np.sum(d*d))
    return total/a.size


def rankings(scores):
    order=sorted(scores,key=lambda n:(scores[n],ORDER.index(n)))
    return {'ranking':order,'winner':order[0],
            'tied_winners':[n for n in order if scores[n]==scores[order[0]]],
            'margin_rgb2':scores[order[1]]-scores[order[0]] if len(order)>1 else None,
            'scores':scores}


def integrate_bands(image,scale,width,height,phase,padding=1,native_rows=64):
    if scale<1 or int(scale)!=scale or min(phase)<0 or max(phase)>=1 or native_rows<1:
        raise ValueError('Integral positive scale, rows, and phase in [0,1) required')
    if image.shape!=(height*scale+2*padding,width*scale+2*padding,3):
        raise ValueError('Viewport size does not match the registered grid')
    fx,fy=phase;xstop=padding+width*scale
    output=np.empty((height,width,3),dtype=np.float64)
    for y0 in range(0,height,native_rows):
        count=min(native_rows,height-y0);top=padding+y0*scale
        rows=image[top:top+count*scale+int(fy!=0)]
        columns=rows[:,padding:xstop].reshape(len(rows),width,scale,3).sum(axis=2,dtype=np.float64)
        if fx:
            columns+=fx*(rows[:,padding+scale:xstop+scale:scale].astype(np.float64)-rows[:,padding:xstop:scale].astype(np.float64))
        columns/=scale
        integrated=columns[:count*scale].reshape(count,scale,width,3).sum(axis=1,dtype=np.float64)
        if fy:integrated+=fy*(columns[scale:count*scale+1:scale]-columns[:count*scale:scale])
        output[y0:y0+count]=integrated/scale
    return output


