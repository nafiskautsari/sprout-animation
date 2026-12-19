"""Painted-style replacements for every sprite and background the scenes use.

pixel.py swaps these in when PIXEL_STYLE=painted, so the scenes keep their
timing and layout while every asset is redrawn with form shading. Sprites that
scenes draw at scale 2 come with a `.hi` version drawn natively at double
detail, so the whole video keeps one pixel size.
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from pixel import W, H, GROUND, C, text_mask, hash01, prog, lerp, clamp
from painted import (Volume, paint, puffy, STORM_TONES, mix, ramp, outline_img, shaded_text, pixel_sky, sun_glow, cloud as soft_cloud,
                     lemon_sprite, local_shadow, stand_parts, town_bg as painted_town, clouds as painted_clouds,
                     SKIN, HAIR, CAP, SHIRT, PANTS, SHOE, WOOD, LEMON, CLOTH, MONEY, GLASS, CLOUD,
                     OUTLINE, BLUSH, EYE, MOUTH, TONGUE, SKY_BANDS)

STEEL = [(40, 44, 78), (74, 82, 122), (118, 128, 168), (168, 178, 210), (220, 228, 244)]
MOONR = [(52, 54, 92), (86, 90, 132), (124, 130, 170), (164, 170, 204), (204, 210, 234)]
STORM = [(44, 42, 74), (70, 72, 108), (100, 106, 144), (136, 144, 180), (176, 184, 214)]
PURPLE = ramp((128, 84, 206))
TOPHAT = [(14, 10, 22), (30, 24, 44), (52, 44, 70), (80, 72, 100), (112, 104, 132)]
SWEAT = (150, 214, 255)


def _ramp_for(key, kind):
    if kind == 'skin':
        return SKIN if key == 's' else ramp(C(key), cool=(80, 36, 70), warm=(255, 230, 190))
    if kind == 'shirt' and key in ('w', 'l'):
        return CLOTH
    if kind == 'shirt' and key == 'b':
        return SHIRT
    if kind == 'pants' and key == 'B':
        return PANTS
    if kind == 'hair' and key == 'h':
        return HAIR
    base = C(key)
    if kind == 'hair' and sum(base) < 120:
        base = (46, 38, 58)
    return ramp(base)


ARMS = {
    'idle': (((9, 33), (9, 38)), ((27, 33), (27, 38))),
    'wave': (((9, 33), (9, 38)), ((30, 20), (32, 12))),
    'cheer': (((7, 21), (6, 13)), ((29, 21), (30, 13))),
    'hold': (((9, 33), (14, 35)), ((27, 33), (22, 35))),
    'point': (((9, 33), (9, 38)), ((30, 27), (34, 26))),
    'walk0': (((9, 33), (8, 37)), ((27, 33), (28, 35))),
    'walk1': (((9, 33), (10, 35)), ((27, 33), (26, 37))),
}
SHOULDERS = ((11, 27), (25, 27))
Y = 8          # head-room above the head for top hats


def _face_l(face, sweat):
    px = []
    e = lambda x, y, c=EYE: px.append((x, y + Y, c))
    for ex in (14, 21):
        if face == 'wink' and ex == 14:
            for x, y in ((13, 17), (14, 16), (15, 16), (16, 17)):
                e(x, y)
            continue
        if face == 'money':
            for y in (15, 16, 17):
                e(ex, y, MONEY[3]); e(ex + 1, y, MONEY[2])
            e(ex, 15, MONEY[4])
            continue
        for y in (15, 16, 17):
            e(ex, y); e(ex + 1, y)
        e(ex, 15, (255, 255, 255))
    if face == 'money':                     # monocle
        for x, y in ((20, 14), (21, 14), (22, 14), (23, 15), (23, 16), (23, 17), (22, 18), (21, 18), (20, 18), (19, 17), (19, 16), (19, 15)):
            e(x, y, LEMON[3])
    if face in ('grin', 'wink', 'money'):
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
    elif face == 'sad':
        for x in range(16, 21):
            e(x, 20, MOUTH)
        e(15, 21, MOUTH); e(21, 21, MOUTH)
    elif face == 'tongue':
        for x in range(15, 22):
            e(x, 20, MOUTH)
        for x in range(16, 21):
            e(x, 21, MOUTH if x in (16, 20) else TONGUE)
        e(17, 22, TONGUE); e(18, 22, TONGUE); e(18, 23, TONGUE)
    else:
        e(15, 20, MOUTH); e(21, 20, MOUTH)
        for x in range(16, 21):
            e(x, 21, MOUTH)
    if sweat:
        for x, y, c in ((29, 8, SWEAT), (29, 9, SWEAT), (28, 10, SWEAT), (29, 10, SWEAT), (30, 10, (90, 150, 220)), (29, 11, (90, 150, 220))):
            e(x, y, c)
    return px


def _face_s(face, sweat):
    px = []
    e = lambda x, y, c=EYE: px.append((x, y, c))
    ey = 8 + Y // 2
    eye = MONEY[3] if face == 'money' else EYE
    if face == 'wink':
        e(6, ey + 1); e(7, ey)
    else:
        e(7, ey, eye); e(7, ey + 1, eye)
    e(10, ey, eye); e(10, ey + 1, eye)
    my = ey + 3
    if face in ('grin', 'wink', 'money'):
        e(8, my, MOUTH); e(9, my, (255, 250, 240)); e(10, my, MOUTH); e(9, my + 1, TONGUE)
    elif face == 'o':
        e(9, my, MOUTH); e(9, my + 1, MOUTH)
    elif face == 'sad':
        e(8, my + 1, MOUTH); e(9, my, MOUTH); e(10, my + 1, MOUTH)
    elif face == 'tongue':
        e(8, my, MOUTH); e(9, my, MOUTH); e(10, my, MOUTH); e(9, my + 1, TONGUE)
    else:
        e(8, my, MOUTH); e(9, my + 1, MOUTH); e(10, my, MOUTH)
    if sweat:
        e(15, ey - 3, SWEAT); e(15, ey - 2, SWEAT)
    return px


@lru_cache(None)
def _person(skin, hair, shirt, pants, hat, hatc, pose, face, step, sweat, helmet, suit, mustache, k):
    sk, hr, sh, pa = _ramp_for(skin, 'skin'), _ramp_for(hair, 'hair'), _ramp_for(shirt, 'shirt'), _ramp_for(pants, 'pants')
    v = Volume(int(math.ceil(36 * k)), int(math.ceil((48 + Y) * k)))
    E = lambda cx, cy, rx, ry, r, clip=None, flat=1.0: v.ellipse(
        cx * k, (cy + Y) * k, max(rx * k, 0.8), max(ry * k, 0.8), r,
        clip=(lambda x, y: clip(x / k, y / k - Y)) if clip else None, flat=flat)
    B = lambda x0, y0, x1, y1, r, **kw: v.box(int(round(x0 * k)), int(round((y0 + Y) * k)),
                                             int(round((x1 + 1) * k)) - 1, int(round((y1 + 1 + Y) * k)) - 1, r, **kw)
    P = lambda p: (p[0] * k, (p[1] + Y) * k)
    lift = {'walk': 2, 'run': 3}.get(pose, 0)
    la, ra = (lift, 0) if step % 2 else (0, lift)
    B(12, 36, 16, 44 - la, pa); B(20, 36, 24, 44 - ra, pa)
    E(14, 45.5 - la, 3.6, 2.2, SHOE); E(22, 45.5 - ra, 3.6, 2.2, SHOE)
    arm_key = {'walk': 'walk%d' % (step % 2), 'run': 'walk%d' % (step % 2)}.get(pose, pose)
    arms = ARMS.get(arm_key, ARMS['idle'])
    up = [i for i, (e_, h_) in enumerate(arms) if h_[1] < 26]
    B(10, 24, 26, 38, sh, roundx=0.95, roundy=0.4)
    B(16, 21, 20, 25, sk)

    def arm(i):
        (e_, h_) = arms[i]
        v.capsule(P(SHOULDERS[i]), P(e_), max(2.7 * k, 1.2), sh)
        v.capsule(P(e_), P(h_), max(2.1 * k, 1.0), sk)
        E(h_[0], h_[1], 2.5, 2.5, sk)
    for i in (0, 1):
        if i not in up:
            arm(i)
    E(8.6, 16.5, 2.2, 2.8, sk); E(27.4, 16.5, 2.2, 2.8, sk)
    E(18, 15, 9.8, 9.4, sk)
    if hat == 'cap':
        hc = {'r': CAP, 'g': ramp((70, 170, 90))}.get(hatc, ramp(C(hatc)))
        E(18, 12.5, 10.6, 8.4, hr, clip=lambda x, y: (y < 13) | ((np.abs(x - 18) >= 8) & (y < 18)))
        for bx in (12, 15.5, 19.5, 23.5):
            E(bx, 12.6, 2.4, 1.9, hr)
        E(18, 9.2, 9.8, 6.8, hc, clip=lambda x, y: y <= 9)
        E(18, 9.9, 9.4, 1.9, hc, flat=0.5)
        E(18, 5.6, 2.1, 1.6, LEMON)
        casters = (hr, hc)
    elif hat == 'tophat':
        E(18, 12.5, 10.6, 8.4, hr, clip=lambda x, y: (y < 13) | ((np.abs(x - 18) >= 8) & (y < 18)))
        B(12, -6, 24, 6, TOPHAT, roundx=0.9, roundy=0.2)
        B(12, 2, 24, 4, CAP, roundx=0.9, roundy=0.2)
        E(18, 7, 12.5, 1.9, TOPHAT, flat=0.5)
        casters = (hr, TOPHAT)
    else:
        E(18, 12, 10.6, 8.6, hr, clip=lambda x, y: (y < 12.5) | ((np.abs(x - 18) >= 8) & (y < 18)))
        for bx in (11.5, 15, 19, 22.5, 25):
            E(bx, 12.4, 2.5, 2.0, hr)
        casters = (hr,)
    if mustache:
        E(15.5, 19.6, 2.6, 1.3, hr); E(20.5, 19.6, 2.6, 1.3, hr)
    for i in up:
        arm(i)
    im = v.finish(casters=casters)
    px = _face_l(face, sweat) if k >= 1 else _face_s(face, sweat)
    if suit and k >= 1:
        px += [(x, y + Y, CLOTH[3]) for x, y in ((16, 24), (17, 25), (20, 24), (19, 25))]
        px += [(18, y + Y, CAP[2 if y < 28 else 1]) for y in range(25, 31)]
    elif suit:
        px += [(9, 13 + Y // 2 + d, CAP[2]) for d in range(3)]
    if mustache and k >= 1:
        px = [p for p in px if not (19 <= p[1] - Y <= 20 and 15 <= p[0] <= 21 and p[2] == MOUTH)]
    paint(im, [(x, y, c) for x, y, c in px if 0 <= x < v.w and 0 <= y < v.h])
    if helmet:
        hl = Image.new('RGBA', im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(hl)
        cx, cy, r = (19 * k, (13 + Y) * k, 17 * k) if hat == 'tophat' else (19 * k, (16 + Y) * k, 14.2 * k)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(170, 220, 255, 60), outline=(214, 236, 255, 235))
        d.arc([cx - r + 2 * k, cy - r + 2 * k, cx + r - 2 * k, cy + r - 2 * k], 200, 250, fill=(255, 255, 255, 230),
              width=max(1, int(k * 2)))
        im.alpha_composite(hl)
    bbox = im.getbbox()
    return im.crop((0, bbox[1], im.width, im.height)) if bbox else im


def person(skin='s', hair='h', shirt='b', pants='B', hat=None, hatc='r', pose='idle', face='happy', step=0,
           sweat=False, helmet=False, blush=False, suit=False, mustache=False):
    args = (skin, hair, shirt, pants, hat, hatc, pose, face, step % 2, sweat, helmet, suit, mustache)
    lo = _person(*args, 0.5)
    if not hasattr(lo, 'hi'):
        lo.hi = _person(*args, 1.0)
    return lo


def kid(pose='idle', face='happy', step=0, helmet=False, sweat=False):
    return person('s', 'h', 'b', 'B', hat='cap', hatc='r', pose=pose, face=face, step=step, helmet=helmet, sweat=sweat)


SKINS = ['s', 'S', (170, 108, 72), (120, 76, 52), (236, 176, 128)]
SHIRTS = ['r', 'o', 'g', 'u', 'p', 'c', 'y', 'w', 'b', 'G']
HAIRS = ['h', 'H', 'k', 'Y', 'o', 'e']
PANTS_ = ['B', 'K', 'N', 'E', 'G']


def crowd_person(i, **kw):
    f = lambda salt, seq: seq[int(hash01(i, salt) * len(seq))]
    return person(f(1, SKINS), f(2, HAIRS), f(3, SHIRTS), f(4, PANTS_), **kw)


# ---------------------------------------------------------------- small props
def _vol_sprite(w, h, build, outline=True, px=()):
    v = Volume(w, h)
    build(v)
    return paint(v.finish(outline=outline), list(px))


@lru_cache(None)
def lemon_s():
    return _vol_sprite(10, 7, lambda v: (v.ellipse(5, 3.6, 4.0, 2.9, LEMON), v.ellipse(0.9, 3.6, 1.0, 0.9, LEMON),
                                         v.ellipse(9.1, 3.6, 1.0, 0.9, LEMON)),
                       px=[(6, 0, (96, 168, 72)), (7, 0, (70, 136, 60))])


@lru_cache(None)
def coin_s():
    im = _vol_sprite(8, 8, lambda v: v.ellipse(4, 4, 3.9, 3.9, LEMON))
    paint(im, [(4, 3, LEMON[1]), (4, 4, LEMON[1]), (4, 5, LEMON[1]), (5, 3, LEMON[4])])
    return im


@lru_cache(None)
def heart_s():
    def b(v):
        v.ellipse(2.6, 2.6, 2.6, 2.4, CAP); v.ellipse(6.4, 2.6, 2.6, 2.4, CAP)
        m = (v.yy >= 2.5) & (np.abs(v.xx - 4.5) <= (7.5 - v.yy) * 0.85) & (v.yy <= 7.5)
        v.put(m, CAP, np.where(v.xx < 4.5, 3, 2).astype(np.int8))
    return _vol_sprite(9, 8, b)


def _bill(w, h, scale_text=1):
    a = np.zeros((h, w, 3), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    a[:] = MONEY[3]
    a[(xx + yy) > (w + h) * 0.6] = MONEY[2]
    a[(yy == 0) | (xx == 0)] = MONEY[4]
    a[(yy == h - 1) | (xx == w - 1)] = MONEY[1]
    a[((yy == 1) | (yy == h - 2)) & (xx >= 1) & (xx <= w - 2)] = MONEY[2]
    oval = ((xx - (w - 1) / 2) / (w * 0.2)) ** 2 + ((yy - (h - 1) / 2) / (h * 0.3)) ** 2 <= 1
    a[oval] = MONEY[4]
    im = Image.fromarray(np.dstack([a, np.full((h, w), 255, np.uint8)]), 'RGBA')
    m = text_mask('$')
    ox, oy = (w - m.shape[1]) // 2, (h - m.shape[0]) // 2
    for y, x in zip(*np.nonzero(m)):
        im.putpixel((ox + x, oy + y), MONEY[0] + (255,))
    return outline_img(im)


@lru_cache(None)
def bill():
    return _bill(19, 11)


@lru_cache(None)
def cup():
    im = Image.new('RGBA', (8, 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 3, 7, 11], fill=GLASS[2])
    d.rectangle([1, 5, 6, 10], fill=LEMON[3]); d.rectangle([5, 5, 6, 10], fill=LEMON[2])
    d.line([(1, 4), (1, 10)], fill=GLASS[4])
    d.line([(5, 0), (5, 4)], fill=CAP[2]); d.point((5, 2), fill=CLOTH[4])
    return outline_img(im)


@lru_cache(None)
def money_bag():
    def b(v):
        v.ellipse(7.5, 10, 7.2, 6, ramp((214, 172, 106)))
        v.ellipse(7.5, 3.6, 2.8, 2.2, ramp((214, 172, 106)))
        v.box(5, 4, 9, 5, WOOD)
    im = _vol_sprite(15, 16, b)
    m = text_mask('$')
    for y, x in zip(*np.nonzero(m)):
        im.putpixel((6 + x, 7 + y), WOOD[1] + (255,))
    return im


def _cart(fill, k):
    w, h = int(34 * k), int(34 * k)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    lem = lemon_s()
    for i in range(min(fill, 8)):
        n = 6 - abs(i - 2) if i < 5 else 3
        for j in range(n):
            x = (14 - n * 2 + j * 4 + (i % 2) * 2 + 3) * k
            y = (12 - i * 2) * k
            im.alpha_composite(lem, (int(x), int(y)))
    d = ImageDraw.Draw(im)
    s = lambda *v: [c * k for c in v]
    d.rectangle(s(2, 14, 30, 26), outline=STEEL[3], width=max(1, int(k)))
    for x in range(6, 30, 4):
        d.line(s(x, 14, x, 26), fill=STEEL[2], width=max(1, int(k * 0.6)))
    d.line(s(2, 20, 30, 20), fill=STEEL[2])
    d.line(s(2, 14, 30, 14), fill=STEEL[4], width=max(1, int(k)))
    d.line(s(0, 10, 2, 14), fill=STEEL[1], width=max(1, int(k)))
    d.line(s(0, 10, 3, 10), fill=STEEL[3], width=max(1, int(k)))
    d.line(s(4, 27, 28, 27), fill=STEEL[1], width=max(1, int(k)))
    for cx in (6.5, 25.5):
        d.ellipse(s(cx - 2.6, 28, cx + 2.6, 33.2), fill=(36, 30, 50))
        d.ellipse(s(cx - 1.2, 29.4, cx + 0.2, 30.8), fill=STEEL[3])
    return outline_img(im)


@lru_cache(None)
def cart(fill=0):
    lo = _cart(fill, 1)
    lo.hi = _cart(fill, 2)
    return lo


def _truck(k):
    w, h = int(74 * k), int(46 * k)
    v = Volume(w, h)
    s = lambda a: int(round(a * k))
    v.ellipse(24 * k, 6 * k, 10 * k, 6 * k, LEMON)
    v.box(0, s(12), s(53) - 1, s(39) - 1, LEMON, roundx=0.18, roundy=0.75)
    v.box(s(53), s(18), s(72) - 1, s(39) - 1, CAP, roundx=0.4, roundy=0.6)
    v.box(s(66), s(33), s(74) - 1, s(38) - 1, STEEL, roundx=0.2, roundy=0.8)
    for cx in (12, 58):
        v.ellipse(cx * k, 39.5 * k, 6.2 * k, 6.2 * k, ramp((52, 46, 70)))
        v.ellipse(cx * k, 39.5 * k, 2.8 * k, 2.8 * k, STEEL)
    im = v.finish()
    d = ImageDraw.Draw(im)
    o = 1
    for yy in range(s(21), s(29)):
        d.line([(s(58) + o, yy + o), (s(70) + o - 1, yy + o)], fill=mix(GLASS[0], GLASS[3], (yy - s(21)) / max(1, s(8))))
    d.line([(s(60) + o, s(27) + o), (s(64) + o, s(22) + o)], fill=GLASS[4])
    d.line([(s(53) + o, s(18) + o), (s(53) + o, s(39) + o)], fill=CAP[0])
    shaded_text(im, 'LEMONADE', s(26) + o, s(17) + o, CAP, scale=max(1, int(k)), outline=CAP[0], shadow=None)
    d.rectangle([s(3) + o, s(33) + o, s(28) + o, s(34) + o + max(0, int(k) - 1)], fill=WOOD[3])
    a = np.array(im)
    x0, y0, x1, y1 = s(4) + o, s(23) + o, s(27) + o, s(32) + o
    a[y0 - 1:y1 + 2, x0 - 1:x1 + 2, :3] = LEMON[0]
    a[y0:y1 + 1, x0:x1 + 1] = 0                                 # serving window hole
    return Image.fromarray(a, 'RGBA')


@lru_cache(None)
def truck():
    lo = _truck(1)
    lo.hi = _truck(2)
    return lo


TRUCK_WINDOW = (5, 24, 28, 33)


def _rocket(parts, gold, k):
    w, h = int(24 * k), int(54 * k)
    v = Volume(w, h)
    s = lambda a: a * k

    def fins(r):
        for pts, lv in (([(6, 40), (0, 53), (6, 53)], 3), ([(17, 40), (23, 53), (17, 53)], 1)):
            m = Image.new('L', (w, h), 0)
            ImageDraw.Draw(m).polygon([(x * k, y * k) for x, y in pts], fill=255)
            v.put(np.array(m) > 0, r, lv)

    def cone(cx, y_top, y_bot, rb, r):
        for y in range(int(s(y_top)), int(s(y_bot))):
            hw = rb * k * (y - s(y_top)) / max(1, s(y_bot) - s(y_top)) + 0.5
            m = (v.yy >= y) & (v.yy < y + 1) & (np.abs(v.xx - s(cx)) <= hw)
            nx = (v.xx - s(cx)) / max(hw, 0.5)
            v.put(m, r, v.level(nx, np.full_like(nx, -0.3), np.sqrt(np.clip(1 - nx * nx, 0, 1))))
    if gold:
        fins(PURPLE)
        v.box(int(s(6)), int(s(14)), int(s(18)) - 1, int(s(53)) - 1, LEMON, roundx=0.95, roundy=0.1)
        v.box(int(s(6)), int(s(46)), int(s(18)) - 1, int(s(48)) - 1, PURPLE, roundx=0.95, roundy=0.1)
        cone(12, 0, 14, 6, LEMON)
        v.ellipse(s(12), s(21.5), s(3.6), s(3.6), GLASS)
        im = v.finish()
        shaded_text(im, '$', int(s(12)) + 1, int(s(34)) + 1, CLOTH, scale=max(1, int(k)), shadow=None)
        return im
    wob = [0, 1, -1, 0]
    if parts >= 1:
        fins(CAP)
    for i in range(4):
        if parts >= 2 + i:
            y1 = 54 - i * 10
            x = 6 + wob[i]
            v.box(int(s(x)), int(s(y1 - 10)), int(s(x + 12)) - 1, int(s(y1)) - 1, LEMON if i % 2 == 0 else MONEY,
                  roundx=0.95, roundy=0.15)
            v.box(int(s(x)), int(s(y1 - 10)), int(s(x + 12)) - 1, int(s(y1 - 9)) - 1, STEEL, roundx=0.95, roundy=0.1)
    if parts >= 6:
        cone(11.5, 2, 14, 6, CAP)
        v.ellipse(s(11.5), s(19), s(3.2), s(3.2), GLASS)
    return v.finish()


@lru_cache(None)
def rocket(parts=6, gold=False):
    lo = _rocket(parts, gold, 1)
    lo.hi = _rocket(parts, gold, 2)
    return lo


@lru_cache(None)
def cloud(w=34, dark=False):
    if not dark:
        return soft_cloud(w, w)
    return puffy(w, STORM_TONES, seed=3)                         # storm cloud: same cumulus in slate greys


@lru_cache(None)
def phone(count='1M'):
    w, h = 34, 58
    a = np.zeros((h, w, 4), np.uint8)
    a[..., 3] = 255
    a[..., :3] = (34, 32, 56)
    a[:, 0:2, :3] = (70, 68, 104)
    a[0:2, :, :3] = (70, 68, 104)
    for y in range(5, 51):
        a[y, 2:32, :3] = mix(CLOTH[4], CLOTH[2], (y - 5) / 45)
    a[5:15, 2:32, :3] = CAP[2]; a[5, 2:32, :3] = CAP[3]
    a[2, 13:21, :3] = (90, 90, 120); a[53:55, 14:20, :3] = (90, 90, 120)
    im = Image.fromarray(a, 'RGBA')
    shaded_text(im, 'VIRAL', 17, 10, CLOTH, shadow=None, outline=CAP[0])
    hs = heart_s().resize((22, 20), Image.NEAREST)
    im.alpha_composite(hs, (6, 18))
    shaded_text(im, count, 17, 43, STEEL, shadow=None, outline=None)
    return outline_img(im)


@lru_cache(None)
def check():
    w, h = 118, 52
    a = np.zeros((h, w, 4), np.uint8)
    a[..., 3] = 255
    for y in range(h):
        a[y, :, :3] = mix((252, 250, 236), (226, 224, 206), y / h)
    a[2:4, 2:w - 2, :3] = MONEY[3]; a[h - 4:h - 2, 2:w - 2, :3] = MONEY[2]
    a[2:h - 2, 2:4, :3] = MONEY[3]; a[2:h - 2, w - 4:w - 2, :3] = MONEY[2]
    im = Image.fromarray(a, 'RGBA')
    ink = ramp((34, 30, 64), cool=(14, 10, 30), warm=(70, 66, 110))   # dark ink: readable on the cream paper
    shaded_text(im, 'BIG BRAND CO.', 8, 10, ink, anchor='lm', outline=None, shadow=None)
    shaded_text(im, 'PAY TO: YOU', 8, 21, ink, anchor='lm', outline=None, shadow=None)
    shaded_text(im, '$30,000', 7, 37, MONEY, scale=2, anchor='lm', outline=MONEY[0], shadow=None)
    ImageDraw.Draw(im).line([(86, 40), (90, 34), (94, 42), (98, 34), (104, 40), (110, 36)], fill=SHIRT[1])
    return outline_img(im)


@lru_cache(None)
def briefcase():
    def b(v):
        v.box(0, 0, 25, 8, WOOD, roundx=0.6, roundy=0.5)
        v.box(1, 9, 24, 15, MONEY, roundx=0.6, roundy=0.4)
        v.box(0, 14, 25, 21, WOOD, roundx=0.6, roundy=0.5)
        v.box(11, 15, 14, 17, LEMON, roundx=0.8, roundy=0.8)
    im = _vol_sprite(26, 22, b)
    for x in range(3, 24, 5):
        paint(im, [(x, 11, MONEY[1]), (x + 2, 11, MONEY[1]), (x + 1, 12, MONEY[0])])
    return im


def flame(img, x, y, t, size=1):
    d = ImageDraw.Draw(img)
    f = 1 if int(t * 20) % 2 else 0
    L = (14 + f * 5) * size
    w = 5 * size
    d.polygon([(x - w, y), (x + w, y), (x, y + L)], fill=(240, 96, 60))
    d.polygon([(x - w * 0.7, y), (x + w * 0.7, y), (x, y + L * 0.75)], fill=(255, 170, 70))
    d.polygon([(x - w * 0.35, y), (x + w * 0.35, y), (x, y + L * 0.45)], fill=(255, 244, 190))


# ---------------------------------------------------------------- stands
def draw_stand(img, x, bottom, scale=1, sign='LEMONADE', signc='Y', behind=None, ground=True):
    k = 1.0 if scale >= 2 else 0.5
    back, front = stand_parts(sign, signc, k)
    if ground:
        local_shadow(img, x, bottom - 1, back.width * 1.05, max(2, int(4 * k * 2)))
    ox, oy = int(x - back.width // 2), int(bottom - back.height)
    img.paste(back, (ox, oy), back)
    if behind:
        behind(img)
    img.paste(front, (ox, oy), front)
    return ox, oy


# ---------------------------------------------------------------- backgrounds
def banded(a, y0, y1, top, bot, n=8, phase=0):
    """Banded pixel gradient written into array a[y0:y1] with dithered seams."""
    h = y1 - y0
    if h <= 0:
        return a
    cols = [mix(top, bot, i / (n - 1)) for i in range(n)]
    a[y0:y1] = pixel_sky(h, cols)
    return a


@lru_cache(None)
def town_bg(heat_q=0, sun=True):
    return painted_town(heat_q, sun)


def clouds(img, t, y0=None):
    painted_clouds(img, t)


GROUND_GRASS = ((132, 204, 96), (62, 140, 86))


def grass(a, y0, seed=50):
    h = H - y0
    t = np.linspace(0, 1, h)[:, None]
    a[y0:] = ((1 - t) * np.array(GROUND_GRASS[0]) + t * np.array(GROUND_GRASS[1]))[:, None, :].astype(np.uint8)
    a[y0:y0 + 3] = (a[y0:y0 + 3] * 0.72).astype(np.uint8)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for i in range(int(420 * h / (H - GROUND))):
        x = int(hash01(i, seed) * W)
        y = y0 + 4 + int(hash01(i, seed + 1) ** 1.3 * (h - 6))
        dep = (y - y0) / h
        d.line([(x, y), (x, y - 2)], fill=mix((56, 128, 72), (34, 92, 66), dep))
        d.point((x + (1 if i % 2 else -1), y - 2), fill=mix((176, 226, 120), (120, 190, 98), dep))
    return np.array(img)


@lru_cache(None)
def store_bg():
    a = np.zeros((H, W, 3), np.uint8)
    for y in range(GROUND):
        a[y] = mix((248, 240, 214), (226, 210, 178), y / GROUND)
    a[:64] = (206, 230, 216); a[62:64] = (176, 204, 196); a[64] = (150, 170, 176)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    d.rectangle([44, 68, 136, 84], fill=CAP[2]); d.line([(45, 69), (135, 69)], fill=CAP[3])
    d.line([(45, 83), (135, 83)], fill=CAP[1]); d.rectangle([44, 68, 136, 84], outline=OUTLINE)
    shaded_text(img, 'GROCERY', 90, 76, CLOTH, outline=CAP[0], shadow=None)
    for sy in (110, 138, 166):
        d.rectangle([0, sy - 26, W, sy], fill=(232, 214, 180))
        d.rectangle([0, sy - 26, W, sy - 24], fill=(212, 190, 156))           # shelf above casts a shadow
        d.rectangle([0, sy, W, sy + 1], fill=WOOD[4]); d.rectangle([0, sy + 2, W, sy + 4], fill=WOOD[2])
        d.line([(0, sy + 5), (W, sy + 5)], fill=WOOD[0])
    a = np.array(img)
    for y in range(GROUND, H, 10):
        for x in range(0, W, 10):
            base = (226, 186, 150) if (x + y) // 10 % 2 else (174, 116, 86)
            a[y:y + 10, x:x + 10] = base
            a[y, x:x + 10] = mix(base, (255, 240, 210), 0.35)
            a[y:y + 10, x] = mix(base, (255, 240, 210), 0.2)
            if y + 9 < H:
                a[y + 9, x:x + 10] = mix(base, (60, 40, 70), 0.3)
    a[GROUND:GROUND + 3] = (a[GROUND:GROUND + 3] * 0.7).astype(np.uint8)
    return Image.fromarray(a)


@lru_cache(None)
def marathon_bg():
    a = np.zeros((H, W, 3), np.uint8)
    a[:118] = pixel_sky(118)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for layer, (col, base_h, seed) in enumerate((((150, 178, 222), 20, 40), ((118, 146, 196), 12, 43))):
        for i in range(13):
            x = i * 15 - 4 + layer * 7
            hgt = base_h + int(hash01(i, seed) * 22)
            d.rectangle([x, 118 - hgt, x + 12, 118], fill=col)
            d.line([(x, 118 - hgt), (x, 118)], fill=mix(col, (255, 244, 220), 0.3))
    a = grass(np.array(img), 118, 41)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    left = lambda y: lerp(80, -50, (y - 118) / (H - 118))
    right = lambda y: lerp(100, 230, (y - 118) / (H - 118))
    for y in range(118, H):
        f = (y - 118) / (H - 118)
        xl, xr = left(y), right(y)
        d.line([(xl, y), (xr, y)], fill=mix((98, 100, 132), (70, 70, 104), f))
        d.line([(xl, y), (xl + 1 + f * 4, y)], fill=(206, 204, 220))
        d.line([(xr - 1 - f * 4, y), (xr, y)], fill=(150, 150, 180))
    for kk in range(9):
        y = 118 + (kk / 9) ** 1.7 * 200
        d.rectangle([89 - kk // 3, y, 90 + kk // 3, y + 1 + kk], fill=(244, 240, 222))
    for row, y in enumerate(range(168, 176, 4)):
        for i, x in enumerate(range(int(left(y)), int(right(y)), 4)):
            d.rectangle([x, y, x + 3, y + 3], fill=(244, 240, 228) if (i + row) % 2 else (40, 34, 56))
    for px in (20, 152):
        for x in range(px, px + 9):
            u = (x - px) / 8
            d.line([(x, 66), (x, 180)], fill=CAP[4 if u < 0.2 else 3 if u < 0.5 else 2 if u < 0.8 else 1])
        d.rectangle([px - 1, 66, px + 9, 180], outline=OUTLINE)
    for y in range(62, 85):
        d.line([(14, y), (166, y)], fill=CAP[3] if y < 66 else CAP[2] if y < 80 else CAP[1])
    d.rectangle([14, 62, 166, 84], outline=OUTLINE)
    shaded_text(img, 'FINISH', 90, 73, CLOTH, scale=2, outline=CAP[0])
    return img


@lru_cache(None)
def yard_bg():
    a = np.zeros((H, W, 3), np.uint8)
    a[:190] = pixel_sky(190)
    a = grass(a, GROUND + 1, 51)
    img = Image.fromarray(a)
    v = Volume(60, 100)
    leaf = ramp((70, 160, 84))
    v.box(4, 50, 12, 99, WOOD, roundx=0.9, roundy=0.1)
    for cx, cy, r in ((8, 34, 22), (26, 46, 16), (-4, 48, 14), (14, 18, 14)):
        v.ellipse(cx, cy, r, r * 0.9, leaf)
    tree = v.finish(casters=(leaf,))
    img.paste(tree, (-2, 90), tree)
    d = ImageDraw.Draw(img)
    for y0 in (166, 182):
        d.rectangle([0, y0, W, y0 + 4], fill=CLOTH[2]); d.line([(0, y0), (W, y0)], fill=CLOTH[4])
        d.line([(0, y0 + 4), (W, y0 + 4)], fill=CLOTH[0])
    for x in range(30, W, 9):
        d.polygon([(x, 160), (x + 3, 156), (x + 6, 160), (x + 6, 194), (x, 194)], fill=CLOTH[3])
        d.line([(x, 160), (x, 194)], fill=CLOTH[4]); d.line([(x + 6, 160), (x + 6, 194)], fill=CLOTH[1])
        d.line([(x, 160), (x + 3, 156), (x + 6, 160)], fill=OUTLINE)
        d.line([(x - 1, 160), (x - 1, 194)], fill=(120, 116, 150))
    return img


MOON_C, MOON_R = (90, 430), 265


@lru_cache(None)
def space_bg(earth=True):
    a = np.zeros((H, W, 3), np.uint8)
    a[:] = pixel_sky(H, [mix((8, 6, 26), (54, 36, 96), i / 7) for i in range(8)])
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for i in range(110):
        x, y = int(hash01(i, 60) * W), int(hash01(i, 61) * 200)
        c = (255, 255, 255) if i % 3 else (190, 196, 240)
        d.point((x, y), fill=c)
        if i % 9 == 0:
            d.point([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], fill=(150, 156, 220))
    if earth:
        v = Volume(40, 40)
        v.ellipse(20, 20, 18, 18, ramp((60, 120, 220)))
        nx, ny = (v.xx - 20) / 18, (v.yy - 20) / 18
        r2 = nx * nx + ny * ny
        land = np.zeros_like(r2, bool)
        for cx, cy, rx, ry in ((14, 13, 7, 5), (26, 25, 6, 7), (10, 27, 4, 3)):
            land |= ((v.xx - cx) / rx) ** 2 + ((v.yy - cy) / ry) ** 2 <= 1
        land &= r2 <= 1
        v.put(land, ramp((90, 180, 100)), v.level(nx, ny, np.sqrt(np.clip(1 - r2, 0, 1))))
        e = v.finish(outline_col=(120, 170, 255))
        img.paste(e, (16, 70), e)
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    nx, ny = (xx - MOON_C[0]) / MOON_R, (yy - MOON_C[1]) / MOON_R
    r2 = nx * nx + ny * ny
    inside = r2 <= 1
    depth = (np.sqrt(np.clip(r2, 0, 1)) - 0.86) / 0.14
    lvl = np.clip(np.floor(2 + depth * 2.2), 1, 4).astype(int)
    a = np.array(img)
    a[inside] = np.array(MOONR, np.uint8)[lvl[inside]]
    rim = inside & (r2 > 0.985)
    a[rim] = MOONR[4]
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for i in range(16):
        x = int(hash01(i, 62) * W)
        y = int(MOON_C[1] - math.sqrt(MOON_R ** 2 - (x - MOON_C[0]) ** 2) + 8 + hash01(i, 63) * 120)
        r = 3 + int(hash01(i, 64) * 9)
        box = [x - r, y - r // 2, x + r, y + r // 2]
        d.ellipse(box, fill=MOONR[1])
        d.chord(box, 180, 360, fill=MOONR[0])
        d.arc(box, 10, 170, fill=MOONR[4])
    for i in range(140):
        x, y = int(hash01(i, 66) * W), 175 + int(hash01(i, 67) * 140)
        if a[min(y, H - 1), x].sum() > 0:
            d.point((x, y), fill=MOONR[3] if i % 2 else MOONR[1])
    return img


CUP_BASE = 620
WORLD_SKY = [(40, 72, 186), (52, 88, 202), (66, 106, 214), (84, 128, 226), (106, 152, 236), (132, 178, 242),
             (160, 202, 246), (188, 222, 250)]


def world_sky(img, cam):
    """Step 4 sky: colour bands fixed to the world so they scroll with the camera pan."""
    a = np.array(img)
    sy = np.arange(H)
    wy = sy + int(cam)
    band_h = CUP_BASE / len(WORLD_SKY)
    b = np.clip((wy / band_h).astype(int), 0, len(WORLD_SKY) - 1)
    a[:] = np.array(WORLD_SKY, np.uint8)[b][:, None, :]
    seam = (wy % int(band_h) == 0) & (b > 0)
    xs = np.arange(W)
    for y in np.nonzero(seam)[0]:
        a[y, xs % 2 == 0] = WORLD_SKY[b[y] - 1]
        if y + 1 < H:
            a[y + 1, xs % 4 == 1] = WORLD_SKY[b[y] - 1]
    img.paste(Image.fromarray(a))


@lru_cache(None)
def sun_sprite(r):
    """A lit sphere of a sun (the heatwave scene draws its rays and face on top)."""
    im = _vol_sprite(2 * r + 1, 2 * r + 1, lambda v: v.ellipse(r + 0.5, r + 0.5, r, r, ramp((255, 210, 70))),
                     outline=False)
    a = np.array(im)
    ring = np.zeros(a.shape[:2], bool)
    ring[a[..., 3] > 0] = True
    return Image.fromarray(a, 'RGBA')


@lru_cache(None)
def grass_strip():
    """Textured grass (same look as the town) for ground that scrolls with a camera."""
    a = np.zeros((H, W, 3), np.uint8)
    return Image.fromarray(grass(a, 0, 57)[:H])


@lru_cache(None)
def can_sprite(green=0):
    """A lemonade can: a small lit cylinder with a metal rim."""
    r = MONEY if green else LEMON
    def b(v):
        v.box(0, 2, 9, 10, r, roundx=0.95, roundy=0.15)
        v.box(0, 0, 9, 2, STEEL, roundx=0.95, roundy=0.2)
    im = _vol_sprite(10, 11, b)
    return paint(im, [(2, 5, CLOTH[4]), (2, 6, CLOTH[4])])
