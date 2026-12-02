"""Re-render three saved subarcs in their original experimental SVG painter context.

Diagnostic only: replaces one existing cubic command per state, without
reselecting events or changing any backend/source code.
"""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import cv2
import numpy as np
from PIL import Image

from tools.geometry_experiment import render
from tools.splice_resampling_audit import cubic


CASES = (
    ("seam", "seam-splice-quality-core/seam-192-phase0.5/max-turn/trace",
     "seam-192-phase0.5:candidate:s0", 2, 0),
    ("triple", "junction-representation-decisions-forward-zero/"
     "junction-tip-counterexamples/triple-junction-384-phase0/curvature-back",
     "triple-junction-384-phase0:c3:s10", 3, 10),
    ("real", "junction-representation-decisions-forward-zero/"
     "junction-tip-regressions/small-regions-clean/curvature-back",
     "small-regions-clean:c1:s55", 1, 55),
)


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


def path_translation(path):
    match = re.fullmatch(r"translate\(([-+\d.eE]+),([-+\d.eE]+)\)",
                         path.attrib.get("transform", "translate(0,0)"))
    if match is None:
        raise AssertionError("unexpected path transform")
    return np.asarray([float(match[1]), float(match[2])])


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


def crop_svg(svg, box):
    x, y, w, h = box
    view = f'width="{w}" height="{h}" viewBox="{x} {y} {w} {h}"'
    return re.sub(r'width="[^"]+" height="[^"]+"', view, svg, count=1)


def only_path(svg, index):
    matches = list(re.finditer(r"<path [^>]+/>", svg))
    for i in reversed(range(len(matches))):
        match = matches[i]
        if i != index:
            svg = svg[:match.start()] + svg[match.end():]
        else:
            item = match.group()
            item = re.sub(r'fill="[^"]+"', 'fill="#000000"', item)
            svg = svg[:match.start()] + item + svg[match.end():]
    return svg


def binary(path):
    rgb = np.asarray(Image.open(path).convert("RGB"))
    return np.all(rgb < 128, axis=2)


def components_holes(mask):
    count, _ = cv2.connectedComponents(mask.astype(np.uint8), connectivity=8)
    contours, hierarchy = cv2.findContours(mask.astype(np.uint8), cv2.RETR_TREE,
                                           cv2.CHAIN_APPROX_SIMPLE)
    return {"components": int(count-1), "holes": int(np.sum(hierarchy[0, :, 3] >= 0))
            if hierarchy is not None else 0}


def max_boundary_distance(a, b, scale):
    edge_a = cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_GRADIENT,
                              np.ones((3, 3), np.uint8)) > 0
    edge_b = cv2.morphologyEx(b.astype(np.uint8), cv2.MORPH_GRADIENT,
                              np.ones((3, 3), np.uint8)) > 0
    if not edge_a.any() or not edge_b.any():
        return None
    da = cv2.distanceTransform((~edge_a).astype(np.uint8), cv2.DIST_L2,
                               cv2.DIST_MASK_PRECISE)
    db = cv2.distanceTransform((~edge_b).astype(np.uint8), cv2.DIST_L2,
                               cv2.DIST_MASK_PRECISE)
    return float(max(da[edge_b].max(), db[edge_a].max())/scale)


