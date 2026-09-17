"""Locate the exact rendered silhouette point responsible for a metric gate."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from tools.geometry_experiment import read_labels


def boundary(mask):
    return mask & ~cv2.erode(mask.astype(np.uint8), np.ones((3,3),np.uint8),
                             borderType=cv2.BORDER_CONSTANT, borderValue=0).astype(bool)


def extremum(reference, actual, scale=4):
    a,b = boundary(reference != 0), boundary(actual != 0)
    to_a = cv2.distanceTransform((~a).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    to_b = cv2.distanceTransform((~b).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    maxima = []
    for label, edge, distances in (("output_to_reference",b,to_a), ("reference_to_output",a,to_b)):
        values = distances[edge]
        value = values.max()
        y,x = np.nonzero(edge & np.isclose(distances,value))
        maxima.append(dict(direction=label, distance_px=float(value/scale),
                           points=[[float(xx/scale),float(yy/scale)] for xx,yy in zip(x,y)][:50]))
    return maxima


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("outputs/backend-investigation"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    directory = args.root / "residual-stage-audit" / "thin-neck-192-phase0.5"
    reference = read_labels(args.root / "junction-tip-counterexamples" / "thin-neck-192-phase0.5" / "reference.png")
    result = {}
    for variant in ("control","contact-tip"):
        result[variant] = {}
        for stage in ("pixel","staircase","polygon","smooth","spline"):
            actual = read_labels(directory / f"{variant}-{stage}.png")
            result[variant][stage] = extremum(reference,actual)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
