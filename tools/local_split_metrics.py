"""Topology checks for controlled palette fixtures; not a production filter."""
import cv2
import numpy as np


def topology(labels):
    result = {}
    for label in (1, 2):
        mask = (labels == label).astype(np.uint8)
        count, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=4)
        contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        holes = 0 if hierarchy is None else int(np.count_nonzero(hierarchy[0, :, 3] >= 0))
        result[str(label)] = dict(components=count - 1, holes=holes,
                                  areas=sorted(stats[1:, cv2.CC_STAT_AREA].tolist()))
    return result


def audit_split_events(path):
    import json
    events = [json.loads(line) for line in path.read_text().splitlines()]
    splits = [e for e in events if e["event"] == "local_split"]
    vetoes = [e for e in events if e["event"] == "local_veto"]
    for e in splits:
        assert e["coverage"] and e["attached"]
        assert sum(n for _, n in e["destinations"]) == e["area"]
    return dict(operations=len(splits), vetoes=len(vetoes), multiple_destinations=sum(len(e["destinations"]) > 1 for e in splits),
                reassigned_pixels=sum(e["area"] for e in splits), coverage_and_attachment_verified=True)


def assert_preserved_topology(control, candidate):
    before, after = topology(control), topology(candidate)
    for label in ("1", "2"):
        for measure in ("components", "holes"):
            if before[label][measure] != after[label][measure]:
                raise AssertionError(f"Region {label}: {measure} changed from {before[label][measure]} to {after[label][measure]}")
