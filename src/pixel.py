"""Pixel-art toolkit: palette, 5x7 font, sprite builders and drawing helpers.

Scenes draw on a small logical canvas (W x H). The renderer scales it up by
SCALE with nearest-neighbour, so one logical pixel is one chunky art pixel.
"""
import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

import grade

W, H, SCALE, FPS = 180, 320, 6, 30
GROUND = 194

# 'flat' (original look) or 'shaded16' (16-colour palette with shading). Read from the
# environment so every render worker process draws in the same style.
STYLE = os.environ.get('PIXEL_STYLE', 'flat')
SHADED = STYLE == 'shaded16'
PAINTED = STYLE == 'painted'
DETAIL = SHADED or PAINTED      # hand-shading touches in the scenes (sun crescent, cup shadow band...)
P16 = np.array(grade.PALETTES['shaded16'], np.uint8)
DARK, LIGHT = (np.array(r) for r in grade.RAMPS['shaded16'])
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.47

PAL = {
    'k': (24, 20, 37),    'K': (52, 44, 72),    'w': (255, 255, 255), 'l': (206, 212, 228),
    'e': (139, 147, 175), 'E': (78, 84, 110),   's': (247, 196, 150), 'S': (205, 140, 100),
    'h': (115, 62, 35),   'H': (62, 38, 30),    'r': (232, 59, 70),   'R': (158, 32, 52),
    'o': (255, 142, 40),  'y': (255, 226, 64),  'Y': (224, 168, 28),  'g': (104, 200, 80),
    'G': (40, 130, 74),   'c': (128, 214, 255), 'b': (64, 112, 224),  'B': (36, 60, 140),
    'n': (186, 112, 60),  'N': (118, 64, 56),   'p': (255, 140, 170), 'u': (128, 84, 206),
    'U': (56, 36, 104),   'm': (118, 196, 92),  'd': (50, 118, 70),   'q': (214, 172, 106),
}

if SHADED:   # wood would otherwise snap to gold; pin it to the palette's brown ramp
    PAL['n'], PAL['N'] = tuple(int(v) for v in P16[14]), tuple(int(v) for v in P16[12])


def C(c, a=None):
    rgb = PAL[c] if isinstance(c, str) else tuple(int(v) for v in c)
    return rgb if a is None else rgb + (a,)


def idx16(rgb):
    return grade.index(rgb, 'shaded16')


def dk(c):
    """One step darker on the 16-colour ramp (painted: a cool hue-shifted shadow; flat: plain darkening)."""
    if PAINTED:
        return lerpc(c, (46, 34, 92), 0.34)
    if not SHADED:
        return lerpc(c, 'k', 0.3)
    return tuple(int(v) for v in P16[DARK[idx16(np.array(C(c), np.uint8))]])


def lt(c):
    if PAINTED:
        return lerpc(c, (255, 244, 206), 0.35)
    if not SHADED:
        return lerpc(c, 'w', 0.3)
    return tuple(int(v) for v in P16[LIGHT[idx16(np.array(C(c), np.uint8))]])


# ---------------------------------------------------------------- math helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def prog(t, a, b):
    return clamp((t - a) / (b - a)) if b > a else float(t >= a)


def lerp(a, b, p):
    return a + (b - a) * p


def ease_out(p):
    return 1 - (1 - p) ** 3


def ease_in(p):
    return p ** 3


def ease_io(p):
    return p * p * (3 - 2 * p)


def back_out(p, s=1.8):
    p -= 1
    return 1 + p * p * ((s + 1) * p + s)


def lerpc(c1, c2, p):
    return tuple(int(round(lerp(a, b, p))) for a, b in zip(C(c1), C(c2)))


def hash01(i, salt=0):
    """Deterministic pseudo-random number in [0, 1) for particle layouts."""
    x = math.sin(i * 12.9898 + salt * 78.233 + 0.5) * 43758.5453
    return x - math.floor(x)


