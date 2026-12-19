"""'painted' style: hand-shaded pixel art with hue-shifted ramps, sel-out outlines,
scene lighting and smooth skies (no colour limit).

Sprites are built from simple 3D volumes (spheres, cylinders, capsules) that are
lit from the top-left and quantised into 5-step colour ramps, so the shading
follows each shape. Faces and small details are then placed pixel by pixel.
Everything here is drawn at native resolution (one art pixel = one logical pixel).
"""
import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from pixel import W, H, GROUND, text_mask, dilate, hash01, prog, back_out, lerp, ease_out, clamp

OUTLINE = (30, 20, 42)
LIGHT = np.array([-0.55, -0.7, 0.45])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def ramp(base, cool=(46, 34, 92), warm=(255, 244, 206)):
    """5-step hue-shifted ramp: shadows drift cool/purple, highlights drift warm/yellow."""
    return [mix(base, cool, 0.62), mix(base, cool, 0.34), tuple(base), mix(base, warm, 0.35), mix(base, warm, 0.68)]


SKIN = [(112, 54, 70), (176, 92, 86), (228, 144, 108), (248, 188, 140), (255, 224, 182)]
HAIR = [(50, 26, 42), (88, 44, 44), (132, 72, 48), (172, 108, 64), (204, 146, 92)]
CAP = [(82, 20, 54), (144, 30, 60), (208, 52, 62), (242, 100, 74), (255, 160, 112)]
SHIRT = [(28, 30, 80), (40, 58, 134), (58, 100, 192), (100, 152, 234), (160, 206, 255)]
PANTS = [(24, 22, 54), (38, 40, 88), (56, 62, 122), (80, 90, 152), (112, 126, 182)]
SHOE = [(36, 22, 36), (66, 38, 46), (104, 62, 58), (140, 92, 76), (176, 128, 100)]
WOOD = [(64, 30, 44), (110, 56, 50), (158, 92, 58), (200, 134, 80), (234, 178, 114)]
LEMON = [(150, 82, 40), (206, 138, 32), (244, 194, 50), (255, 228, 98), (255, 248, 188)]
CLOTH = [(138, 132, 172), (184, 182, 210), (222, 222, 238), (244, 244, 250), (255, 255, 255)]
MONEY = [(26, 64, 60), (40, 106, 74), (70, 154, 86), (120, 198, 100), (184, 234, 142)]
GLASS = [(70, 104, 160), (110, 150, 200), (160, 198, 236), (206, 230, 250), (255, 255, 255)]
CLOUD = [(150, 156, 208), (186, 192, 230), (218, 224, 246), (242, 246, 253), (255, 255, 255)]
BLUSH = (240, 120, 122)
EYE = (34, 22, 44)
MOUTH = (110, 30, 56)
TONGUE = (236, 104, 116)


