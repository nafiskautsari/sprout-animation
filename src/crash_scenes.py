"""The 2008 crash, explained with cookies: every scene of the Short, painted style, Sprout hosting.

Render with  python src/render.py --video crash2008 --style painted --mascot sprout
Timings live in crash_timeline.py; the story is in scripts/crash_2008/SCRIPT.md.
"""
import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw

import painted as P
from painted import Volume
import painted_assets as A
import sprout
from pixel import W, H, GROUND, FPS, hash01, prog, lerp, ease_out, ease_in, ease_io, back_out, clamp, blit, text_mask
from crash_timeline import CUTS, SCENES, SHAKES, FROZEN, money_at, step_at

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHIFT = 18                     # scenes are drawn 18px higher than shown, freeing the bottom for captions
FEET = GROUND + 10             # where scale-2 kids stand
HOST = (22, GROUND + 8)        # Sprout's reaction corner: bottom-left
_FRAME = [0]

COOKIE = P.ramp((214, 150, 84))
CHIP = (70, 40, 42)
CHALK = [(150, 172, 162), (192, 208, 198), (222, 232, 224), (242, 246, 238), (255, 255, 250)]
INK = A.ramp((34, 30, 64), cool=(14, 10, 30), warm=(70, 66, 110))
BRICK = P.ramp((196, 100, 82))
STONE = P.ramp((214, 206, 196))
BOARD = (44, 88, 70)
PAPER = (250, 246, 226)
RED_BOX, BLUE_BOX, GREEN_BOX = P.CAP, P.SHIRT, P.MONEY
BOX_COLS = (RED_BOX, BLUE_BOX, GREEN_BOX, A.PURPLE, P.LEMON)


# ---------------------------------------------------------------- Sprout (the host)
@lru_cache(None)
def _talk():
    return sprout.mouth_track(os.path.join(ROOT, 'voice-over', 'vo-crash-2008.mp3'), FPS)


def host(img, t, mood='idle', pose='stand', x=HOST[0], y=HOST[1], outfit=None, flip=False, signs=False):
    """Sprout, lip-synced to the VO. Always drawn from sprout.py, never redrawn here."""
    if (x, y) == HOST and (not in_shot(t, x - 8, x + 8) or host_face_y(t) > 1330):
        return                                                 # out of this shot, or its face would sit behind the captions
    fi = _FRAME[0]
    a = int(t * 7)
    talk = _talk()
    spr = sprout.painted_sprite(mood, pose, a, outfit=outfit, talk=talk[fi] if fi < len(talk) else 0,
                                blink=a % 22 == 0, signs=signs)
    spr = spr.crop((0, 0, spr.width, 39))          # feet on the bottom row, so 'mb' grounds them
    blit(img, spr, x, y, flip=flip, ground=True)


# ---------------------------------------------------------------- props (painted volumes)
@lru_cache(None)
def cookie(d=9):
    r = d / 2 - 0.3
    im = A._vol_sprite(d, d, lambda v: v.ellipse(d / 2, d / 2, r, r * 0.94, COOKIE))
    spots = [(0.32, 0.36), (0.64, 0.3), (0.5, 0.62), (0.74, 0.62), (0.26, 0.68), (0.5, 0.2), (0.82, 0.42)]
    n = 2 if d < 8 else 4 if d < 14 else 7
    px = []
    for sx, sy in spots[:n]:
        x, y = int(sx * d), int(sy * d)
        px += [(x, y, CHIP)]
        if d >= 14:
            px += [(x + 1, y, CHIP), (x, y + 1, (110, 64, 56))]
    return P.paint(im, px)


