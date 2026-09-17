"""Redistributable counterexamples, SVG reference in the same 192px plane."""
SCENES = {
    "thin-lines": {
        "body": '<path stroke="#143d69" stroke-width="1" d="M24 40 H168"/>'
                '<path stroke="#143d69" stroke-width="2" d="M24 70 H168"/>'
                '<path stroke="#143d69" stroke-width="4" d="M24 100 H168"/>'
                '<rect x="40" y="136" width="112" height="32" fill="#ef6548"/>',
        "regions": {"line1": (20, 36, 172, 44), "line2": (20, 66, 172, 74),
                    "line4": (20, 96, 172, 104)},
    },
    "thin-neck": {
        "body": '<path stroke="#143d69" stroke-width="2" d="M45 70 H147"/>'
                '<circle cx="45" cy="70" r="27" fill="#143d69"/>'
                '<circle cx="147" cy="70" r="27" fill="#143d69"/>'
                '<path fill="#ef6548" d="M96 115 L157 170 H35 Z"/>',
        "regions": {"neck": (75, 65, 117, 75), "tip": (84, 111, 108, 138)},
    },
    "triple-junction": {
        "body": '<rect x="20" y="20" width="76" height="152" fill="#143d69"/>'
                '<path fill="#ef6548" d="M96 20 H172 V172 L96 96 Z"/>',
        "regions": {"junction": (82, 80, 116, 112), "diagonal": (98, 105, 175, 175)},
    },
}


GUARD_SCENES = {
    "inclined-neck": {
        "body": '<g transform="rotate(30 96 70)">'
                '<path stroke="#143d69" stroke-width="2" d="M45 70 H147"/>'
                '<circle cx="45" cy="70" r="27" fill="#143d69"/>'
                '<circle cx="147" cy="70" r="27" fill="#143d69"/></g>'
                '<path fill="#ef6548" d="M96 130 L145 176 H47 Z"/>',
        "regions": {"neck": (76, 54, 116, 86)},
    },
    "curved-stroke": {
        "body": '<ellipse cx="96" cy="70" rx="64" ry="44" fill="none" '
                'stroke="#143d69" stroke-width="1.5"/>'
                '<path d="M32 138 Q96 105 160 138" fill="none" '
                'stroke="#143d69" stroke-width="1.5"/>'
                '<rect x="64" y="157" width="64" height="18" fill="#ef6548"/>',
        "regions": {"ellipse": (28, 22, 164, 118), "open_curve": (28, 119, 164, 143)},
    },
}


def reference_svg(scene, size, phase):
    offset = phase * 192 / size
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 192 192">'
            '<rect width="192" height="192" fill="white"/>'
            f'<g transform="translate({offset} {offset})">{(SCENES | GUARD_SCENES)[scene]["body"]}</g></svg>')
