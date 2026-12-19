"""Colour grading: snaps every pixel to one fixed brand palette.

Pixel art grades best by palette mapping rather than curves. Every scene
(sunny town, heatwave, space, purple finale) ends up in the same 27 colours,
so the whole video reads as one consistent look.

'finance' = navy + money green + gold, with cream instead of pure white and a
muted red reserved for losses.

'shaded16' = the same look squeezed into 16 colours, laid out as shading ramps
(RAMPS gives each colour's one-step-darker and one-step-lighter neighbour).
"""
import numpy as np

PALETTES = {
    'finance': [
        (14, 20, 38), (28, 40, 66), (46, 64, 98),                      # navy
        (74, 104, 150), (112, 150, 196), (164, 196, 224),               # steel / sky blue
        (238, 234, 218), (196, 192, 178), (130, 126, 118), (80, 78, 82),  # cream + warm greys
        (20, 74, 56), (36, 120, 82), (84, 168, 102), (120, 190, 96), (160, 214, 142),   # money green
        (150, 104, 24), (214, 160, 44), (246, 206, 84), (252, 234, 160),  # gold
        (130, 36, 48), (196, 62, 64), (232, 120, 96),                   # loss red / coral
        (98, 58, 44), (160, 104, 64), (204, 150, 100),                  # wood
        (240, 196, 160), (196, 140, 104),                               # skin
    ],
    'shaded16': [
        (14, 20, 38), (32, 46, 78), (66, 94, 140), (120, 160, 204), (186, 212, 230),  # 0-4 ink..pale sky
        (240, 236, 220),                                                              # 5 cream
        (24, 86, 62), (48, 142, 86), (132, 200, 110),                                 # 6-8 money green
        (160, 108, 28), (226, 172, 50), (250, 224, 120),                              # 9-11 gold
        (140, 38, 52), (214, 78, 70),                                                 # 12-13 red
        (146, 88, 52), (232, 176, 136),                                               # 14-15 brown, tan
    ],
}

RAMPS = {  # palette index -> (darker, lighter)
    'shaded16': ([0, 0, 1, 2, 3, 4, 1, 6, 7, 14, 9, 10, 0, 12, 1, 14],
                 [1, 2, 3, 4, 5, 5, 7, 8, 5, 10, 11, 5, 13, 15, 15, 5]),
}

_INDEX = {}


def oklab(rgb):
    c = rgb / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    l = 0.4122214708 * c[..., 0] + 0.5363325363 * c[..., 1] + 0.0514459929 * c[..., 2]
    m = 0.2119034982 * c[..., 0] + 0.6806995451 * c[..., 1] + 0.1073969566 * c[..., 2]
    s = 0.0883024619 * c[..., 0] + 0.2817188376 * c[..., 1] + 0.6299787005 * c[..., 2]
    l, m, s = np.cbrt(l), np.cbrt(m), np.cbrt(s)
    return np.stack([0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
                     1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
                     0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s], -1)


def lut_index(name):
    """64^3 lookup table: quantised RGB -> index of the perceptually nearest palette colour (OKLab)."""
    if name not in _INDEX:
        pal = np.array(PALETTES[name], np.float32)
        v = np.arange(64, dtype=np.float32) * 4 + 2
        r, g, b = np.meshgrid(v, v, v, indexing='ij')
        src = oklab(np.stack([r, g, b], -1).reshape(-1, 3))
        dist = ((src[:, None, :] - oklab(pal)[None]) ** 2).sum(-1)
        _INDEX[name] = dist.argmin(1).astype(np.uint8)
    return _INDEX[name]


def index(arr, name):
    a = np.asarray(arr).astype(np.int32) >> 2
    return lut_index(name)[(a[..., 0] << 12) | (a[..., 1] << 6) | a[..., 2]]


def apply(arr, name):
    return np.array(PALETTES[name], np.uint8)[index(arr, name)]


def color(rgb, name):
    return tuple(int(c) for c in apply(np.array([[rgb]], np.uint8), name)[0, 0])