def _star_mask(n, cx, cy, r_out, r_in):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        r = r_out if k % 2 == 0 else r_in
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    m = Image.new('L', (n, n), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return np.array(m) > 0


@lru_cache(None)
def star(n=9):
    """Gold-star sticker: a lit five-point star."""
    def b(v):
        m = _star_mask(n, n / 2, n / 2 + 0.4, n / 2, n / 4.6)
        nx = (v.xx - n / 2) / (n / 2)
        ny = (v.yy - n / 2) / (n / 2)
        v.put(m, P.LEMON, v.level(nx * 0.8, ny * 0.8, np.sqrt(np.clip(1 - (nx * nx + ny * ny) * 0.5, 0, 1))))
    return A._vol_sprite(n, n, b)


@lru_cache(None)
def lunchbox(ci=0, has_star=False, opened=False, big=False):
    w, h = (34, 23) if big else (20, 14)
    R = BOX_COLS[ci % len(BOX_COLS)]
    lid = P.ramp(P.mix(R[2], (255, 244, 220), 0.25))
    hy = 4 if big else 3

    def b(v):
        hx0, hx1 = w // 2 - (6 if big else 4), w // 2 + (5 if big else 3)
        v.box(hx0, 0, hx1, 1, A.STEEL, roundx=0.8, roundy=0.4)
        v.box(hx0, 0, hx0 + 1, hy, A.STEEL)
        v.box(hx1 - 1, 0, hx1, hy, A.STEEL)
        if not opened:
            v.box(0, hy, w - 1, hy + (4 if big else 3), lid, roundx=0.7, roundy=0.5)
        v.box(0, hy + (5 if big else 4), w - 1, h - 1, R, roundx=0.7, roundy=0.5)
        v.box(w // 2 - 1, hy + (4 if big else 3), w // 2, hy + (6 if big else 5), A.STEEL)      # latch
    im = A._vol_sprite(w, h, b)
    if opened:                                                 # dark inside of the open box
        d = ImageDraw.Draw(im)
        d.rectangle([2, hy + (5 if big else 4) + 1, w - 1, hy + (6 if big else 5) + 1], fill=(40, 26, 50))
    if has_star:
        s = star(9 if big else 7)
        im.alpha_composite(s, (im.width // 2 - s.width // 2, im.height - s.height - (3 if big else 1)))
    return im


@lru_cache(None)
def lid_sprite(ci=0, big=False):
    w = 34 if big else 20
    R = BOX_COLS[ci % len(BOX_COLS)]
    lid = P.ramp(P.mix(R[2], (255, 244, 220), 0.25))
    return A._vol_sprite(w, 5 if big else 4, lambda v: v.box(0, 0, w - 1, 4 if big else 3, lid, roundx=0.7, roundy=0.5))


@lru_cache(None)
def note(kind='good'):
    """A small 'I owe you' note: green edge = a kid who can pay, red edge = one who can't, grey = useless."""
    w, h = 9, 7
    a = np.zeros((h, w, 4), np.uint8)
    paper = PAPER if kind != 'grey' else (172, 170, 186)
    a[..., :3] = paper
    a[..., 3] = 255
    a[h - 1, :, :3] = P.mix(paper, (60, 50, 90), 0.2)
    a[:, w - 1, :3] = P.mix(paper, (60, 50, 90), 0.15)
    a[2, 3:7, :3] = (96, 92, 130)
    a[4, 3:6, :3] = (96, 92, 130)
    a[:, 0:2, :3] = {'good': P.MONEY[2], 'bad': P.CAP[2], 'grey': (130, 128, 148)}[kind]
    if kind == 'grey':                                          # crumpled corners
        a[0, w - 1, 3] = 0
        a[h - 1, 0, 3] = 0
        a[3, 5, :3] = (140, 138, 156)
    return P.outline_img(Image.fromarray(a, 'RGBA'))


@lru_cache(None)
def iou(extra=False):
    """The close-up of the note: 'I OWE YOU 1 COOKIE + A LITTLE'."""
    w, h = 78, 42
    a = np.zeros((h, w, 4), np.uint8)
    a[..., 3] = 255
    for y in range(h):
        a[y, :, :3] = P.mix(PAPER, (230, 222, 196), y / h)
    for y in range(12, h - 2, 10):
        a[y, 2:w - 2, :3] = (198, 214, 236)                     # ruled lines
    a[:, 7, :3] = (236, 150, 150)                               # margin line
    im = Image.fromarray(a, 'RGBA')
    P.shaded_text(im, 'I OWE YOU', 12, 8, INK, anchor='lm', outline=None, shadow=None)
    P.shaded_text(im, '1 COOKIE', 12, 19, INK, anchor='lm', outline=None, shadow=None)
    c = cookie(9)
    im.alpha_composite(c, (63, 14))
    if extra:
        P.shaded_text(im, '+ A LITTLE', 12, 30, P.CAP, anchor='lm', outline=None, shadow=None)
    ImageDraw.Draw(im).line([(52, 37), (55, 33), (58, 38), (61, 33), (66, 37), (72, 35)], fill=P.SHIRT[1])
    return P.outline_img(im)


@lru_cache(None)
def table():
    w, h = 104, 26
    def b(v):
        v.box(0, 0, w - 1, 5, P.WOOD, roundx=0.4, roundy=0.6)
        v.box(0, 6, w - 1, 8, P.WOOD, roundx=0.3, roundy=0.8)
        for x in (4, w - 10):
            v.box(x, 9, x + 5, h - 1, P.WOOD, roundx=0.9, roundy=0.1)
    return A._vol_sprite(w, h, b)


@lru_cache(None)
def desk():
    w, h = 96, 30
    def b(v):
        v.box(0, 0, w - 1, 4, P.WOOD, roundx=0.4, roundy=0.6)
        v.box(2, 5, w - 3, h - 1, P.ramp((150, 96, 70)), roundx=0.5, roundy=0.3)
    im = A._vol_sprite(w, h, b)
    d = ImageDraw.Draw(im)
    d.rectangle([w // 2 - 22, 10, w // 2 + 22, 20], fill=P.WOOD[1])
    d.rectangle([w // 2 - 21, 11, w // 2 + 21, 19], fill=P.CLOTH[3])
    P.shaded_text(im, 'CHECKER', w // 2 + 1, 16, INK, outline=None, shadow=None)
    return im


@lru_cache(None)
def basket():
    w, h = 26, 18
    def b(v):
        for k, (cx, cy) in enumerate(((7, 6), (13, 4), (19, 6), (10, 8), (16, 8))):
            v.ellipse(cx, cy, 4, 3.4, COOKIE)
        v.ellipse(13, 12, 12.4, 6, P.WOOD, clip=lambda x, y: y >= 9)
        v.box(0, 9, w - 1, 10, P.WOOD, roundx=0.5, roundy=0.8)
    im = A._vol_sprite(w, h, b)
    return P.paint(im, [(6, 6, CHIP), (13, 3, CHIP), (19, 5, CHIP), (10, 8, CHIP), (16, 7, CHIP)])


@lru_cache(None)
def bell():
    brass = P.ramp((230, 176, 70))
    def b(v):
        v.box(6, 0, 7, 2, A.STEEL)
        v.ellipse(7, 7, 5.6, 5.2, brass, clip=lambda x, y: y <= 8)
        v.box(1, 8, 13, 10, brass, roundx=0.9, roundy=0.6)
        v.ellipse(7, 11.6, 1.6, 1.4, A.STEEL)
    return A._vol_sprite(15, 13, b)


@lru_cache(None)
def eraser():
    def b(v):
        v.box(0, 0, 17, 4, P.WOOD, roundx=0.8, roundy=0.6)
        v.box(0, 5, 17, 9, P.ramp((80, 84, 110)), roundx=0.8, roundy=0.6)
    return A._vol_sprite(18, 10, b)


@lru_cache(None)
def big_coin():
    im = P.coin(17)
    P.shaded_text(im, '$', im.width // 2, im.height // 2, P.LEMON, outline=P.LEMON[0], shadow=None)
    return im


@lru_cache(None)
def loan_paper():
    """A home-loan contract: paper with a little house on it."""
    w, h = 22, 26
    a = np.zeros((h, w, 4), np.uint8)
    a[..., 3] = 255
    for y in range(h):
        a[y, :, :3] = P.mix(PAPER, (226, 218, 192), y / h)
    im = Image.fromarray(a, 'RGBA')
    d = ImageDraw.Draw(im)
    roof, wall = P.ramp((176, 52, 66)), P.ramp((150, 186, 222))
    d.polygon([(4, 10), (11, 3), (18, 10)], fill=roof[2])
    d.line([(4, 10), (11, 3)], fill=roof[4])
    d.rectangle([6, 10, 16, 16], fill=wall[2])
    d.rectangle([6, 10, 7, 16], fill=wall[3])
    d.rectangle([10, 12, 12, 16], fill=P.WOOD[1])
    for y in (19, 22):
        d.line([(3, y), (18, y)], fill=(110, 106, 140))
    return P.outline_img(im)


@lru_cache(None)
def bank():
    """The 'biggest buyer' revealed: a stone bank with columns and a LEHMAN BROTHERS sign."""
    w, h = 64, 44
    def b(v):
        tri = (v.yy >= 0) & (v.yy <= 7) & (np.abs(v.xx - w / 2) <= (v.yy + 1) * 4)
        v.put(tri, STONE, np.where(v.xx < w / 2, 3, 2).astype(np.int8))
        v.box(1, 7, w - 2, 27, STONE, roundx=0.3, roundy=0.6)
        for cx in (6, 19, 32, 45, 58):
            v.box(cx - 2, 28, cx + 2, h - 5, STONE, roundx=0.95, roundy=0.05)
        v.box(0, h - 4, w - 1, h - 1, STONE, roundx=0.2, roundy=0.6)
    im = A._vol_sprite(w, h, b)
    d = ImageDraw.Draw(im)                                       # the sign: cream plate, dark ink, one word per line
    d.rectangle([4, 9, w - 3, 27], fill=P.OUTLINE)
    d.rectangle([5, 10, w - 4, 26], fill=P.CLOTH[3])
    d.line([(5, 10), (w - 4, 10)], fill=P.CLOTH[4])
    P.shaded_text(im, 'LEHMAN', w // 2 + 1, 14, INK, outline=None, shadow=None)
    P.shaded_text(im, 'BROTHERS', w // 2 + 1, 22, INK, outline=None, shadow=None)
    return im


def max_kid(pose='idle', face='grin', step=0):
    """Max, the kid who lends the cookies: orange shirt, blue cap."""
    return A.person('s', 'H', 'o', 'N', hat='cap', hatc='b', pose=pose, face=face, step=step)


def big_kid(pose='hold', face='money', step=0):
    """The biggest lunchbox buyer: purple shirt."""
    return A.person((170, 108, 72), 'k', 'u', 'K', pose=pose, face=face, step=step)


def monitor_kid(pose='idle', face='happy'):
    return A.person('S', 'e', 'y', 'N', hat='cap', hatc='y', pose=pose, face=face)


def sash(img, box, flip=False):
    """Hall-monitor sash across a scale-2 person blitted at box = (x, y, w, h)."""
    x, y, w, h = box
    bot = y + h
    X = (lambda u: x + w - 1 - u) if flip else (lambda u: x + u)
    d = ImageDraw.Draw(img)
    d.line([(X(11), bot - 21), (X(25), bot - 11)], fill=P.CAP[2], width=2)
    d.line([(X(11), bot - 22), (X(25), bot - 12)], fill=P.CAP[3])
    d.point([(X(14), bot - 19), (X(15), bot - 19)], fill=P.LEMON[4])


def pockets(img, x, feet, k=2):
    """Pockets turned inside out: the sign of a kid with no cookies."""
    d = ImageDraw.Draw(img)
    for dx in ((-9, 7) if k == 2 else (-5, 3)):
        px, py = x + dx, feet - (12 if k == 2 else 6)
        d.rectangle([px - 1, py - 1, px + 3, py + 4], fill=P.OUTLINE)
        d.rectangle([px, py, px + 2, py + 3], fill=P.CLOTH[3])
        d.point((px, py), fill=P.CLOTH[4])


def held(feet, x, k=2):
    """Where a 'hold' pose's hands meet, for a person standing at (x, feet)."""
    return x, feet - (15 if k == 2 else 8)


# ---------------------------------------------------------------- drawing helpers
def fly(img, spr, t, t0, dur, src, dst, arc=24):
    p = (t - t0) / dur
    if 0 <= p <= 1:
        x = lerp(src[0], dst[0], ease_io(p))
        y = lerp(src[1], dst[1], ease_io(p)) - arc * math.sin(p * math.pi)
        blit(img, spr, x, y, anchor='mm')
    return p


def puff(img, x, y, t, t0, r=12, life=0.4):
    age = t - t0
    if not 0 <= age < life:
        return
    p = age / life
    d = ImageDraw.Draw(img)
    for i in range(8):
        a = i / 8 * math.tau + 0.3
        rr = r * ease_out(p)
        s = max(1, int(5 * (1 - p)))
        cx, cy = x + math.cos(a) * rr, y + math.sin(a) * rr * 0.8
        d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=P.CLOUD_TONES[0] if i % 2 else P.CLOUD_TONES[1])


def bubble(img, x, y, w, h, tail_x=None, tail_down=True):
    """Painted speech bubble: lit cream plate, sel-out border, little tail toward the speaker."""
    x0, y0, x1, y1 = int(x - w / 2), int(y - h / 2), int(x + w / 2), int(y + h / 2)
    d = ImageDraw.Draw(img)
    tx = tail_x if tail_x is not None else x
    if tail_down:
        d.polygon([(tx - 3, y1 - 1), (tx + 3, y1 - 1), (tx - 1, y1 + 5)], fill=P.CLOTH[3], outline=P.OUTLINE)
    d.rounded_rectangle([x0, y0, x1, y1], radius=3, fill=P.CLOTH[3], outline=P.OUTLINE)
    d.line([(x0 + 3, y0 + 1), (x1 - 3, y0 + 1)], fill=P.CLOTH[4])
    d.line([(x0 + 3, y1 - 1), (x1 - 3, y1 - 1)], fill=P.CLOTH[1])
    if tail_down:
        d.line([(tx - 2, y1), (tx + 2, y1)], fill=P.CLOTH[3])
        d.line([(tx - 2, y1 - 1), (tx + 2, y1 - 1)], fill=P.CLOTH[1])


def no_cookie_bubble(img, x, y, tail_x=None):
    bubble(img, x, y, 22, 17, tail_x)
    c = cookie(11)
    img.paste(c, (x - c.width // 2, y - c.height // 2), c)
    d = ImageDraw.Draw(img)
    for o in (0, 1):
        d.line([(x - 6 + o, y - 6), (x + 6 + o, y + 6)], fill=P.CAP[2])
        d.line([(x + 6 + o, y - 6), (x - 6 + o, y + 6)], fill=P.CAP[2])


def text_bubble(img, s, x, y, tail_x=None, r=INK):
    tw = text_mask(s).shape[1]
    bubble(img, x, y, tw + 10, 15, tail_x)
    P.shaded_text(img, s, x + 1, y, r, outline=None, shadow=None)


def sparkles(img, t, pts):
    for i, (x, y) in enumerate(pts):
        P.sparkle(img, int(x), int(y), t + i * 0.17)


def chalk(img, s, x, y, scale=1, anchor='mm'):
    P.shaded_text(img, s, x, y, CHALK, scale=scale, outline=None, shadow=None, anchor=anchor)


# ---------------------------------------------------------------- backgrounds
def _far_skyline(d):
    for i in range(14):
        x = i * 13 - 6
        hgt = 26 + int(hash01(i, 40) * 30)
        col = P.mix((112, 138, 196), P.SKY_BOT, 0.45)
        d.rectangle([x, 182 - hgt - 10, x + 11, 182], fill=col)
        d.line([(x, 182 - hgt - 10), (x, 182)], fill=P.mix(col, (255, 244, 220), 0.25))


@lru_cache(None)
def school_bg(banner=False):
    a = np.zeros((H, W, 3), np.uint8)
    a[:183] = P.pixel_sky(183)
    a[:183] = P.sun_glow(a[:183], *P.SUN)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    _far_skyline(d)
    x0, x1, top = 14, 166, 104
    R = BRICK
    d.polygon([(x1, top), (x1 + 6, top - 3), (x1 + 6, 182), (x1, 182)], fill=R[1])            # side wall
    d.rectangle([x0, top, x1, 182], fill=R[2])
    for y in range(top + 3, 182, 4):                                                          # brick courses
        d.line([(x0, y), (x1, y)], fill=P.mix(R[2], R[1], 0.5))
        for x in range(x0 + (y // 4 % 2) * 4, x1, 8):
            d.point((x, y + 1), fill=P.mix(R[2], R[1], 0.5))
            d.point((x, y + 2), fill=P.mix(R[2], R[1], 0.5))
    d.line([(x0, top), (x0, 182)], fill=R[3]); d.line([(x0 + 1, top), (x0 + 1, 182)], fill=R[3])
    d.rectangle([x0 - 3, top - 5, x1 + 4, top - 1], fill=STONE[2])                           # cornice
    d.line([(x0 - 3, top - 5), (x1 + 4, top - 5)], fill=STONE[4])
    d.line([(x0 - 3, top - 1), (x1 + 4, top - 1)], fill=STONE[0])
    d.rectangle([x0, 176, x1, 182], fill=R[1])
    # central tower with pediment and clock
    tx0, tx1, ttop = 68, 112, 76
    d.rectangle([tx0, ttop, tx1, top - 5], fill=R[2])
    d.line([(tx0, ttop), (tx0, top - 5)], fill=R[3])
    d.polygon([(tx0 - 4, ttop), (90, ttop - 14), (tx1 + 4, ttop)], fill=STONE[2])
    d.line([(tx0 - 4, ttop), (90, ttop - 14)], fill=STONE[4])
    d.line([(90, ttop - 14), (tx1 + 4, ttop)], fill=STONE[1])
    d.ellipse([83, ttop + 4, 97, ttop + 18], fill=P.CLOTH[3], outline=P.OUTLINE)
    d.line([(90, ttop + 11), (90, ttop + 6)], fill=P.OUTLINE)
    d.line([(90, ttop + 11), (94, ttop + 11)], fill=P.OUTLINE)
    d.rectangle([66, top + 4, 114, top + 14], fill=P.WOOD[1])
    d.rectangle([67, top + 5, 113, top + 13], fill=P.CLOTH[3])
    P.shaded_text(img, 'SCHOOL', 91, top + 9, INK, outline=None, shadow=None)
    for wy in (top + 20, top + 44):
        for wx in list(range(x0 + 8, 62, 14)) + list(range(120, x1 - 8, 14)):
            P.window(d, wx, wy, R)
    for wx in (72, 102):
        P.window(d, wx, top + 20, R)
    d.rectangle([80, 158, 100, 182], fill=R[3])                                               # door
    d.rectangle([81, 159, 99, 182], fill=P.WOOD[1])
    d.line([(90, 159), (90, 182)], fill=P.WOOD[0])
    d.line([(81, 159), (81, 182)], fill=P.WOOD[2])
    d.point([(88, 171), (92, 171)], fill=P.LEMON[3])
    if banner:
        for x in (32, 148):
            d.line([(x, top - 1), (x + (14 if x < 90 else -20), top + 22)], fill=P.OUTLINE)
        bx0, bx1, by0, by1 = 46, 128, top + 22, top + 36
        for y in range(by0, by1 + 1):
            d.line([(bx0, y), (bx1, y)], fill=P.CLOTH[3] if y < by0 + 3 else P.CLOTH[2])
        d.rectangle([bx0, by0, bx1, by1], outline=P.OUTLINE)
        for x in range(bx0 + 3, bx1, 6):
            d.point((x, by1 - 1), fill=P.CLOTH[1])
        P.shaded_text(img, 'PAYBACK DAY', 88, (by0 + by1) // 2 + 1, P.CAP, outline=P.CAP[0], shadow=None)
    # sidewalk + grass (same as the town)
    d.rectangle([0, 182, W, 191], fill=(206, 202, 218))
    for x in range(0, W, 14):
        d.line([(x, 182), (x, 191)], fill=(156, 152, 182))
        d.line([(x + 1, 182), (x + 1, 191)], fill=(228, 226, 238))
    d.line([(0, 182), (W, 182)], fill=(130, 126, 160))
    d.rectangle([0, 192, W, GROUND], fill=(132, 130, 166))
    d.line([(0, 192), (W, 192)], fill=(176, 174, 206))
    return Image.fromarray(A.grass(np.array(img), GROUND + 1, 52))


@lru_cache(None)
def classroom_bg():
    a = np.zeros((H, W, 3), np.uint8)
    a[:166] = P.pixel_sky(166, [P.mix((246, 232, 196), (226, 204, 164), i / 7) for i in range(8)])
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 166, W, 176], fill=P.WOOD[2])                                             # wainscot rail
    d.line([(0, 166), (W, 166)], fill=P.WOOD[4])
    d.line([(0, 176), (W, 176)], fill=P.WOOD[0])
    for y in range(177, H):                                                                   # floorboards
        f = (y - 177) / (H - 177)
        d.line([(0, y), (W, y)], fill=P.mix(P.WOOD[3], P.WOOD[2], f))
    for y in range(184, H, 9):
        d.line([(0, y), (W, y)], fill=P.WOOD[1])
        for x in range(int(hash01(y, 3) * 40), W, 46):
            d.line([(x, y - 8), (x, y)], fill=P.WOOD[1])
    # the chalkboard
    bx0, by0, bx1, by1 = 8, 50, 172, 160
    d.rectangle([bx0 - 4, by0 - 4, bx1 + 4, by1 + 4], fill=P.WOOD[2])
    d.line([(bx0 - 4, by0 - 4), (bx1 + 4, by0 - 4)], fill=P.WOOD[4])
    d.line([(bx0 - 4, by0 - 4), (bx0 - 4, by1 + 4)], fill=P.WOOD[3])
    d.rectangle([bx0 - 4, by0 - 4, bx1 + 4, by1 + 4], outline=P.OUTLINE)
    b = np.array(img)
    b[by0:by1 + 1, bx0:bx1 + 1] = BOARD
    for i in range(260):                                                                      # old chalk smudges
        x = bx0 + int(hash01(i, 70) * (bx1 - bx0))
        y = by0 + int(hash01(i, 71) * (by1 - by0))
        b[y, x] = P.mix(BOARD, (210, 220, 210), 0.12)
    b[by0, bx0:bx1 + 1] = P.mix(BOARD, (0, 0, 0), 0.35)                                       # frame shadow
    b[by0:by1 + 1, bx0] = P.mix(BOARD, (0, 0, 0), 0.35)
    img = Image.fromarray(b)
    d = ImageDraw.Draw(img)
    d.rectangle([bx0 - 6, by1 + 4, bx1 + 6, by1 + 8], fill=P.WOOD[3], outline=P.OUTLINE)      # chalk tray
    d.rectangle([40, by1 + 2, 48, by1 + 4], fill=CHALK[4])
    d.rectangle([132, by1 + 2, 137, by1 + 4], fill=(250, 190, 200))
    return img


BOARD_BOX = (8, 50, 172, 160)


def clean_board(img, x_from=None):
    """Wipe the chalkboard (optionally only left of x_from) back to its empty state."""
    bg = classroom_bg()
    x0, y0, x1, y1 = BOARD_BOX
    x1 = x1 if x_from is None else min(x1, int(x_from))
    if x1 > x0:
        img.paste(bg.crop((x0, y0, x1 + 1, y1 + 1)), (x0, y0))


@lru_cache(None)
def school_front(banner=False):
    """The school drawn over the clouds: every pixel of school_bg that differs from the bare sky."""
    sky = np.zeros((H, W, 3), np.uint8)
    sky[:183] = P.sun_glow(P.pixel_sky(183), *P.SUN)
    full = np.array(school_bg(banner))
    front = np.dstack([full, np.where((full != sky).any(-1), 255, 0).astype(np.uint8)])
    front[183:, :, 3] = 255
    return Image.fromarray(front, 'RGBA')


def school(img, t, banner=False):
    """School background with clouds drifting behind the building, not in front of it."""
    img.paste(school_bg(banner))
    P.clouds(img, t)
    f = school_front(banner)
    img.paste(f, (0, 0), f)


# ---------------------------------------------------------------- interiors
WALL_Y = 166                         # wainscot rail; the floor starts at WALL_Y + 10 like the chalkboard room
LOCKER = P.ramp((84, 134, 196))
LOCKER2 = P.ramp((70, 168, 150))


def _floor_planks(d):
    d.rectangle([0, WALL_Y, W, WALL_Y + 10], fill=P.WOOD[2])
    d.line([(0, WALL_Y), (W, WALL_Y)], fill=P.WOOD[4])
    d.line([(0, WALL_Y + 10), (W, WALL_Y + 10)], fill=P.WOOD[0])
    for y in range(WALL_Y + 11, H):
        d.line([(0, y), (W, y)], fill=P.mix(P.WOOD[3], P.WOOD[2], (y - WALL_Y - 11) / (H - WALL_Y - 11)))
    for y in range(WALL_Y + 18, H, 9):
        d.line([(0, y), (W, y)], fill=P.WOOD[1])
        for x in range(int(hash01(y, 3) * 40), W, 46):
            d.line([(x, y - 8), (x, y)], fill=P.WOOD[1])


def _window(img, x0, y0, x1, y1):
    """A classroom window: sky, one soft cloud, white frame with a cross bar."""
    a = np.array(img)
    a[y0:y1, x0:x1] = P.pixel_sky(y1 - y0)[:, :x1 - x0]
    img.paste(Image.fromarray(a))
    c = P.cloud(18, 3)
    img.paste(c, (x0 + 3, y0 + 10), c)
    d = ImageDraw.Draw(img)
    d.rectangle([x0 - 3, y0 - 3, x1 + 2, y1 + 2], outline=P.CLOTH[3], width=3)
    d.rectangle([x0 - 3, y0 - 3, x1 + 2, y1 + 2], outline=P.OUTLINE)
    mx, my = (x0 + x1) // 2, (y0 + y1) // 2
    d.rectangle([mx - 1, y0, mx, y1], fill=P.CLOTH[3])
    d.rectangle([x0, my - 1, x1, my], fill=P.CLOTH[3])
    d.line([(x0 - 2, y1 + 3), (x1 + 2, y1 + 3)], fill=P.CLOTH[1])             # sill shadow


@lru_cache(None)
def class_bg():
    """Inside the classroom: windows, a chalkboard with a sum on it, a bookshelf, wooden floor."""
    a = np.zeros((H, W, 3), np.uint8)
    a[:WALL_Y] = P.pixel_sky(WALL_Y, [P.mix((236, 230, 200), (214, 206, 172), i / 7) for i in range(8)])
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    _floor_planks(d)
    _window(img, 8, 76, 40, 132)
    bx0, by0, bx1, by1 = 56, 74, 150, 124                                       # chalkboard
    d.rectangle([bx0 - 3, by0 - 3, bx1 + 3, by1 + 3], fill=P.WOOD[2], outline=P.OUTLINE)
    d.line([(bx0 - 3, by0 - 3), (bx1 + 3, by0 - 3)], fill=P.WOOD[4])
    d.rectangle([bx0, by0, bx1, by1], fill=BOARD)
    for i in range(70):
        d.point((bx0 + hash01(i, 74) * (bx1 - bx0), by0 + hash01(i, 75) * (by1 - by0)), fill=P.mix(BOARD, (210, 220, 210), 0.12))
    d.rectangle([bx0 - 5, by1 + 3, bx1 + 5, by1 + 6], fill=P.WOOD[3], outline=P.OUTLINE)
    chalk(img, '1 2 3', (bx0 + bx1) // 2, 90, 1)
    chalk(img, 'ABC', (bx0 + bx1) // 2, 108, 1)
    v = Volume(28, 58)                                                            # bookshelf
    v.box(0, 0, 27, 57, P.WOOD, roundx=0.5, roundy=0.1)
    shelf = v.finish()
    img.paste(shelf, (150, WALL_Y + 2 - shelf.height), shelf)
    d = ImageDraw.Draw(img)
    cols = [P.CAP, P.SHIRT, P.MONEY, P.LEMON, A.PURPLE]
    for r, sy in enumerate((WALL_Y - 50, WALL_Y - 32, WALL_Y - 14)):
        d.rectangle([153, sy, 175, sy + 13], fill=P.WOOD[0])
        x = 154
        for k in range(6):
            bw = 2 + int(hash01(k + r * 7, 77) * 2)
            col = cols[(k + r) % len(cols)]
            d.rectangle([x, sy + 3 + int(hash01(k, 78 + r) * 3), x + bw, sy + 13], fill=col[2])
            d.line([(x, sy + 3), (x, sy + 13)], fill=col[3])
            x += bw + 2
    return img


@lru_cache(None)
def lockers():
    """A row of school lockers, form-shaded, with vents and handles."""
    n, lw, lh = 9, 16, 62
    v = Volume(n * lw, lh)
    for k in range(n):
        v.box(k * lw, 0, k * lw + lw - 2, lh - 1, LOCKER if k % 3 != 1 else LOCKER2, roundx=0.6, roundy=0.15)
    im = v.finish()
    d = ImageDraw.Draw(im)
    for k in range(n):
        x = k * lw + 1
        col = (LOCKER if k % 3 != 1 else LOCKER2)
        for y in (6, 9, 12):
            d.line([(x + 4, y), (x + lw - 6, y)], fill=col[0])
        d.rectangle([x + lw - 6, 30, x + lw - 5, 35], fill=A.STEEL[3])
        d.point((x + lw - 6, 30), fill=A.STEEL[4])
    return im


@lru_cache(None)
def hallway_bg():
    """The school hallway: lockers, a notice board, a door, a checkered floor."""
    a = np.zeros((H, W, 3), np.uint8)
    a[:WALL_Y] = P.pixel_sky(WALL_Y, [P.mix((214, 230, 220), (186, 210, 200), i / 7) for i in range(8)])
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for y in range(52, 58):                                                       # ceiling light strip
        d.line([(0, y), (W, y)], fill=P.mix((255, 250, 226), (226, 236, 228), (y - 52) / 6))
    d.rectangle([0, WALL_Y - 4, W, WALL_Y + 2], fill=P.mix((120, 150, 150), (60, 80, 90), 0.3))   # skirting
    lk = lockers()
    ly = WALL_Y - 2 - lk.height
    img.paste(lk.crop((0, 0, 116, lk.height)), (-8, ly), lk.crop((0, 0, 116, lk.height)))
    img.paste(lk.crop((60, 0, lk.width, lk.height)), (148, ly), lk.crop((60, 0, lk.width, lk.height)))
    d = ImageDraw.Draw(img)
    d.rectangle([112, 82, 144, WALL_Y - 2], fill=P.WOOD[2], outline=P.OUTLINE)   # office door, standing on the floor
    d.rectangle([116, 99, 140, 126], fill=P.GLASS[2])
    d.line([(118, 122), (130, 101)], fill=P.GLASS[4])
    d.line([(113, 83), (113, WALL_Y - 3)], fill=P.WOOD[3])
    d.point([(138, 136), (138, 137)], fill=P.LEMON[3])
    d.rectangle([107, 86, 149, 95], fill=P.CLOTH[3], outline=P.OUTLINE)          # sign on the door, clear of the HUD
    P.shaded_text(img, 'OFFICE', 128, 91, INK, outline=None, shadow=None)
    d.rectangle([16, 76, 78, 98], fill=P.WOOD[1], outline=P.OUTLINE)             # notice board above the lockers
    d.rectangle([18, 78, 76, 96], fill=(196, 150, 104))
    for x, y, c in ((22, 80, P.CLOTH[3]), (40, 82, (250, 236, 150)), (58, 79, (200, 230, 250))):
        d.rectangle([x, y, x + 13, y + 9], fill=c)
        d.line([(x + 2, y + 3), (x + 10, y + 3)], fill=(110, 106, 140))
        d.point((x + 6, y), fill=P.CAP[2])
    f = np.array(img)                                                             # checkered floor
    for y in range(WALL_Y + 2, H, 10):
        for x in range(0, W, 10):
            base = (222, 220, 206) if (x + y) // 10 % 2 else (168, 184, 192)
            f[y:y + 10, x:x + 10] = base
            f[y, x:x + 10] = P.mix(base, (255, 255, 240), 0.3)
            if y + 9 < H:
                f[y + 9, x:x + 10] = P.mix(base, (40, 40, 70), 0.25)
    f[WALL_Y + 2:WALL_Y + 5] = (f[WALL_Y + 2:WALL_Y + 5] * 0.72).astype(np.uint8)
    return Image.fromarray(f)


# ---------------------------------------------------------------- 0. hook: the scary chalkboard
SCRIBBLES = [('2008 CRASH', 90, 64, 2), ('CDO', 34, 92, 1), ('MBS', 140, 90, 1), ('LEVERAGE', 60, 112, 1),
             ('SWAPS?!', 134, 120, 1), ('AAA', 30, 140, 1), ('SUBPRIME', 108, 146, 1)]


def s_hook(img, t):
    img.paste(classroom_bg())
    d = ImageDraw.Draw(img)
    for i, (s, x, y, k) in enumerate(SCRIBBLES):
        if t >= 0.15 + i * 0.25:
            chalk(img, s, x, y, k)
    for i in range(5):                                         # arrows and squiggles between the words
        if t >= 0.9 + i * 0.25:
            x, y = 20 + hash01(i, 5) * 130, 98 + hash01(i, 6) * 46
            pts = [(x + k * 4, y + (2 if k % 2 else -2)) for k in range(6)]
            d.line(pts, fill=CHALK[2])
    ex = lerp(-10, 190, ease_io(prog(t, 3.42, 4.42)))         # the eraser wipes it all away
    if t >= 3.42:
        clean_board(img, ex)
    if 3.42 <= t < 4.5:
        e = eraser()
        ey = 104 + math.sin(t * 26) * 22
        img.paste(e, (int(ex - e.width // 2), int(ey - e.height // 2)), e)
        for i in range(6):
            px, py = ex - 8 - hash01(i, int(t * 30)) * 18, ey + (hash01(i, int(t * 30) + 1) - 0.5) * 16
            d.point((px, py), fill=CHALK[3])
    if t >= 4.9:                                                # ...and a cookie pops in
        p = back_out(prog(t, 4.9, 5.12))
        c = cookie(15) if p < 0.6 else cookie(31)
        img.paste(c, (90 - c.width // 2, int(104 - c.height // 2 + (1 - p) * 10)), c)
        sparkles(img, t, [(60, 86), (122, 92), (70, 126), (116, 124)])
    if t < 1.6:
        mood, pose = 'happy', 'wave'
    elif t < 3.35:
        mood, pose = 'shock', 'stand'
    elif t < 4.9:
        mood, pose = 'idle', 'point'
    else:
        mood, pose = 'happy', 'cheer'
    host(img, t, mood, pose, x=90, y=GROUND + 8, outfit='gradcap', signs=mood == 'shock')


# ---------------------------------------------------------------- 1. the note
def s_note(img, t):
    school(img, t)
    mx, kx = 76, 140
    lent = t >= 6.75
    blit(img, max_kid('hold', 'grin'), mx, FEET, scale=2, ground=True)
    blit(img, A.crowd_person(3, pose='hold', face='happy' if t < 6.75 else 'grin'), kx, FEET, scale=2, flip=True,
         ground=True)
    if not lent and t < 6.15:
        blit(img, cookie(9), *held(FEET, mx), anchor='mm')
    fly(img, cookie(9), t, 6.15, 0.6, held(FEET, mx), held(FEET, kx), arc=26)
    if lent and t < 8.4:
        blit(img, cookie(9), *held(FEET, kx), anchor='mm')
    if 8.4 <= t < 9.55:                                         # writing the note
        hx, hy = held(FEET, kx)
        blit(img, note('good'), hx, hy + (int(t * 12) % 2), anchor='mm')
    if t >= 9.55:
        p = back_out(prog(t, 9.55, 9.8))
        nt = iou(extra=t >= 10.78)
        y = int(lerp(150, 98, p))
        if p > 0.05:
            img.paste(nt, (108 - nt.width // 2, y - nt.height // 2), nt)
        blit(img, note('good'), *held(FEET, mx), anchor='mm')
    host(img, t, 'happy' if t < 9.5 else 'idle', 'point' if 9.6 <= t < 11.0 else 'stand')


# ---------------------------------------------------------------- 2. lending to kids with no cookies
LINE_X = (102, 130, 158)
LEND_T = (13.50, 14.15, 14.80)


def s_borrowers(img, t):
    img.paste(class_bg())
    mx = 66
    blit(img, max_kid('hold', 'grin'), mx, FEET, scale=2, ground=True)
    bx, by = held(FEET, mx)
    blit(img, basket(), bx, by + 4, anchor='mm')
    for i in reversed(range(3)):
        ti = 12.3 + i * 0.25
        p = ease_out(prog(t, ti, ti + 0.9))
        x = lerp(200 + i * 26, LINE_X[i], p)
        walking = p < 1
        got = t >= LEND_T[i] + 0.5
        face = 'tongue' if got else 'o'
        pose = 'walk' if walking else 'hold'
        blit(img, A.crowd_person(i + 5, pose=pose, face=face, step=int(t * 8) + i), x, FEET, scale=2, flip=True,
             ground=True)
        if not walking:
            pockets(img, int(x), FEET)
        if got:
            blit(img, cookie(9), *held(FEET, x), anchor='mm')
        fly(img, cookie(9), t, LEND_T[i], 0.5, (bx, by - 4), held(FEET, LINE_X[i]), arc=20 + 6 * i)
    if 14.3 <= t < 16.0:
        no_cookie_bubble(img, LINE_X[0] + 2, 128, tail_x=LINE_X[0])
    if 16.0 <= t < 17.2:
        no_cookie_bubble(img, LINE_X[2] - 6, 128, tail_x=LINE_X[2])
    host(img, t, 'happy' if t >= 16.1 else 'idle', 'stand')


# ---------------------------------------------------------------- 3. stuffing notes into lunchboxes
TABLE_X, TABLE_TOP = 100, 172
BOX_X = (100, 124, 148)
PILE_X = 66


def s_lunchbox(img, t):
    school(img, t)
    tb = table()
    shrug = 17.9 <= t < 19.8
    blit(img, max_kid('cheer' if shrug else 'idle', 'tongue' if shrug else 'grin'), 80, TABLE_TOP + 14, scale=2)
    P.local_shadow(img, TABLE_X, GROUND + 1, tb.width * 0.95, 3)
    img.paste(tb, (TABLE_X - tb.width // 2, TABLE_TOP), tb)
    # the pile of notes (green = can pay, red = can't), shrinking as they go into boxes
    n_flown = sum(1 for k in range(8) if t >= 20.45 + k * 0.3 + 0.35)
    kinds = ['good', 'bad', 'good', 'bad', 'bad', 'good', 'bad', 'good']
    for k in range(8 - n_flown):
        blit(img, note(kinds[k]), PILE_X + (k % 2) * 4 - 2, TABLE_TOP + 1 - k * 2, anchor='mb')
    closed = t >= 23.6
    sold = [t >= 24.4 + i * 0.5 for i in range(3)]
    for i, x in enumerate(BOX_X):
        if sold[i]:
            continue
        jig = round(math.sin(t * 40 + i) * 1.5) if 23.1 <= t < 23.6 else 0
        bx = lunchbox(i, opened=not closed)
        blit(img, bx, x + jig, TABLE_TOP + 1, anchor='mb')
        if not closed:
            lid = lid_sprite(i)
            img.paste(lid, (x - lid.width // 2 + jig, TABLE_TOP - bx.height - 3), lid)
    for k in range(8):
        fly(img, note(kinds[k]), t, 20.45 + k * 0.3, 0.35, (PILE_X, TABLE_TOP - 8 - (7 - k) * 2),
            (BOX_X[k % 3], TABLE_TOP - 8), arc=18)
    for i, x in enumerate(BOX_X):                                # sold: box flies to the buyer, cookies come back
        fly(img, lunchbox(i), t, 24.4 + i * 0.5, 0.45, (x, TABLE_TOP - 7), held(FEET, 162), arc=14)
        for c in range(3):
            fly(img, cookie(7), t, 24.75 + i * 0.5 + c * 0.1, 0.4, held(FEET, 162), (PILE_X + c * 4 - 4, TABLE_TOP - 4), arc=26)
    earned = sum(1 for i in range(3) for c in range(3) if t >= 24.75 + i * 0.5 + c * 0.1 + 0.4)
    for c in range(earned):
        blit(img, cookie(7), PILE_X - 6 + (c % 4) * 5, TABLE_TOP + 1 - (c // 4) * 4, anchor='mb')
    if t >= 24.3:
        blit(img, A.crowd_person(8, pose='hold', face='money'), 162, FEET, scale=2, flip=True, ground=True)
    host(img, t, 'think', 'stand', signs=True)


# ---------------------------------------------------------------- 4. the gold star
DESK_X, DESK_TOP = 118, 168
STAR_T = (29.72, 29.94, 30.16)
SBOX_X = (80, 102, 124)


def s_star(img, t):
    img.paste(hallway_bg())
    if t < 28.0:
        face = 'happy'
    elif t < 29.1:
        face = 'o'                                              # a big yawn
    elif t < 30.8:
        face = 'wink'
    else:
        face = 'grin'
    glance = 27.5 <= t < 28.0 and int(t * 6) % 2
    box = blit(img, monitor_kid('point' if 30.8 <= t < 31.8 else 'idle', face), 154, DESK_TOP + 22, scale=2,
               flip=bool(glance))
    sash(img, box, flip=bool(glance))
    dk = desk()
    P.local_shadow(img, DESK_X, GROUND + 1, dk.width, 3)
    img.paste(dk, (DESK_X - dk.width // 2, DESK_TOP), dk)
    for i, x in enumerate(SBOX_X):
        has = t >= STAR_T[i] + 0.08
        blit(img, lunchbox(i, has_star=has), x, DESK_TOP + 1, anchor='mb')
        if STAR_T[i] <= t < STAR_T[i] + 0.08:
            s = star(15)
            img.paste(s, (x - s.width // 2, DESK_TOP - 12), s)
    if 28.0 <= t < 29.1:
        P.shaded_text(img, 'Z', 170, 128 - int((t - 28.0) * 10), P.CLOTH)
    if t >= 30.2:
        sparkles(img, t, [(SBOX_X[0] - 6, DESK_TOP - 14), (SBOX_X[1] + 7, DESK_TOP - 16), (SBOX_X[2] - 5, DESK_TOP - 13)])
    if 30.75 <= t < 32.0:
        text_bubble(img, 'SUPER SAFE!', 126, 122, tail_x=148)
    host(img, t, 'happy' if t < 32.0 else 'idle', 'stand')


# ---------------------------------------------------------------- 5. borrowing to buy more
BIG_X = 132
STACK_X = 162                  # the tower stands on the ground beside the big kid, clear of his face
FRIENDS_X = (64, 98)


def stack(img, x, top_y, n, t, wobble=1.0, fall=None):
    """A tower of lunchboxes standing at (x, top_y); fall = 0..1 tumbles it to the ground (forward and right)."""
    for i in range(n):
        sw = math.sin(t * 4.5 + i * 0.6) * i * 0.35 * wobble
        bx, by = x + sw, top_y - i * 12
        rot = False
        if fall is not None:
            f = clamp(fall * 1.6 - i * 0.06)
            gx = x - 8 + (i % 3) * 9 + (i // 3) * 3
            gy = GROUND + 8 - (i // 3) * 10
            bx, by = lerp(bx, gx, ease_in(f)), lerp(by, gy, ease_in(f)) - math.sin(f * math.pi) * 12
            rot = f > 0.3 and i % 3 == 1
        spr = lunchbox(i, has_star=True)
        if rot:
            spr = spr.transpose(Image.ROTATE_90)
        blit(img, spr, bx, by, anchor='mb')


def stack_size(t):
    n = 2 + (t >= 34.4)
    for k, tk in enumerate((36.7, 37.05, 37.4, 37.75, 38.1, 38.45)):
        n += t >= tk
    return n


def s_borrow(img, t):
    school(img, t)
    P.local_shadow(img, STACK_X, GROUND + 4, 24, 3)
    stack(img, STACK_X, GROUND + 5, stack_size(t), t)
    blit(img, big_kid('point', 'money'), BIG_X, FEET, scale=2, ground=True)
    greedy = t < 35.6
    for i, x in enumerate(FRIENDS_X):
        blit(img, A.crowd_person(i + 1, pose='hold', face='money' if greedy else 'grin'), x, FEET, scale=2, ground=True)
    for k in range(6):                                          # cookies passed down the chain to the big kid
        t0 = 36.25 + k * 0.35
        src = held(FEET, FRIENDS_X[k % 2])
        fly(img, cookie(7), t, t0, 0.4, (src[0], src[1] - 2), (BIG_X - 4, FEET - 18), arc=22)
    host(img, t, 'money' if t < 35.8 else 'shock', 'stand', outfit='tie', signs=t >= 35.8)


# ---------------------------------------------------------------- 6a. payback day
PAYERS_X = (66, 96, 126)


def s_payback(img, t):
    school(img, t, banner=True)
    ring = 39.1 <= t < 40.6
    b = bell()
    bx = 90 + (round(math.sin(t * 30) * 2) if ring else 0)
    img.paste(b, (bx - b.width // 2, 55), b)
    if ring:
        d = ImageDraw.Draw(img)
        for side in (-1, 1):
            for k in range(2):
                x = 90 + side * (12 + k * 4)
                d.line([(x, 58 + k), (x + side, 64 - k)], fill=P.LEMON[4])
    asking = t >= 40.3
    blit(img, max_kid('point' if asking else 'idle', 'o' if t >= 42.2 else 'grin'), 160, FEET, scale=2, flip=True,
         ground=True)
    cant = t >= 41.3
    for i, x in enumerate(PAYERS_X):
        shrug = cant and int((t - 41.3) * 3 + i) % 3 != 0
        blit(img, A.crowd_person(i + 5, pose='cheer' if shrug else 'idle', face='sad' if cant else 'happy', sweat=cant),
             x, FEET, scale=2, ground=True)
        if cant:
            pockets(img, x, FEET)
    if asking and t < 41.3:
        text_bubble(img, 'PAY UP!', 154, 130, tail_x=160)
    host(img, t, 'shock', 'stand', signs=True)


# ---------------------------------------------------------------- 6b. the lunchbox full of useless notes
def s_spill(img, t):
    school(img, t)
    tb = table()
    P.local_shadow(img, TABLE_X, GROUND + 1, tb.width * 0.95, 3)
    img.paste(tb, (TABLE_X - tb.width // 2, TABLE_TOP), tb)
    opened = t >= 44.7
    lb = lunchbox(0, has_star=True, opened=opened, big=True)
    jig = round(math.sin(t * 50) * 1.5) if 44.2 <= t < 44.7 else 0
    blit(img, lb, TABLE_X + jig, TABLE_TOP + 1, anchor='mb')
    if opened:
        lid = lid_sprite(0, big=True)
        lp = ease_out(prog(t, 44.7, 45.0))
        img.paste(lid, (int(TABLE_X - lid.width // 2 + 20 * lp), int(TABLE_TOP - lb.height - 4 - 14 * lp)), lid)
        useless = t >= 45.4
        for i in range(14):                                     # crumpled notes burst out and drift down
            t0 = 44.75 + i * 0.07
            age = t - t0
            if age < 0:
                continue
            vx = (hash01(i, 31) - 0.5) * 70
            vy = -70 - hash01(i, 32) * 40
            x = TABLE_X + vx * age + math.sin(age * 5 + i) * 4
            y = TABLE_TOP - 18 + vy * age + 75 * age * age
            y = min(y, TABLE_TOP - 2 if abs(x - TABLE_X) < 50 else GROUND + 2)
            if 60 <= y:                                         # stay clear of the HUD and step badge
                kind = 'grey' if useless else ('bad' if i % 3 else 'good')
                blit(img, note(kind), x, y, anchor='mm')
    host(img, t, 'shock' if t < 45.4 else 'sad', 'stand', signs=True)


# ---------------------------------------------------------------- 6c. the tower falls
def s_topple(img, t):
    school(img, t)
    fell = t >= 46.85
    face = 'money' if not fell else ('o' if t < 47.9 else 'sad')
    if not fell:
        P.local_shadow(img, STACK_X, GROUND + 4, 24, 3)
    blit(img, big_kid('point' if not fell else 'cheer', face, 0), BIG_X, FEET, scale=2, ground=True)
    fall = prog(t, 46.85, 47.7) if fell else None
    stack(img, STACK_X, GROUND + 5, 9, t, wobble=1.0 + 1.4 * prog(t, 46.45, 46.85), fall=fall)
    for i, x in enumerate(FRIENDS_X):
        sad_t = 49.45 if i == 0 else 48.3
        sad = t >= sad_t
        hop = -int(3 * math.sin(math.pi * prog(t, sad_t, sad_t + 0.25)))
        blit(img, A.crowd_person(i + 1, pose='idle', face='sad' if sad else 'happy', sweat=sad), x, FEET + hop, scale=2,
             ground=True)
        if sad:
            text_bubble(img, '?', x, 128)
    if 47.9 <= t < 48.3:
        text_bubble(img, '?', BIG_X, 128)
    host(img, t, 'shock' if t < 48.3 else 'sad', 'stand', signs=True)


# ---------------------------------------------------------------- 7. the freeze
def s_freeze(img, t):
    school(img, t)
    apart = ease_out(prog(t, 53.55, 54.0))
    for i, (x, flip) in enumerate(((58 - 10 * apart, False), (150 + 10 * apart, True))):
        blit(img, A.crowd_person(i + 1, pose='hold', face='sad' if i else 'o'), x, FEET, scale=2, flip=flip, ground=True)
        blit(img, cookie(9), *held(FEET, x), anchor='mm')
    blit(img, A.crowd_person(7, pose='point', face='sad' if t >= 53.55 else 'o'), 104, FEET, scale=2, flip=True,
         ground=True)
    if 51.6 <= t < 53.4:
        text_bubble(img, 'MINE!', 58, 126, tail_x=58)
    if t >= 53.6:
        text_bubble(img, 'NO!', 154, 126, tail_x=152)
    cold = prog(t, 50.7, 52.2)
    a = np.array(img).astype(np.float32)
    a = a * (1 - 0.32 * cold) + np.array([176, 206, 246]) * 0.32 * cold
    img.paste(Image.fromarray(a.astype(np.uint8)))
    d = ImageDraw.Draw(img)
    for i in range(46):                                         # snow
        x = (hash01(i, 120) * W + math.sin(t * 2 + i) * 5) % W
        y = (hash01(i, 121) * 260 + (t - 50.5) * (14 + 10 * hash01(i, 122))) % 260 - 10
        if y > 46 and cold > 0.2:
            d.point((x, y), fill=(250, 252, 255))
            if i % 4 == 0:
                d.point([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], fill=(214, 232, 252))
    host(img, t, 'sad', 'stand', signs=True)


# ---------------------------------------------------------------- 8. the reveal
ROWS = [  # (y, left appears, swap time, label left, label right)
    (60, 55.36, 56.40, 'COOKIES', 'MONEY'),
    (92, 57.22, 57.95, 'NOTES', 'HOME LOANS'),
    (144, 58.86, 60.30, '', 'BANK'),
]


def s_reveal(img, t):
    img.paste(classroom_bg())
    lx, rx = 46, 128
    for k, (y, t_in, t_swap, l_lab, r_lab) in enumerate(ROWS):
        if t < t_in:
            continue
        p = back_out(prog(t, t_in, t_in + 0.2))
        dy = round((1 - p) * 6)
        if k == 0:
            left, right = cookie(17), big_coin()
        elif k == 1:
            left, right = iou_small(), loan_paper()
        else:
            left, right = big_kid('idle', 'money'), bank()
        if k < 2:
            blit(img, left, lx, y + dy, anchor='mm')
            chalk(img, l_lab, lx, y + (13 if k == 0 else 18))
        else:
            blit(img, left, lx, y + 16 + dy, anchor='mb')
        if t >= t_swap:
            chalk(img, '>', 88, y)
            q = back_out(prog(t, t_swap, t_swap + 0.22))
            if k < 2:
                blit(img, right, rx, y + round((1 - q) * 6), anchor='mm')
                chalk(img, r_lab, rx, y + (13 if k == 0 else 18))
            else:
                blit(img, right, rx, y + 18 + round((1 - q) * 6), anchor='mb')
            puff(img, rx, y if k < 2 else y - 4, t, t_swap, r=16)
    host(img, t, 'think' if t < 60.3 else 'happy', 'point')


@lru_cache(None)
def iou_small():
    """The note at board size: paper with 'I O U' on it."""
    w, h = 22, 16
    a = np.zeros((h, w, 4), np.uint8)
    a[..., 3] = 255
    a[..., :3] = PAPER
    a[:, 0:2, :3] = P.MONEY[2]
    a[h - 1, :, :3] = P.mix(PAPER, (60, 50, 90), 0.2)
    im = Image.fromarray(a, 'RGBA')
    P.shaded_text(im, 'IOU', 12, 8, INK, outline=None, shadow=None)
    return P.outline_img(im)


# US stock market (S&P 500), quarterly, 2006 Q1 to 2009 Q2: the peak in late 2007, the fall through 2008
SP500 = [1295, 1270, 1336, 1418, 1421, 1503, 1527, 1468, 1323, 1280, 1166, 903, 798, 919]
CHART = (26, 160, 84, 148)          # x0, x1, y_top, y_bottom on the board
PINK_CHALK = [(150, 96, 112), (206, 128, 146), (242, 160, 178), (252, 196, 208), (255, 228, 234)]


def chart_pt(k):
    x0, x1, yt, yb = CHART
    v = SP500[k]
    return x0 + (x1 - x0) * k / (len(SP500) - 1), yb - (yb - yt) * (v - 700) / (1600 - 700)


def s_y2008(img, t):
    img.paste(classroom_bg())
    d = ImageDraw.Draw(img)
    x0, x1, yt, yb = CHART
    p_axes = prog(t, 61.72, 61.9)
    if p_axes > 0:
        d.line([(x0, yt - 4), (x0, yt - 4 + (yb - yt + 4) * p_axes)], fill=CHALK[3])
        d.line([(x0, yb), (x0 + (x1 - x0) * p_axes, yb)], fill=CHALK[3])
        chalk(img, 'STOCKS', x0 + 2, yt - 10, anchor='lm')
        for k, yr in enumerate(('06', '07', '08', '09')):
            chalk(img, yr, x0 + 8 + k * 36, yb + 6)
    drawn = prog(t, 61.9, 62.45) * (len(SP500) - 1)              # the line draws itself in chalk
    for k in range(len(SP500) - 1):
        if drawn <= k:
            break
        a, b = chart_pt(k), chart_pt(k + 1)
        f = min(1.0, drawn - k)
        b = (lerp(a[0], b[0], f), lerp(a[1], b[1], f))
        d.line([a, b], fill=PINK_CHALK[2] if k >= 7 else CHALK[4], width=2)   # the 2008 fall in pink chalk
    if t >= 62.36:                                                # "That's 2008": title pops, the drop gets a label
        p = back_out(prog(t, 62.36, 62.6))
        chalk(img, '2008', 112, 66 + round((1 - p) * 8), 2)
        lx, ly = chart_pt(12)
        P.shaded_text(img, 'CRASH!', lx, ly - 30, PINK_CHALK, outline=None, shadow=None)
        sparkles(img, t, [(150, 60), (78, 64)])
    host(img, t, 'shock' if t >= 62.3 else 'idle', 'point' if t < 62.3 else 'stand', signs=t >= 62.3)


# ---------------------------------------------------------------- 9. sign-off
def s_cta(img, t):
    school(img, t)
    sx, kx = 72, 130
    waving = t >= 66.75
    host(img, t, 'think' if t < 64.2 else 'happy', 'wave' if waving else 'stand', x=sx, y=GROUND + 8)
    paid = t >= 66.3
    blit(img, A.crowd_person(3, pose='wave' if waving else 'hold', face='grin'), kx, FEET, scale=2, flip=True, ground=True)
    fly(img, cookie(9), t, 64.3, 0.55, (sx + 12, GROUND - 14), held(FEET, kx), arc=22)
    if 64.85 <= t < 65.9:
        blit(img, cookie(9), *held(FEET, kx), anchor='mm')
    fly(img, cookie(9), t, 65.9, 0.45, held(FEET, kx), (sx + 14, GROUND - 14), arc=22)
    if paid and not waving:
        blit(img, cookie(9), sx + 14, GROUND - 14, anchor='mm')
    if paid:
        sparkles(img, t, [(sx + 24, GROUND - 26), (kx - 18, 132), (100, 118)])
    if waving:
        text_bubble(img, 'FOLLOW!', 84, 156, tail_x=sx + 4)


SCENE_FN = {'hook': s_hook, 'note': s_note, 'borrowers': s_borrowers, 'lunchbox': s_lunchbox, 'star': s_star,
            'borrow': s_borrow, 'payback': s_payback, 'spill': s_spill, 'topple': s_topple, 'freeze': s_freeze,
            'reveal': s_reveal, 'y2008': s_y2008, 'cta': s_cta}


# ---------------------------------------------------------------- overlays
def shake_offset(t, fi):
    amp = 0.0
    for t0, a, dur in SHAKES:
        if t0 <= t < t0 + dur:
            amp = max(amp, a * (1 - (t - t0) / dur))
    if amp < 0.5:
        return 0, 0
    return round((hash01(fi, 101) * 2 - 1) * amp), round((hash01(fi, 102) * 2 - 1) * amp)


def wipe(img, t):
    for c in CUTS:
        dt = abs(t - c)
        if dt < 0.2:
            p = 1 - dt / 0.2
            d = ImageDraw.Draw(img)
            for by in range(0, H, 16):
                for bx in range(0, W, 16):
                    order = bx / W * 0.4 + by / H * 0.6
                    s = 16 * clamp(p * 1.6 - order * 0.6)
                    if s >= 1:
                        cx, cy = bx + 8, by + 8
                        d.rectangle([cx - s / 2, cy - s / 2, cx + s / 2 - 1, cy + s / 2 - 1], fill=P.LEMON[2])


HUD_COOKIE = None


def hud(img, t):
    """Cookie counter (same panel and step badge as the channel's money counter)."""
    global HUD_COOKIE
    if HUD_COOKIE is None:
        HUD_COOKIE = cookie(15)
    step, lt = step_at(t)
    if step:
        by = int(lerp(40, 52, back_out(prog(lt, 0.05, 0.3))))
        a = np.array(img)
        for yy in range(by, by + 12):
            a[yy, 66:115] = P.mix(P.LEMON[3], P.LEMON[1], (yy - by) / 11)
        a[by, 66:115] = P.OUTLINE; a[by + 11, 66:115] = P.OUTLINE; a[by:by + 12, 66] = P.OUTLINE; a[by:by + 12, 114] = P.OUTLINE
        a[by + 1, 67:114] = P.LEMON[4]
        img.paste(Image.fromarray(a))
        m = text_mask(f'STEP {step}')
        ys, xs = np.nonzero(m)
        ox, oy = 90 - m.shape[1] // 2, by + 3
        for y, x in zip(ys, xs):
            img.putpixel((ox + x, oy + y), (60, 30, 44))
    a = np.array(img)
    x0, y0, x1, y1 = 18, 20, 162, 46
    frozen = FROZEN[0] <= t < FROZEN[1]
    top, bot = ((44, 50, 96), (18, 20, 46)) if not frozen else ((92, 120, 170), (40, 56, 104))
    a[y0 + 2:y1 + 3, x0 + 1:x1 + 2] = (a[y0 + 2:y1 + 3, x0 + 1:x1 + 2] * 0.5).astype(np.uint8)
    for yy in range(y0, y1 + 1):
        a[yy, x0:x1 + 1] = P.mix(top, bot, (yy - y0) / (y1 - y0))
    a[y0, x0:x1 + 1] = P.OUTLINE; a[y1, x0:x1 + 1] = P.OUTLINE
    a[y0:y1 + 1, x0] = P.OUTLINE; a[y0:y1 + 1, x1] = P.OUTLINE
    a[y0 + 1, x0 + 1:x1] = (90, 100, 160) if not frozen else (190, 214, 246)
    a[y1 - 1, x0 + 1:x1] = (12, 12, 30)
    img.paste(Image.fromarray(a))
    img.paste(HUD_COOKIE, (x0 + 6, (y0 + y1) // 2 - HUD_COOKIE.height // 2 + 1), HUD_COOKIE)
    v, trend = money_at(t)
    cy = (y0 + y1) // 2 + 1
    if t < SCENES[1][0]:
        P.shaded_text(img, '2008', 98, cy, P.LEMON, scale=2)
        return
    r = A.GLASS if frozen else P.MONEY if trend > 0 else P.CAP if trend < 0 else P.CLOTH
    P.shaded_text(img, f'{v}', 78, cy, r, scale=2)
    P.shaded_text(img, 'COOKIES', 132, cy, r if frozen else P.CLOTH)
    if frozen:                                                 # frost: icicles hang off the panel
        d = ImageDraw.Draw(img)
        for i, x in enumerate((24, 34, 46, 56, 126, 138, 148, 156)):
            L = 2 + int(hash01(i, 130) * 3)
            d.polygon([(x - 2, y1 + 1), (x + 2, y1 + 1), (x, y1 + 1 + L)], fill=(214, 236, 255))
            d.point((x - 1, y1 + 1), fill=(255, 255, 255))
        for x, y in ((x0 + 2, y0 + 2), (x1 - 3, y0 + 2), (x0 + 2, y1 - 3), (x1 - 3, y1 - 3)):
            d.point([(x, y), (x + 1, y), (x, y + 1)], fill=(230, 244, 255))


def scene_at(t):
    name = SCENES[0][1]
    for s, n in SCENES:
        if t >= s:
            name = n
    return name


# ---------------------------------------------------------------- camera
# Shots: (start, pixel size, focus x, focus y, move duration). Pixel size is output pixels per art pixel:
# 6 is the normal wide shot, 12 a 2x close-up. Shots hold on whole numbers so every art pixel stays square;
# only the short snap between two shots passes through in-between sizes. Focus is in scene coordinates and
# lands in the middle of the picture area above the captions. A move duration of 0 is a hard cut.
SPROUT_CU = (12, 40, 182)            # the running gag: a close-up on Sprout for every "What could go wrong?"
CAM = [
    (0.00, 6, 90, 122, 0), (0.15, 7, 90, 132, 0.3), (2.25, 12, 90, 182, 0.18),
    (3.35, 6, 90, 122, 0.25), (4.90, 8, 90, 140, 0.2),
    (5.60, 7, 80, 150, 0), (6.00, 7, 112, 150, 1.4), (8.30, 9, 140, 160, 0.2), (9.55, 8, 108, 118, 0.25),
    (12.20, 7, 140, 150, 0), (12.40, 7, 100, 150, 1.4), (14.00, 7, 116, 150, 1.8), (16.10, *SPROUT_CU, 0.15),
    (17.20, 9, 96, 152, 0), (20.30, 9, 112, 158, 0.25), (23.10, 10, 124, 160, 0.15), (24.30, 6, 90, 140, 0.25),
    (26.60, 7, 118, 150, 0), (27.90, 12, 154, 150, 0.15), (29.45, 9, 102, 156, 0.2), (30.70, 8, 120, 140, 0.2),
    (32.05, *SPROUT_CU, 0.15),
    (33.20, 6, 90, 140, 0), (35.70, 8, 150, 170, 0.2), (36.20, 8, 150, 118, 2.2),
    (38.85, 12, 90, 53, 0), (39.70, 6, 90, 140, 0.5), (41.30, 8, 96, 150, 0.2), (42.25, *SPROUT_CU, 0.15),
    (43.60, 8, 100, 150, 0), (44.70, 9, 100, 140, 0.15), (45.40, 7, 100, 132, 0.6),
    (46.45, 8, 140, 142, 0), (46.85, 6, 90, 140, 0.15), (48.20, 8, 82, 152, 0.3),
    (50.50, 7, 60, 150, 0), (50.60, 7, 124, 150, 1.9), (52.55, *SPROUT_CU, 0.15), (53.50, 9, 104, 150, 0.15),
    (54.85, 7, 90, 116, 0), (60.30, 8, 124, 111, 0.2), (61.40, 7, 90, 116, 0.2),
    (61.70, 7, 92, 116, 0),
    (63.35, 7, 100, 150, 0), (66.75, 12, 66, 182, 0.25),
]
OUT_W, OUT_H = W * 6, H * 6
CENTER = (540, 840)                  # output pixel where the focus lands


def camera_at(t):
    p, fx, fy = 6.0, 90.0, 122.0
    for t0, p1, x1, y1, dur in CAM:
        if t < t0:
            break
        if dur and t < t0 + dur:
            e = ease_io((t - t0) / dur)
            return lerp(p, p1, e), lerp(fx, x1, e), lerp(fy, y1, e)
        p, fx, fy = p1, x1, y1
    return p, fx, fy


def view_x(t):
    """Left and right scene x the camera sees at time t."""
    p, fx, _ = camera_at(t)
    fx = clamp(fx, CENTER[0] / p, W - (OUT_W - CENTER[0]) / p)
    return fx - CENTER[0] / p, fx + (OUT_W - CENTER[0]) / p


def host_face_y(t):
    """Output y of Sprout's face when it stands in its corner (captions start around y 1340)."""
    p, _, fy = camera_at(t)
    fy = clamp(fy + SHIFT, CENTER[1] / p, H - (OUT_H - CENTER[1]) / p) - SHIFT
    return CENTER[1] + (HOST[1] - 17 - fy) * p


def in_shot(t, x0, x1):
    l, r = view_x(t)
    return l <= x0 and x1 <= r


def shoot(a, p, fx, fy):
    """Frame the logical picture a (display coordinates) through the camera, straight to output pixels."""
    fy += SHIFT
    fx = clamp(fx, CENTER[0] / p, W - (OUT_W - CENTER[0]) / p)
    fy = clamp(fy, CENTER[1] / p, H - (OUT_H - CENTER[1]) / p)
    xs = np.clip(np.floor((np.arange(OUT_W) - CENTER[0]) / p + fx).astype(int), 0, W - 1)
    ys = np.clip(np.floor((np.arange(OUT_H) - CENTER[1]) / p + fy).astype(int), 0, H - 1)
    return a[ys][:, xs]


def render_logical(t, fi=0):
    """The finished 1080x1920 frame minus captions: the scene through the camera, the HUD on top at 6x."""
    _FRAME[0] = fi
    img = Image.new('RGB', (W, H), P.OUTLINE)
    SCENE_FN[scene_at(t)](img, t)
    full = Image.new('RGB', (W, H))
    row = np.array(img)[0]
    cols, counts = np.unique(row, axis=0, return_counts=True)
    full.paste(tuple(int(v) for v in cols[counts.argmax()]), (0, 0, W, SHIFT))   # sky colour above the scene
    full.paste(img.crop((0, 0, W, H - SHIFT)), (0, SHIFT))
    dx, dy = shake_offset(t, fi)
    if dx or dy:
        full = ImageChops.offset(full, dx, dy)
    big = shoot(np.array(full), *camera_at(t))
    under = big[::6, ::6].copy()                                  # the HUD is drawn over what the camera sees
    over = Image.fromarray(under)
    wipe(over, t)
    hud(over, t)
    over = np.array(over)
    m = (over != under).any(-1).repeat(6, 0).repeat(6, 1)
    big[m] = over.repeat(6, 0).repeat(6, 1)[m]
    return big