# ---------------------------------------------------------------- 5x7 font
_GLYPHS = {
    'A': ".###. #...# #...# ##### #...# #...# #...#", 'B': "####. #...# #...# ####. #...# #...# ####.",
    'C': ".###. #...# #.... #.... #.... #...# .###.", 'D': "####. #...# #...# #...# #...# #...# ####.",
    'E': "##### #.... #.... ####. #.... #.... #####", 'F': "##### #.... #.... ####. #.... #.... #....",
    'G': ".###. #...# #.... #.### #...# #...# .####", 'H': "#...# #...# #...# ##### #...# #...# #...#",
    'I': "##### ..#.. ..#.. ..#.. ..#.. ..#.. #####", 'J': "..### ...#. ...#. ...#. #..#. #..#. .##..",
    'K': "#...# #..#. #.#.. ##... #.#.. #..#. #...#", 'L': "#.... #.... #.... #.... #.... #.... #####",
    'M': "#...# ##.## #.#.# #.#.# #...# #...# #...#", 'N': "#...# ##..# #.#.# #..## #...# #...# #...#",
    'O': ".###. #...# #...# #...# #...# #...# .###.", 'P': "####. #...# #...# ####. #.... #.... #....",
    'Q': ".###. #...# #...# #...# #.#.# #..#. .##.#", 'R': "####. #...# #...# ####. #.#.. #..#. #...#",
    'S': ".#### #.... #.... .###. ....# ....# ####.", 'T': "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    'U': "#...# #...# #...# #...# #...# #...# .###.", 'V': "#...# #...# #...# #...# #...# .#.#. ..#..",
    'W': "#...# #...# #...# #.#.# #.#.# ##.## #...#", 'X': "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    'Y': "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..", 'Z': "##### ....# ...#. ..#.. .#... #.... #####",
    '0': ".###. #...# #..## #.#.# ##..# #...# .###.", '1': "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    '2': ".###. #...# ....# ...#. ..#.. .#... #####", '3': "####. ....# ....# .###. ....# ....# ####.",
    '4': "...#. ..##. .#.#. #..#. ##### ...#. ...#.", '5': "##### #.... ####. ....# ....# #...# .###.",
    '6': ".###. #.... #.... ####. #...# #...# .###.", '7': "##### ....# ...#. ..#.. .#... .#... .#...",
    '8': ".###. #...# #...# .###. #...# #...# .###.", '9': ".###. #...# #...# .#### ....# ....# .###.",
    '$': "..#.. .#### #.#.. .###. ..#.# ####. ..#..", '.': ". . . . . . #", ',': ".. .. .. .. .. .# #.",
    '!': "# # # # # . #", '?': ".###. #...# ....# ...#. ..#.. ..... ..#..", "'": "# # . . . . .",
    '-': "... ... ... ### ... ... ...", ':': ". . # . . # .", '/': "....# ...#. ...#. ..#.. .#... .#... #....",
    '>': "..... ..#.. ...#. ##### ...#. ..#.. .....", '+': "..... ..#.. ..#.. ##### ..#.. ..#.. .....",
    '%': "##..# ##.#. ...#. ..#.. .#... .#.## #..##",
    '&': ".##.. #..#. #.#.. .#... #.#.# #..#. .##.#",
    '@': "......# .....## #...##. ##.##.. .###... ..#.... .......",   # check mark
}
GLYPH = {k: np.array([[ch == '#' for ch in row] for row in v.split()], bool) for k, v in _GLYPHS.items()}


@lru_cache(None)
def text_mask(s):
    parts = []
    for ch in s.upper():
        g = np.zeros((7, 3), bool) if ch == ' ' else GLYPH.get(ch, GLYPH['?'])
        if parts:
            parts.append(np.zeros((7, 1), bool))
        parts.append(g)
    return np.concatenate(parts, axis=1) if parts else np.zeros((7, 0), bool)


def dilate(m, r=1):
    h, w = m.shape
    p = np.pad(m, r)
    out = np.zeros_like(m)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= p[r + dy:r + dy + h, r + dx:r + dx + w]
    return out


def paste_mask(img, m, x, y, col):
    x, y = int(round(x)), int(round(y))
    h, w = m.shape
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, img.width), min(y + h, img.height)
    if x0 >= x1 or y0 >= y1:
        return
    sub = m[y0 - y:y1 - y, x0 - x:x1 - x]
    if not sub.any():
        return
    fill = C(col, 255) if img.mode == 'RGBA' else C(col)
    img.paste(fill, (x0, y0, x1, y1), Image.fromarray(sub.astype(np.uint8) * 255, 'L'))


def text_size(s, scale=1):
    m = text_mask(s)
    return m.shape[1] * scale + 2, 7 * scale + 2


