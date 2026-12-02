"""New authored scenes, not transformations of the protected geometry fixtures.

Unit plane is 240x180. Two predeclared native widths, no phase sweep. The
geometry is fixed before any backend fit/oracle score. Original art is CC0;
the separate local system images have no redistribution licence assumed.
"""
SIZES = (128, 256)
SCENES = {
    'drifting-leaf': dict(tags=['smooth', 'unequal curvature'], topology=(1, 0, 1, 0),
        body='<path fill="#143d69" d="M25 83 C14 20 120 7 173 44 C231 91 179 161 106 150 C49 157 39 122 25 83Z"/>'
             '<path fill="#ef6548" d="M191 141 Q185 118 210 116 Q228 135 191 141Z"/>'),
    'swept-hook': dict(tags=['arc', 'high curvature', 'open cavity'], topology=(1, 0, 1, 0),
        body='<path fill="#143d69" d="M193 30 A85 63 17 1 0 178 146 L170 127 A62 42 17 1 1 174 41Z"/>'
             '<path fill="#ef6548" d="M100 68 Q131 47 149 77 Q132 105 104 96Z"/>'),
    'changing-ribbon': dict(tags=['inflection', 'thin curve', 'simplification'], topology=(1, 0, 1, 0),
        body='<path fill="#143d69" d="M19 120 C57 27 93 157 132 67 C157 16 197 36 221 90 L214 94 C184 45 163 35 140 73 C97 165 61 51 26 125Z"/>'
             '<path fill="#ef6548" d="M98 155 L146 143 L163 168 L97 168Z"/>'),
    'unequal-waist': dict(tags=['neck', 'junction', 'smooth'], topology=(1, 0, 1, 0),
        body='<path fill="#143d69" d="M27 64 C18 14 81 12 91 56 C98 83 128 84 146 66 C180 19 230 62 211 110 C194 144 147 129 143 91 C123 87 106 92 89 99 C79 148 21 130 27 64Z"/>'
             '<path fill="#ef6548" d="M99 142 Q119 124 144 149 L137 170 L108 168Z"/>'),
    'oblique-interface': dict(tags=['seam', 'inflection', 'overlap'], topology=(1, 0, 1, 0),
        body='<path fill="#143d69" d="M24 30 L195 17 L218 137 L48 162Z"/>'
             '<path fill="#ef6548" d="M133 21 C162 53 88 78 125 116 Q139 137 116 152 L218 137 L195 17Z"/>'),
    'branching-valley': dict(tags=['junction', 'neck', 'contact'], topology=(1, 0, 1, 0),
        body='<path fill="#143d69" d="M16 37 Q70 27 109 84 L168 19 L181 34 L120 96 L220 137 L212 157 L107 107 L37 163 L24 150 L98 97 Q57 48 19 57Z"/>'
             '<path fill="#ef6548" d="M120 96 L181 34 Q216 63 212 106 L220 137Z"/>'),
    'nested-window': dict(tags=['overlap', 'hole', 'small details'], topology=(1, 1, 3, 0),
        body='<path fill="#143d69" d="M20 76 C11 7 184 8 214 57 C253 130 144 183 53 148Z"/>'
             '<path fill="white" d="M75 56 Q125 26 156 69 Q179 108 124 125 Q75 129 75 56Z"/>'
             '<path fill="#ef6548" d="M100 79 Q116 65 131 88 Q110 103 100 79Z"/>'
             '<path fill="#ef6548" d="M13 160 L21 155 L26 164 L17 169Z M202 163 L210 158 L216 170 L205 172Z"/>'),
    'occluded-comb': dict(tags=['masked curve', 'details', 'overlap', 'simplification'], topology=None,
        body='<path fill="#143d69" d="M28 119 C8 38 95 2 190 42 Q231 101 187 143 L159 130 L153 150 L133 143 L124 159 L100 145 L87 155 L65 138 L47 145Z"/>'
             '<path fill="#ef6548" d="M116 22 Q183 24 203 65 C219 101 196 115 169 126 L153 104 Q171 63 114 60Z"/>'),
}
REAL_SOURCES = (
    ('local-brand-mag', 'C:/Windows/Web/Wallpaper/MSI/MSI_MAG.jpg'),
    ('local-brand-pro', 'C:/Windows/Web/Wallpaper/MSI/MSI_PRO.jpg'),
    ('local-photo-a', 'C:/Windows/Web/Wallpaper/ThemeA/img20.jpg'),
    ('local-photo-c', 'C:/Windows/Web/Wallpaper/ThemeC/img28.jpg'),
)


def reference_svg(scene, width):
    height = width * 3 // 4
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            'viewBox="0 0 240 180"><rect width="240" height="180" fill="white"/>'
            + SCENES[scene]['body'] + '</svg>')