def run(root, output, node, scale, only=None):
    saved = {row["id"]: row for row in json.loads(
        (root/"splice-vertex-rescue-audit/report.json").read_text(encoding="utf-8"))["rows"]}
    output.mkdir(parents=True, exist_ok=False)
    rows = []
    for name, relative, identifier, group_index, segment_index in CASES:
        if only is not None and name != only:
            continue
        stem = root/relative
        source = stem.with_suffix(".svg").read_text(encoding="utf-8")
        groups = trace_groups(stem.with_suffix(".jsonl"))
        retract_deltas = [float(np.max(np.abs(backend_retract(fit["raw_controls"])-
                                             np.asarray(fit["controls"]))))
                          for group in groups for fit in group["fits"]]
        assert max(retract_deltas, default=0) < 1e-5, (name, max(retract_deltas))
        paths, parts = svg_parts(source)
        assert len(groups) == len(parts), (name, len(groups), len(parts))
        assert all(len(g["fits"]) == len(p[2]) for g, p in zip(groups, parts)), name
        part = parts[group_index]
        path_index, subpath, commands = part
        fit = groups[group_index]["fits"][segment_index]
        traced = np.asarray(fit["controls"], dtype=float)
        actual = values(commands[segment_index].group())[0:6].reshape(3, 2)
        offset = actual[0]-traced[1]
        assert np.max(np.abs(actual-(traced[1:]+offset))) < 1e-6, (name, offset)
        row = saved[identifier]
        assert row["attempts"] and row["attempts"][0]["accepted"]
        states = {"original": fit["raw_controls"],
                  "initial": row["attempts"][0]["controls_before"],
                  "adaptive": row["final_controls"], "saved": fit["controls"]}
        if name in ("triple", "real"):
            states["first_point"] = row["attempts"][0]["controls_after"]
        raw_states = {label: controls for label, controls in states.items()
                      if label != "saved"}
        states = {label: backend_retract(controls) if label != "saved" else
                  np.asarray(controls, dtype=float) for label, controls in states.items()}
        translation = path_translation(paths[path_index])
        envelope = np.vstack([cubic(np.asarray(c), np.linspace(0, 1, 1025))
                              for c in states.values()]) + offset + translation
        minimum = np.floor(envelope.min(axis=0)-12).astype(int)
        maximum = np.ceil(envelope.max(axis=0)+12).astype(int)
        width, height = int(ET.fromstring(source).attrib["width"]), int(ET.fromstring(source).attrib["height"])
        minimum = np.maximum(minimum, 0)
        maximum = np.minimum(maximum, (width, height))
        box = [int(minimum[0]), int(minimum[1]), int(maximum[0]-minimum[0]),
               int(maximum[1]-minimum[1])]
        directory = output/name
        directory.mkdir()
        variants = {label: crop_svg(replace_command(source, paths, part, segment_index,
                                                    controls, offset), box)
                    for label, controls in states.items()}
        variants["saved"] = crop_svg(source, box)
        jobs = []
        for label, svg in variants.items():
            file = directory/f"{label}.svg"
            file.write_text(svg, encoding="utf-8")
            jobs.append({"input": str(file.resolve()), "output": str((directory/f"{label}.png").resolve()), "scale": scale})
            isolated = directory/f"{label}-layer.svg"
            isolated.write_text(only_path(svg, path_index), encoding="utf-8")
            jobs.append({"input": str(isolated.resolve()),
                         "output": str((directory/f"{label}-layer.png").resolve()), "scale": scale})
        for i in range(len(paths)):
            if i == path_index:
                continue
            isolated = directory/f"other-{i}.svg"
            isolated.write_text(only_path(variants["saved"], i), encoding="utf-8")
            jobs.append({"input": str(isolated.resolve()),
                         "output": str((directory/f"other-{i}.png").resolve()), "scale": scale})
        render(node, directory, "composite", jobs)
        masks = {i: binary(directory/f"other-{i}.png") for i in range(len(paths)) if i != path_index}
        target = {label: binary(directory/f"{label}-layer.png") for label in states}
        rgb = {label: np.asarray(Image.open(directory/f"{label}.png").convert("RGB"))
               for label in variants}
        labels = {}
        for label in states:
            layers = {**masks, path_index: target[label]}
            visible = np.full(target[label].shape, -1, dtype=np.int16)
            for i in range(len(paths)):
                visible[layers[i]] = i
            labels[label] = visible
        later = np.any([masks[i] for i in range(len(paths)) if i > path_index],
                       axis=0) if path_index < len(paths)-1 else np.zeros_like(target["saved"])
        overlap = {state: {"target_area_px2": float(target[state].sum()/scale**2),
                           "hidden_by_later_px2": float(np.sum(target[state] & later)/scale**2),
                           "overlap_with_other_paths_px2": {
                               str(i): float(np.sum(target[state] & masks[i])/scale**2)
                               for i in masks}}
                   for state in states}
        reference = None
        if name != "real":
            folder = root/("junction-tip-geometry" if name == "seam" else
                           "junction-tip-counterexamples")/(
                               "seam-192-phase0.5" if name == "seam" else
                               "triple-junction-384-phase0")
            image = np.asarray(Image.open(folder/"reference.png").convert("RGB"))
            x, y, w, h = box
            reference = image[y*scale:(y+h)*scale, x*scale:(x+w)*scale]
            assert reference.shape == rgb["saved"].shape
            palette = np.asarray([[239, 101, 72], [255, 255, 255], [20, 61, 105]],
                                 dtype=np.int32)
            reference_labels = np.argmin(np.sum((reference[:, :, None, :].astype(np.int32)-
                                                 palette[None, None, :, :])**2, axis=3), axis=2)
            if name == "triple":
                reference_labels = np.select((reference_labels == 0,
                                              reference_labels == 1,
                                              reference_labels == 2), (2, 1, 0))
        center = (np.asarray([0, 1]) if name == "seam" else
                  np.asarray([0, 152]) if name == "triple" else None)
        contact = None
        if center is not None:
            center = center + offset + translation
            grid_y, grid_x = np.indices(labels["original"].shape)
            px = (center[0]-box[0])*scale
            py = (center[1]-box[1])*scale
            contact = {"physical_point": center.tolist(), "states": {}}
            for radius in (2, 4):
                disk = (grid_x-px)**2+(grid_y-py)**2 <= (radius*scale)**2
                contact["states"][str(radius)] = {
                    state: {str(i): float(np.sum((labels[state] == i) & disk)/scale**2)
                            for i in range(len(paths))}
                    for state in states}
                if reference is not None:
                    contact["states"][str(radius)]["reference_mismatch_px2"] = {
                        state: float(np.sum((labels[state] != reference_labels) & disk)/scale**2)
                        for state in states}
        comparisons = {}
        pairs = [("original", "initial")]
        if "first_point" in states:
            pairs.extend((("initial", "first_point"), ("first_point", "adaptive")))
        else:
            pairs.append(("initial", "adaptive"))
        pairs.extend((("original", "adaptive"), ("saved", "original"),
                      ("saved", "initial"), ("saved", "adaptive")))
        for before, label in pairs:
            individual = target[label] != target[before]
            visible = labels[label] != labels[before]
            changed_rgb = np.any(rgb[label] != rgb[before], axis=2)
            comparisons[f"{before}->{label}"] = {
                "individual_changed_px2": float(individual.sum()/scale**2),
                "visible_label_changed_px2": float(visible.sum()/scale**2),
                "visible_rgb_changed_px2": float(changed_rgb.sum()/scale**2),
                "masked_individual_px2": float((individual & ~visible).sum()/scale**2),
                "new_composition_only_px2": float((visible & ~individual).sum()/scale**2),
                "added_target_px2": float((target[label] & ~target[before]).sum()/scale**2),
                "lost_target_px2": float((target[before] & ~target[label]).sum()/scale**2),
                "max_boundary_distance_px": max_boundary_distance(target[before], target[label], scale),
                "topology": components_holes(target[label]),
                "visible_topology": {str(i): components_holes(labels[label] == i)
                                     for i in range(len(paths))},
                "changed_layer_pairs": {f"{a}->{b}": int(np.sum((labels[before] == a) &
                                                                (labels[label] == b))) / scale**2
                                        for a in range(len(paths)) for b in range(len(paths))
                                        if a != b and np.any((labels[before] == a) &
                                                             (labels[label] == b))},
            }
        rows.append({"name": name, "source": str(stem.with_suffix('.svg')),
                     "id": identifier, "group": group_index, "segment": segment_index,
                     "path_index": path_index, "path_fill": paths[path_index].attrib["fill"],
                     "path_colors": [p.attrib["fill"] for p in paths],
                     "local_offset": offset.tolist(), "path_translation": translation.tolist(),
                     "retract_validation_max_abs": max(retract_deltas, default=0),
                     "retract_changes_px": {label: float(np.max(np.abs(
                         np.asarray(raw_states[label])-states[label]))) for label in raw_states},
                     "box": box, "scale": scale, "saved_equals_original": bool(np.array_equal(rgb["saved"], rgb["original"])),
                     "saved_equals_initial": bool(np.array_equal(rgb["saved"], rgb["initial"])),
                     "contact": contact,
                     "visible_area_px2": {state: {str(i): float(np.sum(labels[state] == i)/scale**2)
                                                   for i in range(len(paths))}
                                          for state in states},
                     "overlap": overlap,
                     "reference_mismatch_px2": {state: float(np.sum(labels[state] != reference_labels)/scale**2)
                                                for state in states} if reference is not None else None,
                     "comparisons": comparisons})
        if name == "real":
            source_image = np.asarray(Image.open(root/"junction-tip-regressions/"
                                                  "small-regions-clean/prepared.png").convert("RGB"))
            gained = (labels["adaptive"] == path_index) & (labels["original"] != path_index)
            yy, xx = np.indices(gained.shape)
            sample = source_image[box[1]+yy//scale, box[0]+xx//scale]
            rows[-1]["new_visible_cyan_source_class"] = {
                "source_cyan_px2": float(np.sum(gained & (sample[:, :, 0] < 100) &
                                                   (sample[:, :, 1] > 150))/scale**2),
                "source_dark_px2": float(np.sum(gained & (sample[:, :, 0] < 100) &
                                                   (sample[:, :, 1] < 150))/scale**2),
                "source_light_px2": float(np.sum(gained & (sample[:, :, 0] > 150))/scale**2),
            }
    result = {"method": "Replace exactly one cubic in saved experimental SVG; other commands, adjacent paths, fills, hole winding and painter order unchanged. Per-path masks rendered separately at same viewport; ROI topology is local only.", "rows": rows}
    (output/"report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", default="node")
    parser.add_argument("--scale", type=int, default=4)
    parser.add_argument("--only", choices=("seam", "triple", "real"))
    args = parser.parse_args()
    report = run(args.root, args.output, args.node, args.scale, args.only)
    print(json.dumps({"cases": [row["name"] for row in report["rows"]],
                      "report": str(args.output/"report.json")}, indent=2))