def draw_text(img, s, x, y, col='w', scale=1, outline='k', anchor='mm', shadow=None):
    """Draws pixel text; (x, y) is placed by anchor (l/m/r + t/m/b)."""
    if PAINTED and scale >= 2 and outline and img.mode == 'RGB':
        _painted.shaded_text(img, s, x, y, _painted.ramp(C(col)), scale=scale, anchor=anchor)
        return text_size(s, scale)
    m = text_mask(s)
    if scale > 1:
        m = m.repeat(scale, 0).repeat(scale, 1)
    m = np.pad(m, 1)
    h, w = m.shape
    x -= {'l': 0, 'm': w // 2, 'r': w}[anchor[0]]
    y -= {'t': 0, 'm': h // 2, 'b': h}[anchor[1]]
    if outline:
        o = dilate(m)
        if shadow:
            paste_mask(img, o, x, y + 1, shadow)
        paste_mask(img, o, x, y, outline)
    paste_mask(img, m, x, y, col)
    return w, h


# ---------------------------------------------------------------- sprite plumbing
def new(w, h):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def rect(d, x0, y0, x1, y1, c):
    d.rectangle([x0, y0, x1, y1], fill=C(c, 255))


def ell(d, x0, y0, x1, y1, c):
    d.ellipse([x0, y0, x1, y1], fill=C(c, 255))


def shade_sprite(im):
    """Snaps a sprite to the 16 colours and shades it, light from the top-left:
    silhouette edges facing the light step up the ramp, edges facing away step down,
    and a pixel directly under a different colour gets a cast shadow (hair on face,
    cap brim, counter lip...)."""
    a = np.array(im)
    solid = a[..., 3] > 0
    idx = idx16(a[..., :3])
    hole = np.pad(~solid, 1, constant_values=True)
    edge_dark = hole[1:-1, 2:] | hole[2:, 1:-1] | hole[2:, 2:]
    edge_light = hole[1:-1, :-2] | hole[:-2, 1:-1]
    up = np.vstack([np.full((1, idx.shape[1]), 255, np.uint8), idx[:-1]])
    cast = solid & (up != 255) & (up != idx) & (up != 0) & (idx != 5)
    cast[1:] &= solid[:-1]
    out = idx.copy()
    light = solid & edge_light & ~edge_dark
    dark = solid & (edge_dark | cast)
    out[light] = LIGHT[idx[light]]
    out[dark] = DARK[idx[dark]]
    return Image.fromarray(np.dstack([P16[out], a[..., 3]]).astype(np.uint8), 'RGBA')


def ground_shadow(img, x, y, w, h=3):
    """Contact shadow: darkens whatever is under an ellipse at (x, y) by one ramp step."""
    x0, y0 = int(x - w / 2), int(y - h)
    box = (max(x0, 0), max(y0, 0), min(int(x + w / 2) + 1, img.width), min(int(y + h) + 1, img.height))
    if box[0] >= box[2] or box[1] >= box[3]:
        return
    reg = np.array(img.crop(box))
    yy, xx = np.mgrid[box[1]:box[3], box[0]:box[2]]
    m = ((xx + 0.5 - x) / (w / 2)) ** 2 + ((yy + 0.5 - y) / h) ** 2 <= 1
    i = idx16(reg)
    reg[m] = P16[DARK[i[m]]]
    img.paste(Image.fromarray(reg), box[:2])


def dither_rows(img, y0, rows, phase=0):
    """Paints full-width rows of (possibly non-palette) colours with 4x4 ordered dithering."""
    rows = np.asarray(rows, np.float32)
    h = len(rows)
    yy = (np.arange(h) + int(y0) + int(phase)) % 4
    b = BAYER4[yy][:, np.arange(W) % 4]
    col = np.clip(rows[:, None, :] + b[..., None] * 44, 0, 255).astype(np.uint8)
    img.paste(Image.fromarray(P16[idx16(col)]), (0, int(y0)))


def outlined(im, col='k'):
    if SHADED:
        im = shade_sprite(im)
    a = np.pad(np.array(im)[:, :, 3] > 0, 1)
    ring = dilate(a) & ~a
    out = Image.new('RGBA', (im.width + 2, im.height + 2), (0, 0, 0, 0))
    paste_mask(out, ring, 0, 0, col)
    out.alpha_composite(im, (1, 1))
    return out


def from_ascii(rows, outline=True):
    w = max(len(r) for r in rows)
    im, d = new(w, len(rows))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                d.point((x, y), fill=C(ch, 255))
    return outlined(im) if outline else im


def blit(img, spr, x, y, scale=1, flip=False, anchor='mb', rot=0, ground=False):
    hi = getattr(spr, 'hi', None)
    if hi is not None and scale >= 2:          # painted: use the natively detailed sprite instead of 2x pixels
        spr, scale = hi, scale / 2
    if flip:
        spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
    if rot:
        spr = spr.rotate(rot, Image.NEAREST, expand=True)
    if scale != 1:
        spr = spr.resize((max(1, round(spr.width * scale)), max(1, round(spr.height * scale))), Image.NEAREST)
    w, h = spr.size
    x -= {'l': 0, 'm': w // 2, 'r': w}[anchor[0]]
    y -= {'t': 0, 'm': h // 2, 'b': h}[anchor[1]]
    if ground and SHADED:
        ground_shadow(img, x + w / 2, y + h - 1, w * 0.85, max(2, h // 14))
    elif ground and PAINTED:
        _painted.local_shadow(img, x + w / 2, y + h - 1, w * 0.9, max(2, h // 14))
    img.paste(spr, (int(round(x)), int(round(y))), spr)
    return int(round(x)), int(round(y)), w, h


# ---------------------------------------------------------------- characters
@lru_cache(None)
def person(skin='s', hair='h', shirt='b', pants='B', hat=None, hatc='r', pose='idle', face='happy',
           step=0, sweat=False, helmet=False, blush=False, suit=False, mustache=False):
    """A 16x21 chibi person (front view) on an 18x25 canvas, outlined.
    Poses: idle, cheer, wave, hold, point, walk, run. Faces: happy, grin, sad, o, tongue, wink, money."""
    im, d = new(18, 25)
    X, Y = 1, 4

    def R(x0, y0, x1, y1, c):
        rect(d, X + x0, Y + y0, X + x1, Y + y1, c)

    lift = {'walk': 1, 'run': 2}.get(pose, 0)
    la = lift if step % 2 else 0
    ra = 0 if step % 2 else lift
    R(4, 16, 5, 19 - la, pants); R(4, 20 - la, 5, 20 - la, 'H')
    R(9, 16, 10, 19 - ra, pants); R(9, 20 - ra, 10, 20 - ra, 'H')
    R(3, 10, 11, 15, shirt)
    if suit:
        R(6, 10, 8, 11, 'w'); R(7, 10, 7, 13, 'r')
    left = right = 'down'
    if pose == 'cheer':
        left = right = 'up'
    elif pose == 'wave':
        right = 'up'
    elif pose == 'hold':
        left = right = 'front'
    elif pose == 'point':
        right = 'out'
    elif pose == 'run':
        left, right = ('fwd', 'down') if step % 2 else ('down', 'fwd')
    for side, kind in (('L', left), ('R', right)):
        ax = 1 if side == 'L' else 12
        if kind == 'up':
            ax = 0 if side == 'L' else 13
            R(ax, 4, ax + 1, 10, shirt); R(ax, 2, ax + 1, 3, skin)
        elif kind == 'front':
            R(ax, 10, ax + 1, 12, shirt)
            hx = 4 if side == 'L' else 9
            R(hx, 13, hx + 1, 14, skin)
        elif kind == 'out':
            R(12, 10, 14, 11, shirt); R(15, 10, 16, 11, skin)
        elif kind == 'fwd':
            R(ax, 9, ax + 1, 12, shirt); R(ax, 13, ax + 1, 13, skin)
        else:
            R(ax, 10, ax + 1, 14, shirt); R(ax, 15, ax + 1, 15, skin)
    # head
    R(2, 0, 12, 9, skin)
    R(2, 0, 12, 2, hair); R(2, 3, 2, 5, hair); R(12, 3, 12, 5, hair)
    if face == 'money':
        R(4, 4, 5, 6, 'g'); R(9, 4, 10, 6, 'g')
    elif face == 'wink':
        R(4, 6, 5, 6, 'k'); R(9, 5, 9, 6, 'k')
    else:
        R(5, 5, 5, 6, 'k'); R(9, 5, 9, 6, 'k')
    if face in ('happy', 'wink'):
        R(5, 7, 5, 7, 'k'); R(9, 7, 9, 7, 'k'); R(6, 8, 8, 8, 'k')
    elif face in ('grin', 'money'):
        R(5, 7, 9, 8, 'k'); R(6, 8, 8, 8, 'R')
    elif face == 'sad':
        R(6, 7, 8, 7, 'k'); R(5, 8, 5, 8, 'k'); R(9, 8, 9, 8, 'k')
    elif face == 'o':
        R(6, 7, 8, 8, 'k')
    elif face == 'tongue':
        R(5, 7, 9, 7, 'k'); R(7, 8, 8, 9, 'p')
    if blush:
        R(3, 7, 3, 7, 'p'); R(11, 7, 11, 7, 'p')
    if mustache:
        R(4, 7, 10, 7, 'H')
    if hat == 'cap':
        dark = {'r': 'R', 'g': 'G', 'b': 'B', 'y': 'Y', 'u': 'U'}.get(hatc, 'k')
        R(2, -1, 12, 1, hatc); R(1, 2, 13, 2, dark)
    elif hat == 'tophat':
        R(4, -4, 10, 0, 'K'); R(4, -1, 10, -1, 'r'); R(1, 1, 13, 1, 'K')
    if face == 'money':
        d.rectangle([X + 8, Y + 3, X + 11, Y + 7], outline=C('y', 255))   # monocle
    if sweat:
        R(13, 1, 13, 2, 'c'); R(14, 2, 14, 3, 'c')
    out = outlined(im)
    if helmet:
        hl, hd = new(out.width, out.height)
        hd.ellipse([1, 1, 18, 17], fill=C('c', 70), outline=C('l', 255))
        hd.point([(5, 4), (5, 5), (6, 3)], fill=C('w', 220))
        out.alpha_composite(hl)
    return out


def kid(pose='idle', face='happy', step=0, helmet=False, sweat=False):
    return person('s', 'h', 'b', 'B', hat='cap', hatc='r', pose=pose, face=face, step=step,
                  helmet=helmet, sweat=sweat, blush=True)


SKINS = ['s', 'S', (170, 108, 72), (120, 76, 52), (236, 176, 128)]
SHIRTS = ['r', 'o', 'g', 'u', 'p', 'c', 'y', 'w', 'b', 'G']
HAIRS = ['h', 'H', 'k', 'Y', 'o', 'e']
PANTS = ['B', 'K', 'N', 'E', 'G']


def crowd_person(i, **kw):
    f = lambda salt, seq: seq[int(hash01(i, salt) * len(seq))]
    return person(f(1, SKINS), f(2, HAIRS), f(3, SHIRTS), f(4, PANTS), **kw)


# ---------------------------------------------------------------- props
@lru_cache(None)
def stand(sign='LEMONADE', signc='Y', awning=('y', 'w')):
    w, h = 62, 52
    im, d = new(w, h)
    rect(d, 3, 8, 5, 27, 'N'); rect(d, w - 6, 8, w - 4, 27, 'N')
    for i in range(0, w, 6):
        c = awning[(i // 6) % 2]
        rect(d, i, 0, min(i + 5, w - 1), 7, c)
        rect(d, i + 1, 8, min(i + 4, w - 1), 9, c)
    rect(d, 0, 26, w - 1, 29, 'N')
    rect(d, 1, 30, w - 2, h - 1, 'n')
    for x in range(8, w - 2, 9):
        rect(d, x, 30, x, h - 1, 'N')
    rect(d, 4, 33, w - 5, 45, 'w')
    draw_text(im, sign, w // 2, 39, signc, outline=None)
    return outlined(im)


STAND_COUNTER_ROW = 27   # rows of the outlined stand sprite from here down are the counter front


@lru_cache(None)
def stand_front(sign='LEMONADE', signc='Y'):
    s = stand(sign, signc)
    return s.crop((0, STAND_COUNTER_ROW, s.width, s.height))


def draw_stand(img, x, bottom, scale=1, sign='LEMONADE', signc='Y', behind=None, ground=True):
    """Stand with optional `behind(img)` callback drawn between the stand back and its counter."""
    s = stand(sign, signc)
    blit(img, s, x, bottom, scale, ground=ground)
    if behind:
        behind(img)
        blit(img, stand_front(sign, signc), x, bottom, scale)
    return x - s.width * scale // 2, bottom - s.height * scale


LEMON = from_ascii([".yyyy..", "yyyyyyg", "ywyyyyy", "Yyyyyyy", ".YYYY.."])
COIN = from_ascii([".yyy.", "yywyy", "ywyyY", "yyyyY", ".YYY."])
HEART = from_ascii([".rr.rr.", "rwrrrrr", "rrrrrrr", ".rrrrr.", "..rrr..", "...r..."])


@lru_cache(None)
def bill():
    im, d = new(19, 11)
    rect(d, 0, 0, 18, 10, 'm')
    d.rectangle([1, 1, 17, 9], outline=C('d', 255))
    draw_text(im, '$', 9, 5, 'd', outline=None)
    return outlined(im)


@lru_cache(None)
def cup():
    im, d = new(7, 11)
    rect(d, 4, 0, 4, 4, 'r'); d.point((4, 2), fill=C('w', 255))
    rect(d, 0, 3, 6, 10, 'l'); rect(d, 1, 5, 5, 9, 'y'); d.point((2, 5), fill=C('w', 255))
    return outlined(im)


@lru_cache(None)
def money_bag():
    im, d = new(15, 16)
    ell(d, 0, 4, 14, 15, 'q'); rect(d, 5, 1, 9, 4, 'q'); rect(d, 4, 3, 10, 3, 'N')
    draw_text(im, '$', 7, 10, 'N', outline=None)
    return outlined(im)


@lru_cache(None)
def cart(fill=0):
    """Shopping cart, side view, filled with `fill` (0..8) rows of lemons."""
    im, d = new(34, 34)
    for i in range(min(fill, 8)):                         # lemon heap bulging over the basket
        n = 6 - abs(i - 2) if i < 5 else 3
        for j in range(n):
            x = 14 - n * 2 + j * 4 + (i % 2) * 2
            ell(d, x + 3, 12 - i * 2, x + 7, 15 - i * 2, 'y' if (i + j) % 3 else 'Y')
    d.rectangle([2, 14, 30, 26], outline=C('e', 255))
    for x in range(6, 30, 4):
        rect(d, x, 14, x, 26, 'e')
    rect(d, 2, 20, 30, 20, 'e')
    rect(d, 0, 10, 1, 14, 'E'); rect(d, 0, 10, 3, 10, 'E')
    rect(d, 4, 27, 28, 27, 'E')
    ell(d, 4, 28, 9, 33, 'k'); ell(d, 23, 28, 28, 33, 'k')
    return outlined(im)


@lru_cache(None)
def truck():
    """Lemonade truck facing right. The serving window is a transparent hole."""
    im, d = new(74, 46)
    ell(d, 14, 0, 34, 12, 'y'); rect(d, 33, 2, 36, 4, 'g'); d.point((18, 3), fill=C('w', 255))
    rect(d, 0, 12, 52, 38, 'y'); rect(d, 0, 12, 52, 13, 'Y')
    draw_text(im, 'LEMONADE', 26, 18, 'r', outline=None)
    rect(d, 3, 33, 28, 34, 'n')
    rect(d, 53, 18, 71, 38, 'r'); rect(d, 58, 21, 69, 28, 'c'); rect(d, 59, 22, 61, 23, 'w')
    rect(d, 66, 33, 73, 37, 'l')
    ell(d, 6, 33, 18, 45, 'k'); ell(d, 9, 36, 15, 42, 'e')
    ell(d, 52, 33, 64, 45, 'k'); ell(d, 55, 36, 61, 42, 'e')
    d.rectangle([4, 23, 27, 32], fill=(0, 0, 0, 0))         # window hole
    return outlined(im)


TRUCK_WINDOW = (5, 24, 28, 33)   # window hole in outlined-truck coordinates


@lru_cache(None)
def rocket(parts=6, gold=False):
    """Homemade rocket of stacked lemonade cans (or a sleek gold one). parts: 0..6 build stages."""
    im, d = new(24, 54)
    if gold:
        d.polygon([(6, 40), (0, 52), (6, 52)], fill=C('u', 255)); d.polygon([(17, 40), (23, 52), (17, 52)], fill=C('u', 255))
        rect(d, 6, 14, 17, 52, 'Y'); rect(d, 8, 14, 9, 52, 'y'); rect(d, 6, 46, 17, 47, 'u')
        d.polygon([(6, 14), (17, 14), (11, 0)], fill=C('y', 255))
        ell(d, 8, 18, 15, 25, 'c'); d.point((10, 20), fill=C('w', 255))
        draw_text(im, '$', 12, 34, 'w', outline=None)
        return outlined(im)
    wob = [0, 1, -1, 0]
    if parts >= 1:
        d.polygon([(6, 42), (0, 53), (6, 53)], fill=C('r', 255)); d.polygon([(17, 42), (23, 53), (17, 53)], fill=C('r', 255))
    for i in range(4):
        if parts >= 2 + i:
            y1 = 53 - i * 10
            x = 6 + wob[i]
            rect(d, x, y1 - 9, x + 11, y1, 'y' if i % 2 == 0 else 'g')
            rect(d, x, y1 - 9, x + 11, y1 - 9, 'e'); rect(d, x + 2, y1 - 6, x + 3, y1 - 2, 'w')
    if parts >= 6:
        d.polygon([(6, 14), (17, 14), (11, 2)], fill=C('r', 255))
        ell(d, 8, 16, 14, 22, 'c'); d.point((10, 18), fill=C('w', 255))
    return outlined(im)


@lru_cache(None)
def cloud(w=34, dark=False):
    h = w // 2
    im, d = new(w, h)
    c = 'E' if dark else 'w'
    ell(d, 0, h // 3, w // 2, h - 1, c); ell(d, w // 4, 0, w * 3 // 4, h - 1, c); ell(d, w // 2, h // 4, w - 1, h - 1, c)
    return outlined(im, 'K') if dark else shade_sprite(im) if SHADED else im


@lru_cache(None)
def phone(count='1M'):
    im, d = new(34, 58)
    rect(d, 0, 0, 33, 57, 'K'); rect(d, 2, 5, 31, 50, 'w'); rect(d, 13, 2, 20, 2, 'E'); rect(d, 14, 53, 19, 54, 'E')
    rect(d, 2, 5, 31, 14, 'r'); draw_text(im, 'VIRAL', 17, 10, 'w', outline=None)
    im.alpha_composite(HEART.resize((HEART.width * 2, HEART.height * 2), Image.NEAREST), (9, 18))
    draw_text(im, count, 17, 42, 'k', outline=None)
    return outlined(im)


@lru_cache(None)
def check():
    im, d = new(118, 52)
    rect(d, 0, 0, 117, 51, 'w'); d.rectangle([2, 2, 115, 49], outline=C('m', 255))
    draw_text(im, 'BIG BRAND CO.', 6, 9, 'E', outline=None, anchor='lm')
    draw_text(im, 'PAY TO: YOU', 6, 21, 'k', outline=None, anchor='lm')
    draw_text(im, '$30,000', 6, 37, 'G', scale=2, outline=None, anchor='lm')
    d.line([(86, 40), (90, 34), (94, 42), (98, 34), (104, 40), (110, 36)], fill=C('B', 255))
    return outlined(im)


@lru_cache(None)
def briefcase():
    im, d = new(26, 22)
    rect(d, 0, 0, 25, 8, 'N'); rect(d, 1, 9, 24, 15, 'm')
    for x in range(2, 24, 5):
        rect(d, x, 10, x + 3, 14, 'd'); rect(d, x + 1, 11, x + 2, 13, 'm')
    rect(d, 0, 14, 25, 21, 'n'); rect(d, 11, 15, 14, 17, 'y')
    return outlined(im)


@lru_cache(None)
def stamp_img(text='SIMPLE @', col='r', scale=2):
    tw, th = text_size(text, scale)
    im, d = new(tw + 8, th + 6)
    d.rectangle([0, 0, im.width - 1, im.height - 1], fill=C('w', 235), outline=C(col, 255), width=2)
    draw_text(im, text, im.width // 2, im.height // 2, col, scale=scale, outline=None)
    return outlined(im, 'R')


def draw_stamp(img, t, t0, x, y, rot=-10, scale=1, text='SIMPLE @'):
    if t < t0:
        return
    age = t - t0
    s = scale * (1 + 1.2 * (1 - prog(age, 0, 0.12)))
    blit(img, stamp_img(text), x, y, scale=s, anchor='mm', rot=rot)


# ---------------------------------------------------------------- backgrounds & fx
def vgrad(img, y0, y1, top, bot, bands=10):
    if PAINTED:
        a = np.array(img)
        _painted_assets.banded(a, int(y0), int(min(y1, H)), C(top), C(bot))
        img.paste(Image.fromarray(a))
        return
    if SHADED:
        t = np.linspace(0, 1, int(y1 - y0))[:, None]
        dither_rows(img, y0, (1 - t) * np.array(C(top)) + t * np.array(C(bot)))
        return
    d = ImageDraw.Draw(img)
    bh = (y1 - y0) / bands
    for i in range(bands):
        c = lerpc(top, bot, i / (bands - 1))
        a, b = int(y0 + i * bh), int(y0 + (i + 1) * bh)
        d.rectangle([0, a, W, b], fill=c)
        if i:                                    # dithered seam between bands
            prev = lerpc(top, bot, (i - 1) / (bands - 1))
            d.point([(x, a) for x in range(0, W, 2)], fill=prev)


def speckle(img, y0, y1, col, n, seed):
    d = ImageDraw.Draw(img)
    for i in range(n):
        x = int(hash01(i, seed) * W)
        y = int(lerp(y0, y1, hash01(i, seed + 1)))
        d.rectangle([x, y, x + 1, y], fill=C(col))


def sparkle(img, x, y, t, col='w', size=3):
    d = ImageDraw.Draw(img)
    s = size if int(t * 10) % 2 else size - 1
    d.line([(x - s, y), (x + s, y)], fill=C(col)); d.line([(x, y - s), (x, y + s)], fill=C(col))


def dust(img, x, y, t, t0, n=10, col='l', spread=30, life=0.6):
    age = t - t0
    if not 0 <= age < life:
        return
    p = age / life
    d = ImageDraw.Draw(img)
    for i in range(n):
        a = math.pi * (0.05 + 0.9 * hash01(i, 7))
        r = spread * ease_out(p) * (0.6 + 0.4 * hash01(i, 8))
        px, py = x + math.cos(a) * r * (1 if i % 2 else -1), y - math.sin(a) * r * 0.35
        s = max(1, int(4 * (1 - p)))
        d.rectangle([px - s, py - s, px + s, py + s], fill=C(col))


def coin_flight(img, t, t0, t1, src, dst, n=10, dur=0.45, arc=40):
    """Coins arcing from src to dst, spawned evenly between t0 and t1."""
    for i in range(n):
        ti = t0 + (t1 - t0) * i / max(1, n - 1)
        p = (t - ti) / dur
        if 0 <= p <= 1:
            q = ease_in(p) if dst[1] < src[1] else ease_out(p)
            x = lerp(src[0], dst[0], q) + (hash01(i, 3) - 0.5) * 16 * math.sin(p * math.pi)
            y = lerp(src[1], dst[1], q) - arc * math.sin(p * math.pi)
            blit(img, COIN, x, y, anchor='mm')


def popup(img, t, t0, text, x, y, col='g', dur=0.7):
    p = (t - t0) / dur
    if 0 <= p <= 1:
        draw_text(img, text, x, y - 18 * ease_out(p), col)


def fireworks(img, t, t0, x, y, col, n=18, radius=34, life=0.9):
    age = t - t0
    if not 0 <= age < life:
        return
    d = ImageDraw.Draw(img)
    p = age / life
    r = radius * ease_out(p)
    for i in range(n):
        a = i / n * math.tau
        px, py = x + math.cos(a) * r, y + math.sin(a) * r + 12 * p * p
        c = lerpc(col, 'w', 0.3) if i % 2 else C(col)
        if p < 0.85 or int(t * 20) % 2:
            d.rectangle([px - 1, py - 1, px, py], fill=c)
            tx, ty = x + math.cos(a) * r * 0.7, y + math.sin(a) * r * 0.7 + 12 * p * p
            d.point((tx, ty), fill=c)


def confetti(img, t, t0, n=60, seed=0):
    if t < t0:
        return
    age = t - t0
    d = ImageDraw.Draw(img)
    cols = ['r', 'y', 'g', 'c', 'p', 'o', 'w']
    for i in range(n):
        sp = 40 + 50 * hash01(i, seed + 1)
        x = hash01(i, seed) * W + math.sin(age * 3 + i) * 6
        y = -10 - hash01(i, seed + 2) * 120 + sp * age
        if y > H:
            continue
        c = C(cols[i % len(cols)])
        if int(age * 8 + i) % 2:
            d.rectangle([x, y, x + 2, y], fill=c)
        else:
            d.rectangle([x, y, x, y + 2], fill=c)


def bubble(img, text, x, y):
    tw, th = text_size(text)
    d = ImageDraw.Draw(img)
    x0, y0 = x - tw // 2 - 3, y - th // 2 - 2
    d.rectangle([x0, y0, x0 + tw + 5, y0 + th + 3], fill=C('w'), outline=C('k'))
    d.polygon([(x - 2, y0 + th + 3), (x + 4, y0 + th + 3), (x + 4, y0 + th + 8)], fill=C('w'), outline=C('k'))
    d.line([(x - 1, y0 + th + 3), (x + 3, y0 + th + 3)], fill=C('w'))
    draw_text(img, text, x, y, 'k', outline=None)


# ---------------------------------------------------------------- painted style
# Every sprite the scenes use is replaced by a form-shaded version (see painted_assets.py).
if PAINTED:
    import painted as _painted
    import painted_assets as _painted_assets
    from painted_assets import (person, kid, crowd_person, bill, cup, money_bag, cart, truck, TRUCK_WINDOW,  # noqa: F401
                                rocket, cloud, phone, check, briefcase, draw_stand)
    LEMON, COIN, HEART = _painted_assets.lemon_s(), _painted_assets.coin_s(), _painted_assets.heart_s()