# ---------------------------------------------------------------- form-shading engine
class Volume:
    """A sprite under construction: per-pixel material (ramp) and light level 0..4."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.mat = np.full((h, w), -1, np.int16)
        self.lvl = np.zeros((h, w), np.int8)
        self.ramps = []
        self.yy, self.xx = np.mgrid[0:h, 0:w] + 0.5

    def _m(self, r):
        for i, x in enumerate(self.ramps):
            if x is r:
                return i
        self.ramps.append(r)
        return len(self.ramps) - 1

    def put(self, mask, r, lvl):
        self.mat[mask] = self._m(r)
        self.lvl[mask] = np.broadcast_to(lvl, mask.shape)[mask] if np.ndim(lvl) else lvl

    @staticmethod
    def level(nx, ny, nz, amb=0.3):
        d = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
        v = amb + (1 - amb) * np.clip(d, 0, 1)
        return np.clip(np.floor(v * 4.7), 1, 4).astype(np.int8)

    def ellipse(self, cx, cy, rx, ry, r, clip=None, flat=1.0):
        nx, ny = (self.xx - cx) / rx, (self.yy - cy) / ry
        r2 = nx * nx + ny * ny
        m = r2 <= 1
        if clip is not None:
            m &= clip(self.xx, self.yy)
        nz = np.sqrt(np.clip(1 - r2, 0, 1))
        self.put(m, r, self.level(nx * flat, ny * flat, nz))

    def box(self, x0, y0, x1, y1, r, roundx=0.85, roundy=0.3):
        cx, cy, hw, hh = (x0 + x1 + 1) / 2, (y0 + y1 + 1) / 2, (x1 - x0 + 1) / 2, (y1 - y0 + 1) / 2
        m = (self.xx >= x0) & (self.xx < x1 + 1) & (self.yy >= y0) & (self.yy < y1 + 1)
        nx, ny = (self.xx - cx) / hw * roundx, (self.yy - cy) / hh * roundy
        self.put(m, r, self.level(nx, ny, np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))))

    def capsule(self, p0, p1, rad, r):
        (x0, y0), (x1, y1) = p0, p1
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((self.xx - x0) * dx + (self.yy - y0) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
        px, py = self.xx - (x0 + t * dx), self.yy - (y0 + t * dy)
        nx, ny = px / rad, py / rad
        r2 = nx * nx + ny * ny
        self.put(r2 <= 1, r, self.level(nx, ny, np.sqrt(np.clip(1 - r2, 0, 1))))

    def finish(self, casters=(), outline=True, outline_col=None):
        """Ramp colours + cast shadows + sel-out inner lines + coloured outer outline."""
        solid = self.mat >= 0
        lvl = self.lvl.astype(np.int16).copy()
        mat = self.mat
        if casters:
            cid = [i for i, r in enumerate(self.ramps) if any(r is c for c in casters)]
            for k, drop in ((1, 2), (2, 1)):
                up = np.full_like(mat, -1)
                up[k:] = mat[:-k]
                hit = solid & np.isin(up, cid) & ~np.isin(mat, cid)
                lvl[hit] -= drop
        right = np.full_like(mat, -1); right[:, :-1] = mat[:, 1:]
        down = np.full_like(mat, -1); down[:-1] = mat[1:]
        seam = solid & (((right >= 0) & (right != mat)) | ((down >= 0) & (down != mat)))
        lvl[seam] -= 1
        lvl = np.clip(lvl, 0, 4)
        rgba = np.zeros((self.h + 2, self.w + 2, 4), np.uint8)
        table = np.array([r for r in self.ramps], np.uint8) if self.ramps else np.zeros((1, 5, 3), np.uint8)
        rgba[1:-1, 1:-1, :3][solid] = table[mat[solid], lvl[solid]]
        rgba[1:-1, 1:-1, 3][solid] = 255
        if outline:
            pm = np.pad(mat, 1, constant_values=-1)
            ps = pm >= 0
            ring = dilate(ps) & ~ps
            ys, xs = np.nonzero(ring)
            for y, x in zip(ys, xs):
                lit = False
                for dy, dx, side_lit in ((0, 1, True), (1, 0, True), (0, -1, False), (-1, 0, False)):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < ps.shape[0] and 0 <= xx < ps.shape[1] and ps[yy, xx]:
                        base = self.ramps[pm[yy, xx]][0]
                        lit = side_lit
                        break
                else:
                    base = OUTLINE
                rgba[y, x, :3] = outline_col if outline_col else mix(base, OUTLINE, 0.35 if lit else 0.75)
                rgba[y, x, 3] = 255
        return Image.fromarray(rgba, 'RGBA').copy()


def paint(im, pixels, ox=1, oy=1):
    """Hand-placed pixels [(x, y, rgb), ...] in volume coordinates (+1 for the outline border)."""
    a = im.load()
    for x, y, c in pixels:
        a[x + ox, y + oy] = tuple(c) + (255,)
    return im


# ---------------------------------------------------------------- the kid
SHOULDERS = ((11, 27), (25, 27))
ARMS = {  # (elbow, hand) for left and right arm
    'down': (((9, 33), (9, 38)), ((27, 33), (27, 38))),
    'wave': (((9, 33), (9, 38)), ((30, 20), (32, 12))),
    'cheer': (((7, 21), (6, 13)), ((29, 21), (30, 13))),
    'hold': (((9, 33), (14, 35)), ((27, 33), (22, 35))),
}


def _face(face):
    px = []
    e = lambda x, y, c=EYE: px.append((x, y, c))
    for ex in (14, 21):
        if face == 'wink' and ex == 14:
            for x, y in ((13, 17), (14, 16), (15, 16), (16, 17)):
                e(x, y)
            continue
        for y in (15, 16, 17):
            e(ex, y); e(ex + 1, y)
        e(ex, 15, (255, 255, 255))
    for x in (11, 12, 24, 25):
        e(x, 19, BLUSH)
    e(18, 18, SKIN[2])
    if face in ('grin', 'wink'):
        for x in range(15, 22):
            e(x, 20, MOUTH if x in (15, 21) else (255, 252, 244))
        for x in range(16, 21):
            e(x, 21, TONGUE if 17 <= x <= 19 else MOUTH)
        for x in range(17, 20):
            e(x, 22, MOUTH)
    elif face == 'o':
        for x, y in ((17, 20), (18, 20), (19, 20), (17, 21), (19, 21), (17, 22), (18, 22), (19, 22)):
            e(x, y, MOUTH)
        e(18, 21, TONGUE)
    else:
        e(15, 20, MOUTH); e(21, 20, MOUTH)
        for x in range(16, 21):
            e(x, 21, MOUTH)
    return px


@lru_cache(None)
def kid(pose='down', face='grin'):
    v = Volume(36, 48)
    v.box(12, 36, 16, 44, PANTS); v.box(20, 36, 24, 44, PANTS)
    v.ellipse(14, 45.5, 3.6, 2.2, SHOE); v.ellipse(22, 45.5, 3.6, 2.2, SHOE)
    (le, lh), (re, rh) = ARMS[pose]
    up = [s for s, (e, h) in zip('LR', ARMS[pose]) if h[1] < 26]
    back = [(SHOULDERS[0], le, lh)] if 'L' not in up else []
    back += [(SHOULDERS[1], re, rh)] if 'R' not in up else []
    v.box(10, 24, 26, 38, SHIRT, roundx=0.95, roundy=0.4)
    v.box(16, 21, 20, 25, SKIN)

    def arm(s, e, h):
        v.capsule(s, e, 2.7, SHIRT)
        v.capsule(e, h, 2.1, SKIN)
        v.ellipse(h[0], h[1], 2.5, 2.5, SKIN)
    for a in back:
        arm(*a)
    v.ellipse(8.6, 16.5, 2.2, 2.8, SKIN); v.ellipse(27.4, 16.5, 2.2, 2.8, SKIN)
    v.ellipse(18, 15, 9.8, 9.4, SKIN)
    v.ellipse(18, 12.5, 10.6, 8.4, HAIR, clip=lambda x, y: (y < 13) | ((np.abs(x - 18) >= 8) & (y < 18)))
    for bx in (12, 15.5, 19.5, 23.5):
        v.ellipse(bx, 12.6, 2.4, 1.9, HAIR)
    v.ellipse(18, 9.2, 9.8, 6.8, CAP, clip=lambda x, y: y <= 9)
    v.ellipse(18, 9.9, 9.4, 1.9, CAP, flat=0.5)
    v.ellipse(18, 5.6, 2.1, 1.6, LEMON)
    for s, e, h in [(SHOULDERS[0], le, lh)] * ('L' in up) + [(SHOULDERS[1], re, rh)] * ('R' in up):
        arm(s, e, h)
    return paint(v.finish(casters=(HAIR, CAP)), _face(face))


# ---------------------------------------------------------------- props
@lru_cache(None)
def bill():
    w, h = 26, 14
    a = np.zeros((h, w, 3), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    a[:] = MONEY[3]
    a[(xx + yy) > 26] = MONEY[2]
    a[(yy == 0) | (xx == 0)] = MONEY[4]
    a[(yy == h - 1) | (xx == w - 1)] = MONEY[1]
    a[(yy == 2) & (xx >= 2) & (xx <= w - 3)] = MONEY[1]
    a[(yy == h - 3) & (xx >= 2) & (xx <= w - 3)] = MONEY[2]
    oval = ((xx - 12.5) / 5) ** 2 + ((yy - 6.5) / 3.6) ** 2 <= 1
    a[oval] = MONEY[4]
    im = Image.fromarray(np.dstack([a, np.full((h, w), 255, np.uint8)]), 'RGBA')
    m = text_mask('$')
    for (ox, oy) in ((10, 3),):
        for y, x in zip(*np.nonzero(m)):
            im.putpixel((ox + x, oy + y), MONEY[0] + (255,))
    for cx, cy in ((3, 4), (21, 9)):
        im.putpixel((cx, cy), MONEY[1] + (255,)); im.putpixel((cx + 1, cy), MONEY[1] + (255,))
    return outline_img(im)


def outline_img(im, dark=0.8):
    a = np.array(im)
    s = np.pad(a[..., 3] > 0, 1)
    ring = dilate(s) & ~s
    out = np.zeros((a.shape[0] + 2, a.shape[1] + 2, 4), np.uint8)
    out[ring] = OUTLINE + (255,)
    inner = out[1:-1, 1:-1]
    inner[a[..., 3] > 0] = a[a[..., 3] > 0]
    return Image.fromarray(out, 'RGBA')


@lru_cache(None)
def lemon_sprite():
    v = Volume(14, 9)
    v.ellipse(7, 4.8, 5.6, 3.9, LEMON)
    v.ellipse(1.6, 4.8, 1.4, 1.1, LEMON); v.ellipse(12.4, 4.8, 1.4, 1.1, LEMON)     # pointed tips
    im = v.finish()
    return paint(im, [(8, 0, (96, 168, 72)), (9, 0, (70, 136, 60)), (10, 1, (70, 136, 60))], 1, 1)


SIGN_RAMPS = {'Y': LEMON, 'r': CAP, 'R': [(60, 12, 40), (112, 22, 50), (170, 36, 54), (214, 70, 64), (240, 120, 96)]}


@lru_cache(None)
def stand_parts(sign='LEMONADE', signc='Y', k=1.0):
    """(back, front) of the stand at scale k (1 = 132x112, 0.5 = 66x56).
    back = awning, posts and the shaded interior; front = the counter."""
    sc = lambda v: int(round(v * k))
    w, h = sc(132), sc(112)
    back = np.zeros((h, w, 4), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    wall = (xx >= sc(8)) & (xx <= sc(123)) & (yy >= sc(20)) & (yy <= sc(64))
    back[wall, :3] = mix(WOOD[0], (20, 14, 40), 0.25)
    back[wall & ((xx % max(3, sc(11))) == 0), :3] = mix(WOOD[0], (10, 6, 24), 0.5)
    back[wall & (yy <= sc(27)), :3] = mix(WOOD[0], (8, 4, 20), 0.6)       # occlusion under the awning
    back[wall, 3] = 255
    pw = max(3, sc(7))
    for px in (sc(5), sc(120)):
        for x in range(px, px + pw):
            n = (x - px - pw / 2 + 0.5) / (pw / 2)
            lv = int(np.clip(np.floor((0.3 + 0.7 * max(0, -n * 0.8 + 0.5)) * 4.7), 1, 4))
            back[sc(18):sc(66), x, :3] = WOOD[lv]
            back[sc(18):sc(66), x, 3] = 255
    sw = sc(12)
    for i, x0 in enumerate(range(0, w, sw)):
        r = LEMON if i % 2 == 0 else CLOTH
        for x in range(x0, min(x0 + sw, w)):
            u = (x - x0) / max(1, sw - 1)
            lv = 4 if u < 0.25 else 3 if u < 0.6 else 2
            back[sc(4):sc(20), x, :3] = r[lv]
            back[sc(4):sc(20), x, 3] = 255
            cy = sc(20) + sc(4) * math.sqrt(max(0.0, 1 - ((u - 0.5) / 0.5) ** 2))
            for y in range(sc(20), int(cy) + 1):
                back[y, x, :3] = r[max(1, lv - 1)]
                back[y, x, 3] = 255
        back[sc(17):sc(20), x0:x0 + sw, :3] = np.array(r[1], np.uint8)
    back[0:sc(4), :, :3] = WOOD[1]; back[0, :, :3] = WOOD[3]; back[0:sc(4), :, 3] = 255
    front = np.zeros((h, w, 4), np.uint8)
    L, R = sc(2), w - sc(2)
    front[sc(62):sc(65), L:R, :3] = WOOD[4]; front[sc(64), L:R, :3] = WOOD[3]
    front[sc(65):sc(70), L:R, :3] = WOOD[2]; front[sc(70) - 1, L:R, :3] = WOOD[1]
    front[sc(70):sc(72), sc(4):w - sc(4), :3] = WOOD[0]
    pl = max(5, sc(13))
    for i, x0 in enumerate(range(sc(4), w - sc(4), pl)):
        x1 = min(x0 + pl, w - sc(4))
        front[sc(72):h, x0:x1, :3] = WOOD[2]
        front[sc(72):h, x0, :3] = WOOD[3]
        front[sc(72):h, x1 - 1, :3] = WOOD[1]
        for g in range(5 if k >= 1 else 2):
            gx = x0 + 2 + int(hash01(i * 7 + g, 3) * max(1, x1 - x0 - 4))
            gy = sc(74) + int(hash01(i * 7 + g, 4) * sc(34))
            front[gy:gy + max(2, sc(3)), min(gx, x1 - 2), :3] = WOOD[1]
    front[h - max(3, sc(6)):h, sc(4):w - sc(4), :3] = (front[h - max(3, sc(6)):h, sc(4):w - sc(4), :3] * 0.78).astype(np.uint8)
    front[sc(62):h, L:R, 3] = 255
    front[sc(72):h, L:sc(4), 3] = 0; front[sc(72):h, w - sc(4):R, 3] = 0
    sl, sr = (sc(13), sc(119)) if k >= 1 else (3, w - 3)       # the small sign uses the full width so text fits
    front[sc(76):sc(101), sl:sr, :3] = WOOD[1]
    front[sc(78):sc(99), sl + 1:sr - 1, :3] = CLOTH[3]
    front[sc(78):sc(80), sl + 1:sr - 1, :3] = CLOTH[4]
    front[sc(96):sc(99), sl + 1:sr - 1, :3] = CLOTH[2]
    im_front = Image.fromarray(front, 'RGBA')
    shaded_text(im_front, sign, w // 2, (sc(78) + sc(99)) // 2, SIGN_RAMPS.get(signc, LEMON),
                scale=2 if k >= 1 else 1, outline=WOOD[0], shadow=None)
    return outline_img(Image.fromarray(back, 'RGBA')), outline_img(im_front)


def draw_stand(img, x, bottom, behind=None, sign='LEMONADE', signc='Y', k=1.0, props=True):
    back, front = stand_parts(sign, signc, k)
    ox, oy = int(x - back.width // 2), int(bottom - back.height)
    img.paste(back, (ox, oy), back)
    if behind:
        behind(img)
    img.paste(front, (ox, oy), front)
    if props and k >= 1:
        lem = lemon_sprite()
        for lx, ly in ((16, 53), (29, 53), (22, 47)):
            img.paste(lem, (ox + lx, oy + ly), lem)
        pitcher(img, ox + 104, oy + 63)


def local_shadow(img, cx, y, w, h=3, strength=0.75):
    """Soft contact shadow: two-step ellipse darkened toward a cool tint (in place)."""
    x0, y0, x1, y1 = int(cx - w / 2) - 1, int(y - h) - 1, int(cx + w / 2) + 2, int(y + h) + 2
    box = (max(x0, 0), max(y0, 0), min(x1, img.width), min(y1, img.height))
    if box[0] >= box[2] or box[1] >= box[3]:
        return
    a = np.array(img.crop(box)).astype(np.float32)
    yy, xx = np.mgrid[box[1]:box[3], box[0]:box[2]] + 0.5
    e = ((xx - cx) / (w / 2)) ** 2 + ((yy - y) / h) ** 2
    m = np.where(e <= 0.45, 1.0, np.where(e <= 1, 0.55, 0.0))[..., None] * strength
    a = a * (1 - m) + (a * 0.45 + np.array([40, 46, 96]) * 0.55) * m
    img.paste(Image.fromarray(a.astype(np.uint8)), box[:2])


def pitcher(img, x, y):
    d = ImageDraw.Draw(img)
    d.rectangle([x, y - 16, x + 11, y - 1], fill=GLASS[2], outline=OUTLINE)
    d.rectangle([x + 1, y - 10, x + 10, y - 2], fill=LEMON[3])
    d.rectangle([x + 7, y - 10, x + 10, y - 2], fill=LEMON[2])
    d.line([(x + 2, y - 14), (x + 2, y - 3)], fill=GLASS[4])
    d.line([(x + 12, y - 13), (x + 14, y - 13), (x + 14, y - 5), (x + 12, y - 5)], fill=OUTLINE)


# ---------------------------------------------------------------- shaded text
def shaded_text(img, s, x, y, r, scale=1, outline=OUTLINE, shadow=OUTLINE, anchor='mm'):
    m = text_mask(s)
    if scale > 1:
        m = m.repeat(scale, 0).repeat(scale, 1)
    m = np.pad(m, 1)
    h, w = m.shape
    x0 = int(x - {'l': 0, 'm': w // 2, 'r': w}[anchor[0]])
    y0 = int(y - {'t': 0, 'm': h // 2, 'b': h}[anchor[1]])
    rgba = np.zeros((h + 1, w + 1, 4), np.uint8)
    o = dilate(m)
    if shadow:
        rgba[1:, 1:][o] = shadow + (255,)
    if outline:
        rgba[:h, :w][o] = outline + (255,)
    rows = np.arange(h)[:, None]
    band = np.clip(((rows - 1) / max(1, h - 3) * 3).astype(int), 0, 2)          # top light -> bottom dark
    cols = np.array([r[4], r[3], r[2]], np.uint8)[band[:, 0]]
    fill = np.broadcast_to(cols[:, None, :], (h, w, 3))
    rgba[:h, :w, :3][m] = fill[m]
    rgba[:h, :w, 3][m] = 255
    im = Image.fromarray(rgba, 'RGBA')
    img.paste(im, (x0, y0), im)


# ---------------------------------------------------------------- town
HOUSES = [(-6, 40, 58, (226, 186, 150), (176, 52, 66)), (36, 36, 76, (150, 186, 222), (92, 64, 96)),
          (74, 36, 52, (234, 160, 140), (66, 84, 150)), (112, 32, 84, (180, 214, 166), (176, 52, 66)),
          (146, 40, 62, (244, 222, 160), (92, 64, 96))]
SKY_TOP, SKY_BOT = (72, 128, 222), (188, 222, 248)
SUN = (14, 44)


SKY_BANDS = [(58, 96, 200), (70, 116, 214), (86, 138, 226), (106, 160, 234), (130, 182, 240),
             (156, 202, 244), (182, 220, 248), (204, 232, 250)]
GLOW = [(255, 250, 222), (255, 238, 186), (252, 226, 170)]       # sun core, rim, inner halo


def pixel_sky(h, bands=SKY_BANDS):
    """Flat colour bands, each seam softened by two rows of ordered dither (no smooth gradients)."""
    a = np.zeros((h, W, 3), np.uint8)
    edges = np.linspace(0, h, len(bands) + 1).astype(int)
    xs = np.arange(W)
    for i, c in enumerate(bands):
        a[edges[i]:edges[i + 1]] = c
        if i:
            y = edges[i]
            prev = bands[i - 1]
            a[y, xs % 2 == 0] = prev                     # 50% checker row
            a[y + 1, xs % 4 == 1] = prev                 # 25% row
            if y - 1 >= 0:
                a[y - 1, xs % 4 == 3] = c                # 25% row reaching up
    return a


def sun_glow(a, cx, cy):
    """Stepped halo rings around the sun, each ring a lighter flat tint of the sky behind it."""
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    r = np.hypot(xx - cx, yy - cy)
    for rad, amt in ((40, 0.12), (30, 0.24), (21, 0.38)):
        ring = r < rad
        edge = ring & (r >= rad - 1.5) & ((xx + yy) % 2 == 0)       # dithered ring edge
        a[ring & ~edge] = (a[ring & ~edge] * (1 - amt) + np.array(GLOW[2]) * amt).astype(np.uint8)
    a[r < 11] = GLOW[1]
    a[r < 9] = GLOW[0]
    a[(r < 9) & (r >= 7.5) & (xx - cx > 2) & (yy - cy > 2)] = GLOW[1]     # shaded lower-right rim
    return a


HOT_BANDS = [(176, 52, 66), (206, 70, 62), (228, 94, 60), (240, 120, 66), (248, 146, 78), (252, 170, 94),
             (255, 192, 114), (255, 212, 138)]


@lru_cache(None)
def town_bg(heat_q=0, sun=True):
    heat = heat_q / 10
    bands = [mix(c, hcol, heat) for c, hcol in zip(SKY_BANDS, HOT_BANDS)]
    a = np.zeros((H, W, 3), np.uint8)
    a[:183] = pixel_sky(183, bands)
    if sun:
        a[:183] = sun_glow(a[:183], *SUN)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    # far skyline, faded into the sky (atmospheric perspective)
    for i in range(14):
        x = i * 13 - 6
        hgt = 26 + int(hash01(i, 40) * 30)
        col = mix((112, 138, 196), SKY_BOT, 0.45)
        d.rectangle([x, 182 - hgt - 10, x + 11, 182], fill=col)
        d.line([(x, 182 - hgt - 10), (x, 182)], fill=mix(col, (255, 244, 220), 0.25))
        for wy in range(182 - hgt - 6, 176, 6):
            if hash01(i * 31 + wy, 41) > 0.5:
                d.point((x + 3 + int(hash01(wy, i) * 5), wy), fill=mix(col, (255, 240, 200), 0.4))
    for x, w, h, col, roof in HOUSES:
        house(d, x, w, h, col, roof)
    # sidewalk + curb
    d.rectangle([0, 182, W, 191], fill=(206, 202, 218))
    for x in range(0, W, 14):
        d.line([(x, 182), (x, 191)], fill=(156, 152, 182))
        d.line([(x + 1, 182), (x + 1, 191)], fill=(228, 226, 238))
    d.line([(0, 182), (W, 182)], fill=(130, 126, 160))
    d.rectangle([0, 192, W, GROUND], fill=(132, 130, 166))
    d.line([(0, 192), (W, 192)], fill=(176, 174, 206))
    # grass: light-to-dark depth, blades with lit tips, a few flowers
    g = np.array(img).astype(np.float32)
    t = np.linspace(0, 1, H - GROUND - 1)[:, None]
    g[GROUND + 1:] = ((1 - t) * np.array([132, 204, 96]) + t * np.array([62, 140, 86]))[:, None, :]
    g[GROUND + 1:GROUND + 4] *= 0.72
    img = Image.fromarray(g.astype(np.uint8))
    d = ImageDraw.Draw(img)
    for i in range(420):
        x = int(hash01(i, 50) * W)
        y = GROUND + 4 + int(hash01(i, 51) ** 1.3 * (H - GROUND - 6))
        depth = (y - GROUND) / (H - GROUND)
        dark = mix((56, 128, 72), (34, 92, 66), depth)
        d.line([(x, y), (x, y - 2)], fill=dark)
        d.point((x + (1 if i % 2 else -1), y - 2), fill=mix((176, 226, 120), (120, 190, 98), depth))
    for i in range(10):
        x, y = int(hash01(i, 55) * W), GROUND + 10 + int(hash01(i, 56) * 100)
        c = (255, 236, 120) if i % 2 else (250, 250, 255)
        d.point([(x, y), (x - 1, y + 1), (x + 1, y + 1), (x, y + 2)], fill=c)
        d.point((x, y + 1), fill=(240, 150, 60))
    return img


def house(d, x, w, h, col, roof):
    r = ramp(col)
    rr = ramp(roof)
    top = 182 - h
    d.polygon([(x + w, top), (x + w + 5, top - 3), (x + w + 5, 182), (x + w, 182)], fill=r[1])      # side wall
    d.rectangle([x, top, x + w, 182], fill=r[2])
    d.line([(x, top), (x, 182)], fill=r[3]); d.line([(x + 1, top), (x + 1, 182)], fill=r[3])
    d.rectangle([x, 176, x + w, 182], fill=r[1])                                                  # ground occlusion
    d.rectangle([x, top, x + w, top + 2], fill=r[1])                                              # eave shadow
    apex = (x + w // 2, top - 15)
    d.polygon([(x - 4, top + 1), apex, (x + w // 2, top + 1)], fill=rr[3])
    d.polygon([(x + w // 2, top + 1), apex, (x + w + 6, top - 2), (x + w + 6, top + 1)], fill=rr[1])
    for k, yy in enumerate(range(top - 12, top, 3)):
        f = (yy - apex[1]) / 15
        xl, xr = apex[0] - (w // 2 + 4) * f, apex[0] + (w // 2 + 6) * f
        d.line([(xl, yy), (apex[0], yy)], fill=rr[2])
        d.line([(apex[0], yy), (xr, yy)], fill=rr[0])
    d.line([(x - 4, top + 1), apex], fill=rr[4])
    for wy in range(top + 7, 160, 15):
        for wx in range(x + 6, x + w - 8, 12):
            window(d, wx, wy, r)
    dx = x + w // 2 - 4
    d.rectangle([dx - 1, 167, dx + 9, 182], fill=r[3])
    d.rectangle([dx, 168, dx + 8, 182], fill=WOOD[1])
    d.line([(dx, 168), (dx, 182)], fill=WOOD[2])
    d.point((dx + 6, 175), fill=LEMON[3])


def window(d, x, y, r):
    d.rectangle([x - 1, y - 1, x + 7, y + 8], fill=r[4])
    for yy in range(y, y + 8):
        d.line([(x, yy), (x + 6, yy)], fill=mix(GLASS[0], GLASS[3], (yy - y) / 7))
    d.line([(x + 1, y + 5), (x + 4, y + 2)], fill=GLASS[4])
    d.line([(x + 3, y), (x + 3, y + 7)], fill=r[3]); d.line([(x, y + 4), (x + 6, y + 4)], fill=r[3])
    d.line([(x - 1, y + 9), (x + 7, y + 9)], fill=r[4]); d.line([(x - 1, y + 10), (x + 7, y + 10)], fill=r[0])


# Cloud tones, light to dark: lit top, shaded side + curl lines, underside band, flat base shelf.
# No outline: like classic pixel-art skies, the cloud is defined by white against blue.
CLOUD_TONES = ((250, 252, 255), (218, 236, 252), (184, 218, 248), (156, 202, 244))
STORM_TONES = ((178, 184, 206), (140, 148, 176), (110, 118, 150), (88, 96, 128))


def puffy(w, tones=CLOUD_TONES, seed=0):
    """Cumulus in the classic pixel-art style: round puffs of different sizes on one flat base shelf,
    lit top-left with a hard edge, the lower-right half in pale shade, each puff's lower curve shaded, and
    short curl lines where a front puff overlaps the one behind it. The cluster is asymmetric
    (tallest puff left of centre) and the shelf trails off to the right. w is the puff span in pixels."""
    n = 3 + int(hash01(1, seed) * 2) + (w > 40)
    peak = 0.36 + 0.14 * hash01(2, seed)                              # where the tallest puff sits
    puffs = []
    for k in range(n):
        u = (k + 0.5) / n + (hash01(k, seed + 3) - 0.5) * 0.1
        rr = w * (0.12 + 0.15 * max(0.0, 1 - abs(u - peak) * 1.9)) * (0.85 + 0.3 * hash01(k, seed + 5))
        puffs.append((u * w, -rr * (0.55 + 0.25 * hash01(k, seed + 9)), rr))   # base line is y = 0
    x0 = min(cx - rr for cx, cy, rr in puffs) - 1
    x1 = max(cx + rr for cx, cy, rr in puffs) + 4
    y0 = min(cy - rr for cx, cy, rr in puffs) - 1
    cw, ch = int(math.ceil(x1 - x0)), int(math.ceil(-y0))
    yy, xx = np.mgrid[0:ch, 0:cw] + 0.5
    xx, yy = xx + x0, yy + y0                                          # back to cloud coordinates
    puffs.sort(key=lambda p: -p[2])                                   # big puffs behind, small ones in front
    tone = np.full((ch, cw), -1)
    for cx, cy, rr in puffs:
        d = np.hypot(xx - cx, yy - cy) / rr
        inside = d <= 1
        lit = ((xx - cx) * -0.5 + (yy - cy) * -0.87) / rr > 0.12
        curl = inside & (d > 1 - 1.2 / rr) & (yy < cy) & (xx < cx + rr * 0.2) & (tone >= 0)
        belly = inside & ((yy - cy) / rr > 0.22 - 0.3 * (xx - cx) / rr)   # each puff's own lower curve, deeper on the right
        tone = np.where(inside, np.where(belly, 2, np.where(lit, 0, 1)), tone)
        tone = np.where(curl, 1, tone)
    shelf = (xx > x0 + 3) & (xx < x1 - 1) & (yy > -1.2)              # one thin base line trailing right
    tone = np.where(shelf, 3, tone)
    rgba = np.zeros((ch, cw, 4), np.uint8)
    solid = tone >= 0
    rgba[solid, :3] = np.array(tones, np.uint8)[tone[solid]]
    rgba[solid, 3] = 255
    return Image.fromarray(rgba, 'RGBA')


@lru_cache(None)
def cloud(w, seed=0, far=False):
    """White daytime cumulus; far clouds fade into the sky."""
    im = puffy(w, CLOUD_TONES, seed)
    if far:                                                          # atmospheric fade into the sky
        a = np.array(im)
        a[..., :3] = (a[..., :3] * 0.6 + np.array(SKY_BANDS[4]) * 0.4).astype(np.uint8)
        im = Image.fromarray(a, 'RGBA')
    return im


FAR_CLOUDS = [(10, 38, 22), (64, 46, 18), (122, 40, 24), (172, 62, 20), (40, 80, 20), (150, 96, 22)]
NEAR_CLOUDS = [(26, 58, 48), (120, 72, 40), (196, 40, 36)]      # kept in the open sky above the stand


def clouds(img, t):
    for i, (bx, y, w) in enumerate(FAR_CLOUDS):
        c = cloud(w, i, True)
        x = (bx + t * 1.2) % (W + 60) - 30
        img.paste(c, (int(x - c.width // 2), int(y - c.height // 2)), c)
    for i, (bx, y, w) in enumerate(NEAR_CLOUDS):
        c = cloud(w, 10 + i)
        x = (bx + t * 3.0) % (W + 90) - 45
        img.paste(c, (int(x - c.width // 2), int(y - c.height // 2)), c)


def ground_shadow(img, cx, y, w, h, strength=0.7):
    a = np.array(img).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    m = np.clip(1 - (((xx - cx) / (w / 2)) ** 2 + ((yy - y) / h) ** 2), 0, 1)
    m = np.where(m > 0, 0.45 + 0.55 * (m > 0.35), 0)[..., None] * strength
    tint = np.array([40, 46, 96], np.float32)
    a = a * (1 - m) + (a * 0.45 + tint * 0.55) * m
    return Image.fromarray(a.astype(np.uint8))


def sparkle(img, x, y, t, col=(255, 244, 190)):
    d = ImageDraw.Draw(img)
    s = 3 if int(t * 10) % 2 else 2
    d.line([(x - s, y), (x + s, y)], fill=col); d.line([(x, y - s), (x, y + s)], fill=col)
    d.point((x, y), fill=(255, 255, 255))


# ---------------------------------------------------------------- hook scene
def s_hook(img, t):
    img.paste(town_bg())
    clouds(img, t)
    hop = -int(5 * math.sin(math.pi * prog(t, 5.1, 5.35)))
    shadowed = ground_shadow(img, 90, GROUND + 3, 150 - abs(hop) * 4, 5)
    img.paste(shadowed)
    big = 2.42 <= t < 3.6
    bob = int(t * 3) % 2
    face = 'wink' if 6.3 <= t < 7.6 else 'grin'

    def behind(im):
        mascot = os.environ.get('MASCOT') == 'sprout'
        if mascot:   # the channel mascot (scenes.kid is the lip-synced Sprout adapter)
            import scenes
            k = scenes.kid('cheer' if big else 'wave', face).hi
        else:
            k = kid('cheer' if big else 'wave', face)
        kx, ky = 90 - k.width // 2, (106 if mascot else 104) + bob + hop
        im.paste(k, (kx, ky), k)
        b = bill()
        sway = round(math.sin(t * 6))
        if mascot:   # floats over the leaves when cheering, otherwise beside the waving hand
            bx, by = (kx + 20 - b.width // 2, ky + 9 - b.height) if big else (kx + 30, ky + 22 - b.height)
        elif big:    # held overhead with both hands
            bx, by = kx + 19 - b.width // 2, ky + 12 - b.height
        else:        # pinched by the corner in the raised hand
            bx, by = kx + 30, ky + 15 - b.height
        im.paste(b, (bx + sway, by), b)
    draw_stand(img, 90, GROUND + 2 + hop, behind=behind)

    shaded_text(img, 'HOW TO:', 90, 57, CLOTH)
    full = '$20 > $100K'
    m = text_mask(full)
    fw = m.shape[1] * 2 + 2
    x0 = 90 - fw // 2
    if t >= 0.9:
        dy = round(10 * (1 - back_out(prog(t, 0.9, 1.1))))
        shaded_text(img, '$20', x0, 74 + dy, CLOTH, scale=2, anchor='lm')
    if t >= 2.42:
        dy = round(10 * (1 - back_out(prog(t, 2.42, 2.62))))
        shaded_text(img, '> $100K', x0 + fw, 74 + dy, LEMON, scale=2, anchor='rm')
    if 2.42 <= t < 4.5:
        for i in range(6):
            sparkle(img, 20 + hash01(i, 1) * 140, 64 + hash01(i, 2) * 24, t + i * 0.13)


# ---------------------------------------------------------------- HUD
def coin(size=13):
    v = Volume(size, size)
    v.ellipse(size / 2, size / 2, size / 2 - 0.2, size / 2 - 0.2, LEMON)
    im = v.finish()
    d = ImageDraw.Draw(im)
    c = size // 2 + 1
    d.ellipse([c - 3, c - 3, c + 3, c + 3], outline=LEMON[1])
    return im


COIN = None


def hud(img, t, value, trend, step, lt=1.0):
    global COIN
    if COIN is None:
        COIN = coin()
    if step:
        by = int(lerp(40, 52, back_out(prog(lt, 0.05, 0.3))))
        a = np.array(img)
        for yy in range(by, by + 12):
            a[yy, 66:115] = mix(LEMON[3], LEMON[1], (yy - by) / 11)
        a[by, 66:115] = OUTLINE; a[by + 11, 66:115] = OUTLINE; a[by:by + 12, 66] = OUTLINE; a[by:by + 12, 114] = OUTLINE
        a[by + 1, 67:114] = LEMON[4]
        img.paste(Image.fromarray(a))
        m = text_mask(f'STEP {step}')
        ys, xs = np.nonzero(m)
        ox_, oy_ = 90 - m.shape[1] // 2, by + 3
        for y_, x_ in zip(ys, xs):
            img.putpixel((ox_ + x_, oy_ + y_), (60, 30, 44))
    a = np.array(img)
    x0, y0, x1, y1 = 18, 20, 162, 46
    a[y0 + 2:y1 + 3, x0 + 1:x1 + 2] = (a[y0 + 2:y1 + 3, x0 + 1:x1 + 2] * 0.5).astype(np.uint8)
    for yy in range(y0, y1 + 1):
        a[yy, x0:x1 + 1] = mix((44, 50, 96), (18, 20, 46), (yy - y0) / (y1 - y0))
    a[y0, x0:x1 + 1] = OUTLINE; a[y1, x0:x1 + 1] = OUTLINE
    a[y0:y1 + 1, x0] = OUTLINE; a[y0:y1 + 1, x1] = OUTLINE
    a[y0 + 1, x0 + 1:x1] = (90, 100, 160)
    a[y1 - 1, x0 + 1:x1] = (12, 12, 30)
    img.paste(Image.fromarray(a))
    img.paste(COIN, (x0 + 7, (y0 + y1) // 2 - COIN.height // 2 + 1), COIN)
    r = MONEY if trend > 0 else CAP if trend < 0 else LEMON if value >= 100000 else CLOTH
    shaded_text(img, f'${value:,}', 98, (y0 + y1) // 2 + 1, r, scale=2)
    if value >= 100000 and trend == 0:
        sparkle(img, x1 - 4, y0 + 2, t); sparkle(img, x0 + 30, y1 - 2, t + 0.3)
