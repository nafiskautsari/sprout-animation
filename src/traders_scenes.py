"""Most day traders quit: every scene of the Short, painted style, Sprout hosting.

Render with  python src/render.py --video traders --style painted --mascot sprout
Timings live in traders_timeline.py; the story is in scripts/traders_quit/SCRIPT.md.
Sprout tries day trading first (and panics), then learns the lazy way: buy the whole haystack.
"""
import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw

import painted as P
import painted_assets as A
import sprout
from pixel import W, H, GROUND, FPS, hash01, prog, lerp, ease_out, ease_io, back_out, clamp, blit, text_mask
from traders_timeline import CUTS, SCENES, SHAKES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VO = os.path.join(ROOT, 'voice-over', 'vo-most-traders-quit.mp3')
SHIFT = 18                     # scenes are drawn 18px higher than shown, freeing the bottom for captions
FEET = GROUND + 4              # where Sprout stands in a wide shot (face stays above the captions)
_FRAME = [0]

INK = A.ramp((34, 30, 64), cool=(14, 10, 30), warm=(70, 66, 110))
LEAF = P.ramp((96, 170, 80))
BARK = P.ramp((132, 84, 60))
FELT = P.ramp((44, 140, 96))
HAY = P.ramp((236, 188, 86), cool=(150, 80, 50))
ROBOT = P.ramp((124, 132, 176))
RED = P.CAP
GREEN = P.MONEY
GREY = P.ramp((150, 150, 172))
INK_GREEN = A.ramp((30, 104, 60), cool=(10, 44, 30), warm=(60, 150, 80))
INK_GREY = A.ramp((84, 82, 112), cool=(40, 38, 64), warm=(120, 118, 150))
NAVY = P.ramp((52, 70, 120))
PAPER = (250, 246, 226)
CANDLE_UP, CANDLE_DN = (110, 220, 120), (240, 84, 84)


# ---------------------------------------------------------------- Sprout (the host)
@lru_cache(None)
def _talk():
    return sprout.mouth_track(VO, FPS)


def host(img, t, mood='idle', pose='stand', x=90, y=FEET, outfit=None, flip=False, signs=False, ground=True):
    """Sprout, lip-synced to the VO. Always drawn from sprout.py, never redrawn here."""
    fi = _FRAME[0]
    a = int(t * 7)
    talk = _talk()
    lv = talk[fi] if fi < len(talk) and mood != 'sleep' else 0
    spr = sprout.painted_sprite(mood, pose, a, outfit=outfit, talk=lv, blink=a % 22 == 0, signs=signs)
    spr = spr.crop((0, 0, spr.width, 39))          # feet on the bottom row, so 'mb' grounds them
    return blit(img, spr, x, y, flip=flip, ground=ground)


# ---------------------------------------------------------------- shared drawing helpers
def fly(img, spr, t, t0, dur, src, dst, arc=24):
    p = (t - t0) / dur
    if 0 <= p <= 1:
        x = lerp(src[0], dst[0], ease_io(p))
        y = lerp(src[1], dst[1], ease_io(p)) - arc * math.sin(p * math.pi)
        blit(img, spr, x, y, anchor='mm')
    return p


def sparkles(img, t, pts):
    for i, (x, y) in enumerate(pts):
        P.sparkle(img, int(x), int(y), t + i * 0.17)


def bubble(img, x, y, w, h, tail_x=None):
    """Painted speech bubble: lit cream plate, sel-out border, little tail toward the speaker."""
    x0, y0, x1, y1 = int(x - w / 2), int(y - h / 2), int(x + w / 2), int(y + h / 2)
    d = ImageDraw.Draw(img)
    tx = tail_x if tail_x is not None else x
    d.polygon([(tx - 3, y1 - 1), (tx + 3, y1 - 1), (tx - 1, y1 + 5)], fill=P.CLOTH[3], outline=P.OUTLINE)
    d.rounded_rectangle([x0, y0, x1, y1], radius=3, fill=P.CLOTH[3], outline=P.OUTLINE)
    d.line([(x0 + 3, y0 + 1), (x1 - 3, y0 + 1)], fill=P.CLOTH[4])
    d.line([(x0 + 3, y1 - 1), (x1 - 3, y1 - 1)], fill=P.CLOTH[1])
    d.line([(tx - 2, y1), (tx + 2, y1)], fill=P.CLOTH[3])
    d.line([(tx - 2, y1 - 1), (tx + 2, y1 - 1)], fill=P.CLOTH[1])


def text_bubble(img, s, x, y, tail_x=None):
    tw = text_mask(s).shape[1]
    bubble(img, x, y, tw + 10, 15, tail_x)
    P.shaded_text(img, s, x + 1, y, INK, outline=None, shadow=None)


def plate(img, x0, y0, x1, y1, fill=P.CLOTH[3]):
    """Cream sign plate with a dark frame: the channel's readable text backing."""
    d = ImageDraw.Draw(img)
    d.rectangle([x0, y0, x1, y1], fill=P.OUTLINE)
    d.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], fill=fill)
    d.line([(x0 + 1, y0 + 1), (x1 - 1, y0 + 1)], fill=P.CLOTH[4])
    d.line([(x0 + 1, y1 - 1), (x1 - 1, y1 - 1)], fill=P.CLOTH[1])


def sky_array(h, bands=P.SKY_BANDS, sun=True):
    a = P.pixel_sky(h, bands)
    return P.sun_glow(a, *P.SUN) if sun else a


def day_night_bands(q):
    """Sky bands from day (q=0) to night (q=1)."""
    night = [P.mix((14, 16, 46), (52, 50, 104), i / 7) for i in range(8)]
    return [P.mix(d, n, q) for d, n in zip(P.SKY_BANDS, night)]


def stars(img, y1, q, seed=3):
    if q < 0.5:
        return
    d = ImageDraw.Draw(img)
    for i in range(30):
        x, y = int(hash01(i, seed) * W), int(hash01(i, seed + 1) * y1)
        d.point((x, y), fill=P.mix((120, 120, 170), (255, 250, 220), (q - 0.5) * 2))


# ---------------------------------------------------------------- props (painted volumes)
@lru_cache(None)
def coin():
    return A.coin_s()


@lru_cache(None)
def calendar(n):
    """Wall calendar page: red header, big year number."""
    w, h = 26, 28
    im = A._vol_sprite(w, h, lambda v: (v.box(0, 4, w - 1, h - 1, P.CLOTH, roundx=0.4, roundy=0.3),
                                        v.box(0, 0, w - 1, 6, RED, roundx=0.5, roundy=0.6)))
    d = ImageDraw.Draw(im)
    for x in (6, w - 5):
        d.rectangle([x, 0, x + 1, 3], fill=A.STEEL[3])
    P.shaded_text(im, str(n), w // 2 + 1, 15, INK, scale=2, outline=None, shadow=None)
    P.shaded_text(im, 'YR', w // 2 + 1, 25, RED, outline=None, shadow=None)
    return im


@lru_cache(None)
def gadget(k):
    """An 'expensive indicator': a little device with a wavy screen and an antenna, plus its price tag."""
    cols = (P.ramp((120, 84, 206)), P.ramp((60, 150, 200)), P.ramp((220, 120, 60)))
    R = cols[k]
    w, h = 20, 18

    def b(v):
        v.box(9, 0, 10, 4, A.STEEL)
        v.ellipse(9.5, 0.8, 1.6, 1.4, RED)
        v.box(0, 5, w - 1, h - 1, R, roundx=0.6, roundy=0.4)
    im = A._vol_sprite(w, h, b)
    d = ImageDraw.Draw(im)
    d.rectangle([4, 8, w - 3, 14], fill=(16, 22, 40))
    pts = [(4 + i, 11 + round(2 * math.sin(i * 1.3 + k))) for i in range(w - 6)]
    d.line(pts, fill=(120, 240, 200))
    return im


@lru_cache(None)
def tree():
    w, h = 44, 78

    def b(v):
        v.box(19, 34, 25, h - 1, BARK, roundx=0.9, roundy=0.1)
        for cx, cy, rx, ry in ((22, 20, 18, 16), (11, 30, 11, 9), (33, 30, 11, 9), (22, 36, 14, 8)):
            v.ellipse(cx, cy, rx, ry, LEAF)
    return A._vol_sprite(w, h, b)


@lru_cache(None)
def chest():
    """Treasure chest for the one index fund."""
    w, h = 40, 26
    lid = P.ramp((170, 104, 64))

    def b(v):
        v.box(0, 0, w - 1, 8, lid, roundx=0.6, roundy=0.9)
        v.box(0, 9, w - 1, h - 1, P.WOOD, roundx=0.6, roundy=0.3)
        v.box(18, 6, 21, 11, P.LEMON)
    im = A._vol_sprite(w, h, b)
    plate(im, 3, 13, w - 2, 24)
    P.shaded_text(im, 'INDEX', w // 2 + 1, 19, INK, outline=None, shadow=None)
    return im


@lru_cache(None)
def server_robot(eyes_on=True):
    """ALGO: the billion-dollar trading robot, a big server rack with a face."""
    w, h = 64, 96

    def b(v):
        v.box(10, 0, w - 11, 30, ROBOT, roundx=0.7, roundy=0.5)              # head
        v.box(28, 31, w - 29, 35, A.STEEL)                                    # neck
        v.box(2, 36, w - 3, h - 1, ROBOT, roundx=0.6, roundy=0.2)             # rack body
        v.ellipse(4, 1, 3, 3, A.STEEL)
        v.box(3, 3, 4, 8, A.STEEL)
    im = A._vol_sprite(w, h, b)
    d = ImageDraw.Draw(im)
    d.rectangle([16, 8, w - 16, 24], fill=(18, 20, 40))                       # face screen
    eye = (255, 70, 80) if eyes_on else (110, 40, 60)
    for ex in (24, w - 28):
        d.rectangle([ex, 13, ex + 4, 17], fill=eye)
        d.point((ex + 1, 14), fill=(255, 210, 210))
    d.line([(26, 21), (w - 26, 21)], fill=eye)
    for k in range(5):                                                        # drive bays
        y = 46 + k * 9
        d.rectangle([8, y, w - 9, y + 6], fill=(36, 40, 74))
        d.line([(9, y + 1), (w - 10, y + 1)], fill=(60, 66, 110))
    return im


@lru_cache(None)
def chip_stack(n, col=0):
    """A neat stack of same-coloured casino chips."""
    c = chip(col)
    im = Image.new('RGBA', (c.width, c.height + (n - 1) * 2), (0, 0, 0, 0))
    for k in range(n):
        im.alpha_composite(c, (0, im.height - c.height - k * 2))
    return im


ROBOT_STACKS = [(-31, 10, 0), (-21, 13, 0), (-4, 15, 1), (6, 12, 1), (23, 9, 2), (33, 12, 2)]  # (dx, chips, colour)


@lru_cache(None)
def chip(col=0):
    R = (RED, NAVY, GREEN)[col % 3]
    im = A._vol_sprite(10, 4, lambda v: v.box(0, 0, 9, 3, R, roundx=0.9, roundy=0.6))
    d = ImageDraw.Draw(im)
    for x in (3, 7):
        d.point((x, 2), fill=P.CLOTH[3])
    return im


TOWERS = [  # (x centre, height, name lines, body colour)
    (26, 92, ('APPLE',), P.ramp((196, 200, 214))),
    (68, 108, ('MICRO', 'SOFT'), P.ramp((110, 160, 220))),
    (112, 100, ('NVIDIA',), P.ramp((120, 186, 110))),
    (154, 86, ('GOOGLE',), P.ramp((236, 196, 110))),
]
TOWER_T = (30.70, 31.24, 32.04, 32.70)
TOWER_BASE = 160


@lru_cache(None)
def tower(k, lit):
    _, h, _, R = TOWERS[k]
    w = 34
    im = A._vol_sprite(w, h, lambda v: (v.box(0, 4, w - 1, h - 1, R, roundx=0.7, roundy=0.05),
                                        v.box(3, 0, w - 4, 4, R, roundx=0.7, roundy=0.6)))
    d = ImageDraw.Draw(im)
    for y in range(18, h - 14, 6):
        for x in range(5, w - 5, 6):
            on = lit and hash01(x * 7 + y, k) > 0.25
            d.rectangle([x, y, x + 3, y + 3], fill=(255, 226, 120) if on else P.mix(P.GLASS[1], R[1], 0.3))
            if not on:
                d.point((x, y), fill=P.GLASS[3])
    d.rectangle([w // 2 - 4, h - 10, w // 2 + 4, h - 1], fill=P.WOOD[1])      # front door
    d.line([(w // 2, h - 10), (w // 2, h - 1)], fill=P.WOOD[0])
    return im


@lru_cache(None)
def haystack():
    w, h = 76, 58

    def b(v):
        v.ellipse(38, 40, 37, 38, HAY, clip=lambda x, y: y <= 57)
        v.ellipse(38, 8, 10, 6, HAY)
    im = A._vol_sprite(w, h, b)
    d = ImageDraw.Draw(im)
    for i in range(140):                                             # straw strands
        x, y = 4 + int(hash01(i, 21) * 68), 4 + int(hash01(i, 22) * 52)
        if (x - 39) ** 2 / 1369 + (y - 41) ** 2 / 1444 < 0.9:
            dx = 2 if hash01(i, 23) > 0.5 else -2
            col = HAY[4] if (x < 38 and y < 34) else HAY[1]
            d.line([(x, y), (x + dx, y + 1)], fill=col)
    return im


@lru_cache(None)
def magnifier():
    im = Image.new('RGBA', (12, 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.line([(8, 8), (11, 11)], fill=P.WOOD[1], width=2)
    d.ellipse([0, 0, 8, 8], fill=(190, 226, 250, 255), outline=P.OUTLINE)
    d.ellipse([1, 1, 7, 7], outline=A.STEEL[3])
    d.point([(2, 3), (3, 2)], fill=(255, 255, 255))
    return im


def trader(i, pose='idle', face='happy', step=0, sweat=False):
    return A.person(*_TRADER[i % len(_TRADER)], pose=pose, face=face, step=step, sweat=sweat)


_TRADER = [(sk, hr, sh, pa) for sk, hr, sh, pa in
           zip(A.SKINS * 4, A.HAIRS * 4, ['b', 'c', 'r', 'y', 'g', 'o', 'u', 'b', 'p', 'c'] * 2, ['K', 'B', 'N', 'K', 'E'] * 4)]


# ---------------------------------------------------------------- backgrounds
def _skyline(d, y1, col):
    for i in range(16):
        x = i * 12 - 6
        hgt = 22 + int(hash01(i, 40) * 34)
        d.rectangle([x, y1 - hgt, x + 10, y1], fill=col)
        d.line([(x, y1 - hgt), (x, y1)], fill=P.mix(col, (255, 244, 220), 0.25))
        for wy in range(y1 - hgt + 4, y1 - 2, 6):
            d.point([(x + 3, wy), (x + 7, wy)], fill=P.mix(col, (255, 244, 220), 0.4))


@lru_cache(None)
def office_bg():
    a = np.zeros((H, W, 3), np.uint8)
    for y in range(H):
        a[y] = P.mix((50, 44, 92), (30, 26, 60), y / H)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 12):                                           # wallpaper stripes
        d.line([(x, 0), (x, 176)], fill=(56, 50, 100))
    d.rectangle([0, 176, W, H], fill=(40, 34, 70))                      # carpet
    d.line([(0, 176), (W, 176)], fill=(70, 62, 112))
    return img


@lru_cache(None)
def desk_front():
    w, h = W + 4, 50
    im = A._vol_sprite(w, h, lambda v: (v.box(0, 0, w - 1, 5, P.WOOD, roundx=0.2, roundy=0.6),
                                        v.box(2, 6, w - 3, h - 1, P.ramp((120, 76, 64)), roundx=0.3, roundy=0.3)))
    return im


def wall_clock(img, cx, cy, t, speed):
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=P.OUTLINE)
    d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=P.WOOD[2])
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=P.CLOTH[3])
    d.arc([cx - 8, cy - 8, cx + 8, cy + 8], 200, 290, fill=P.CLOTH[4])
    for k in range(12):
        a = k / 12 * math.tau
        d.point((cx + round(math.sin(a) * 6.5), cy - round(math.cos(a) * 6.5)), fill=INK[1])
    a_m = speed * math.tau
    a_h = a_m / 12
    d.line([(cx, cy), (cx + round(math.sin(a_h) * 4), cy - round(math.cos(a_h) * 4))], fill=P.OUTLINE, width=1)
    d.line([(cx, cy), (cx + round(math.sin(a_m) * 7), cy - round(math.cos(a_m) * 7))], fill=RED[1])
    d.point((cx, cy), fill=RED[2])


@lru_cache(None)
def hill_bg():
    a = np.zeros((H, W, 3), np.uint8)
    a[:176] = sky_array(176)
    return Image.fromarray(a)


@lru_cache(None)
def hill_front(y0=176):
    a = A.grass(np.array(hill_bg()), y0, 50)
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = a
    rgba[y0:, :, 3] = 255
    return Image.fromarray(rgba, 'RGBA')


def hill(img, t, y0=176):
    img.paste(hill_bg())
    P.clouds(img, t)
    f = hill_front(y0)
    img.paste(f, (0, 0), f)


CARPET = (34, 52, 84)


@lru_cache(None)
def casino_bg():
    a = np.zeros((H, W, 3), np.uint8)
    for y in range(H):
        a[y] = P.mix((112, 30, 60), (52, 16, 40), y / H)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for y in range(8, 176, 14):                                          # diamond wallpaper
        for x in range((y // 14 % 2) * 7, W, 14):
            d.polygon([(x, y - 3), (x + 3, y), (x, y + 3), (x - 3, y)], fill=(136, 44, 74))
            d.point((x, y), fill=(210, 150, 90))
    for y in range(176, H):                                              # the classic patterned casino carpet
        d.line([(0, y), (W, y)], fill=P.mix(CARPET, (16, 22, 44), (y - 176) / (H - 176)))
    for row, y in enumerate(range(204, H + 16, 18)):
        for x in range((row % 2) * 12, W + 12, 24):
            dk = clamp((y - 176) / (H - 176)) * 0.4
            gold, red, teal = (P.mix((214, 160, 70), CARPET, dk), P.mix((190, 50, 70), CARPET, dk),
                               P.mix((60, 160, 160), CARPET, dk))
            d.polygon([(x, y - 7), (x + 7, y), (x, y + 7), (x - 7, y)], outline=gold)
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=red)
            d.point((x, y), fill=gold)
            for ox, oy in ((-12, 0), (12, 0), (0, -9), (0, 9)):
                d.point((x + ox, y + oy), fill=teal)
    dice = Image.new('RGBA', (8, 8), (0, 0, 0, 0))                     # a dropped die on the carpet
    dd = ImageDraw.Draw(dice)
    dd.rectangle([0, 0, 7, 7], fill=P.CLOTH[3], outline=P.OUTLINE)
    dd.line([(1, 1), (6, 1)], fill=(255, 255, 255))
    for px, py in ((2, 2), (5, 5), (2, 5), (5, 2)):
        dd.point((px, py), fill=RED[1])
    img.paste(dice, (34, 256), dice)
    img.paste(dice.transpose(Image.FLIP_LEFT_RIGHT), (44, 262), dice)
    return img


@lru_cache(None)
def casino_table():
    """Felt top, wooden rail, tufted leather apron with gold trim."""
    w, h = W + 4, 48
    leather = P.ramp((128, 40, 56))

    def b(v):
        v.box(0, 0, w - 1, 13, FELT, roundx=0.15, roundy=0.5)
        v.box(0, 14, w - 1, 18, P.WOOD, roundx=0.1, roundy=0.8)
        v.box(2, 19, w - 3, h - 1, leather, roundx=0.15, roundy=0.3)
    im = A._vol_sprite(w, h, b)
    d = ImageDraw.Draw(im)
    d.arc([30, -18, w - 30, 30], 20, 160, fill=FELT[4])                  # betting line on the felt
    for x in range(14, w - 10, 26):                                       # chip spots printed on the felt
        d.ellipse([x - 3, 5, x + 3, 9], outline=FELT[3])
    gold = P.LEMON
    d.line([(3, 21), (w - 4, 21)], fill=gold[3])                         # gold trim top and bottom
    d.line([(3, 22), (w - 4, 22)], fill=gold[1])
    d.line([(3, h - 3), (w - 4, h - 3)], fill=gold[2])
    for row, y in enumerate(range(27, h - 4, 7)):                       # quilted tufts: buttons and creases
        for x in range(8 + (row % 2) * 6, w - 6, 12):
            d.line([(x - 6, y - 3), (x, y)], fill=leather[1])
            d.line([(x + 6, y - 3), (x, y)], fill=leather[1])
            d.line([(x - 5, y - 2), (x - 1, y)], fill=leather[3])
            d.point((x, y), fill=gold[2])
            d.point((x, y - 1), fill=gold[4])
    return im


TABLE_TOP = 150


def work_sky(t):
    """Fast day/night cycling while 'they work around the clock'."""
    if 33.40 <= t < 34.60:
        return 0.5 - 0.5 * math.cos((t - 33.40) / 1.2 * 2 * math.tau)
    return 0.0


@lru_cache(None)
def sunset_bg():
    bands = [(76, 60, 140), (124, 76, 150), (186, 92, 140), (230, 116, 120), (248, 150, 110), (252, 186, 120),
             (255, 214, 140), (255, 232, 170)]
    a = np.zeros((H, W, 3), np.uint8)
    a[:170] = P.pixel_sky(170, bands)
    a[:170] = P.sun_glow(a[:170], 40, 150)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for i in range(7):                                                    # far hills
        x = i * 34 - 10
        d.ellipse([x - 30, 150 + (i % 2) * 6, x + 40, 200], fill=P.mix((120, 86, 130), (190, 120, 120), (i % 3) / 3))
    field = np.array(img)
    for y in range(170, H):
        f = (y - 170) / (H - 170)
        field[y] = P.mix((226, 176, 90), (150, 110, 60), f)
    img = Image.fromarray(field)
    d = ImageDraw.Draw(img)
    for i in range(300):                                                  # wheat stubble rows
        x = int(hash01(i, 61) * W)
        y = 174 + int(hash01(i, 62) ** 1.2 * (H - 176))
        d.line([(x, y), (x, y - 2)], fill=P.mix((246, 206, 120), (170, 120, 64), (y - 170) / (H - 170)))
    d.line([(0, 170), (W, 170)], fill=(170, 110, 70))
    return img


def sunset_clouds(img, t):
    for i, (bx, y, w) in enumerate(((30, 50, 34), (130, 36, 28), (90, 84, 22))):
        c = P.cloud(w, 20 + i, True)
        a = np.array(c)
        a[..., :3] = (a[..., :3] * 0.7 + np.array((255, 190, 170)) * 0.3).astype(np.uint8)
        c = Image.fromarray(a, 'RGBA')
        x = (bx + t * 2.0) % (W + 60) - 30
        img.paste(c, (int(x - c.width // 2), int(y - c.height // 2)), c)


# ---------------------------------------------------------------- trading screens (shared by the hook and the desk)
SCREEN_BG = (14, 18, 36)


def candles(img, x0, y0, w, h, t, seed, panic=0.0, step=4):
    """Scrolling candlestick chart filling the screen rect (x0, y0, w, h)."""
    d = ImageDraw.Draw(img)
    for gy in range(y0 + 4, y0 + h, 6):
        d.line([(x0, gy), (x0 + w - 1, gy)], fill=(26, 32, 58))
    n = max(2, (w - 2) // step)
    price = h / 2
    vals = []
    for k in range(int(t * 5) - 40, int(t * 5) + n):
        price = clamp(price + (hash01(k, seed) - 0.5) * h * 0.22, 3, h - 3)
        vals.append(price)
    vals = vals[-n:]
    prev = vals[0]
    for i, v in enumerate(vals):
        if panic and i >= n - 3:                                         # the panic: big red drops
            v = min(h - 2, prev + h * 0.18 * panic)
        x = x0 + 1 + i * step
        col = CANDLE_UP if v < prev else CANDLE_DN
        top, bot = sorted((prev, v))
        d.line([(x + 1, y0 + top - 2), (x + 1, y0 + bot + 2)], fill=P.mix(col, SCREEN_BG, 0.4))
        d.rectangle([x, y0 + top, x + min(2, step - 2), y0 + max(bot, top + 1)], fill=col)
        prev = v


def volume_chart(img, x0, y0, w, h, t, seed, panic=0.0):
    """Price candles on top, volume bars underneath."""
    candles(img, x0, y0, w, h - 7, t, seed, panic, step=3)
    d = ImageDraw.Draw(img)
    for i in range(w // 2):
        v = hash01(i + int(t * 5), seed + 9)
        hh = 1 + int(v * 5 * (1.6 if panic else 1))
        d.line([(x0 + i * 2, y0 + h - 1), (x0 + i * 2, y0 + h - hh)], fill=(240, 84, 84) if panic or v > 0.6 else (70, 120, 170))


def order_book(img, x0, y0, w, h, t, seed, panic=0.0):
    """Asks (red) above the spread, bids (green) below: depth bars plus price dots."""
    d = ImageDraw.Draw(img)
    rows = h // 3
    mid = rows // 2
    for r in range(rows):
        y = y0 + r * 3 + 1
        ask = r < mid
        v = hash01(r, seed + int(t * 6))
        if panic:
            v = v * (0.3 if not ask else 1.4)
        L = int(clamp(v, 0, 1) * (w - 12))
        col = (240, 84, 84) if ask else (110, 220, 120)
        d.line([(x0 + w - 1 - L, y), (x0 + w - 1, y)], fill=P.mix(col, SCREEN_BG, 0.55))
        for k in range(3):
            d.point((x0 + 1 + k * 2, y), fill=col)
    d.line([(x0, y0 + mid * 3), (x0 + w - 1, y0 + mid * 3)], fill=P.LEMON[3])


def news_feed(img, x0, y0, w, h, t, seed, panic=0.0):
    """Headlines scrolling up under a red BREAKING bar."""
    d = ImageDraw.Draw(img)
    for i in range(12):
        y = y0 + 8 + ((i * 5 - int(t * 6)) % (h + 4)) - 2
        if y0 + 8 <= y < y0 + h - 1:
            L = 8 + int(hash01(i, seed) * (w - 12))
            d.line([(x0 + 2, y), (x0 + 2 + L, y)], fill=(170, 176, 210))
            d.point((x0 + 2 + L + 2, y), fill=(240, 84, 84) if hash01(i, seed + 1) > 0.5 or panic else (110, 220, 120))
    flash = panic and int(t * 8) % 2
    d.rectangle([x0, y0, x0 + w - 1, y0 + 5], fill=(240, 84, 84) if not flash else (255, 200, 120))
    for k in range(0, w - 4, 4):
        d.line([(x0 + 2 + k, y0 + 2), (x0 + 3 + k, y0 + 2)], fill=(255, 240, 240))


def watchlist(img, x0, y0, w, h, t, seed, panic=0.0):
    """Ticker rows: grey symbol blocks, green / red change bars."""
    d = ImageDraw.Draw(img)
    for r in range(h // 4):
        y = y0 + 1 + r * 4
        d.rectangle([x0 + 1, y, x0 + 6, y + 1], fill=(150, 156, 190))
        ch = hash01(r, seed + int(t * 2)) - (0.75 if panic else 0.45)
        L = int(abs(ch) * (w - 12))
        col = (110, 220, 120) if ch >= 0 else (240, 84, 84)
        d.rectangle([x0 + w - 2 - max(L, 1), y, x0 + w - 2, y + 1], fill=col)


def heatmap(img, x0, y0, w, h, t, seed, panic=0.0):
    """Market heatmap: tiles flicker green and red (all red in a panic)."""
    d = ImageDraw.Draw(img)
    cw, chh = 6, 5
    for gy in range(h // chh):
        for gx in range(w // cw):
            v = hash01(gx * 7 + gy, seed + int(t * 3)) - (0.85 if panic else 0.45)
            col = P.mix((40, 46, 70), (110, 220, 120) if v >= 0 else (240, 84, 84), min(1, 0.35 + abs(v) * 1.6))
            d.rectangle([x0 + gx * cw, y0 + gy * chh, x0 + gx * cw + cw - 2, y0 + gy * chh + chh - 2], fill=col)


def monitor(img, x0, y0, x1, y1, draw, t, seed, panic=0.0, side=0, glow=False):
    """A monitor on an arm: bezel (angled toward the trader for side screens) and live content."""
    d = ImageDraw.Draw(img)
    k = 3                                                              # how much a side screen's outer edge shrinks
    if side < 0:
        quad = [(x0, y0 + k), (x1, y0), (x1, y1), (x0, y1 - k)]
    elif side > 0:
        quad = [(x0, y0), (x1, y0 + k), (x1, y1 - k), (x0, y1)]
    else:
        quad = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    d.polygon(quad, fill=(58, 62, 96), outline=P.OUTLINE)
    d.line([quad[0], quad[1]], fill=(96, 102, 146))
    sx0, sy0, sx1, sy1 = x0 + 2, y0 + 2, x1 - 2, y1 - 2
    scr = Image.new('RGB', (sx1 - sx0 + 1, sy1 - sy0 + 1), SCREEN_BG)
    draw(scr, 0, 0, scr.width, scr.height, t, seed, panic)
    if glow:
        scr = Image.fromarray((np.array(scr) * 0.6 + np.array((240, 60, 70)) * 0.4).astype(np.uint8))
    w, h = scr.size
    inner = {-1: [(0, k), (w - 1, 0), (w - 1, h - 1), (0, h - 1 - k)],
             1: [(0, 0), (w - 1, k), (w - 1, h - 1 - k), (0, h - 1)]}.get(side, [(0, 0), (w - 1, 0), (w - 1, h - 1), (0, h - 1)])
    m = Image.new('L', scr.size, 0)
    ImageDraw.Draw(m).polygon(inner, fill=255)
    img.paste(scr, (sx0, sy0), m)


@lru_cache(None)
def station_desk():
    w, h = 26, 9
    return A._vol_sprite(w, h, lambda v: (v.box(0, 0, w - 1, 2, P.ramp((150, 154, 186)), roundx=0.2, roundy=0.6),
                                          v.box(1, 3, w - 2, h - 1, P.ramp((84, 88, 128)), roundx=0.4, roundy=0.3)))


# ---------------------------------------------------------------- 1. hook: 95% quit (a trading floor)
FLOOR_Y = 112
STATIONS = [(36 + c * 30, 128 + r * 20) for r in range(4) for c in range(5)]   # (x, desk top) for 20 traders
SURVIVOR = 12


MARBLE = P.ramp((222, 208, 182))
GILT = P.ramp((214, 168, 80), cool=(110, 60, 40))


@lru_cache(None)
def floor_bg():
    """The NYSE-style trading hall: gilded coffered ceiling, marble walls with pilasters, the tall window,
    the hanging flag and the bell podium; a dark trading floor below."""
    a = np.zeros((H, W, 3), np.uint8)
    for y in range(FLOOR_Y):
        a[y] = P.mix(MARBLE[3], MARBLE[2], y / FLOOR_Y)
    for y in range(FLOOR_Y, H):
        a[y] = P.mix((70, 66, 100), (36, 34, 60), (y - FLOOR_Y) / (H - FLOOR_Y))
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    # gilded coffered ceiling
    d.rectangle([0, 0, W, 17], fill=GILT[1])
    for x in range(-6, W, 18):
        d.rectangle([x + 2, 2, x + 15, 13], fill=GILT[0])
        d.rectangle([x + 4, 4, x + 13, 11], fill=P.mix(GILT[0], (40, 30, 60), 0.3))
        d.line([(x + 2, 2), (x + 15, 2)], fill=GILT[3])
        d.point((x + 8, 7), fill=GILT[4])                               # rosette
    d.rectangle([0, 15, W, 19], fill=GILT[2])                            # cornice
    d.line([(0, 15), (W, 15)], fill=GILT[4])
    d.line([(0, 19), (W, 19)], fill=GILT[0])
    # marble veining and pilasters
    for i in range(60):
        x, y = int(hash01(i, 51) * W), 22 + int(hash01(i, 52) * 80)
        d.line([(x, y), (x + 3, y + 2)], fill=MARBLE[2])
    for px in (8, 52, 128, 172):
        d.rectangle([px - 3, 20, px + 3, FLOOR_Y], fill=MARBLE[4])
        d.line([(px + 3, 20), (px + 3, FLOOR_Y)], fill=MARBLE[1])
        d.rectangle([px - 5, 20, px + 5, 23], fill=GILT[2])              # gilt capital
    # the tall window behind the big number
    wx0, wy0, wx1, wy1 = 66, 24, 114, 84
    d.rectangle([wx0 - 3, wy0 - 3, wx1 + 3, wy1 + 2], fill=MARBLE[1])
    for y in range(wy0, wy1 + 1):
        d.line([(wx0, y), (wx1, y)], fill=P.mix((200, 228, 250), (150, 190, 236), (y - wy0) / (wy1 - wy0)))
    for x in range(wx0 + 8, wx1, 8):
        d.line([(x, wy0), (x, wy1)], fill=MARBLE[2])
    for y in range(wy0 + 10, wy1, 10):
        d.line([(wx0, y), (wx1, y)], fill=MARBLE[2])
    d.line([(wx0 + 4, wy1 - 6), (wx0 + 18, wy0 + 8)], fill=(240, 250, 255))   # glare
    # the American flag hanging on the left wall
    fx0, fy0 = 14, 26
    for r in range(13):
        d.line([(fx0, fy0 + r), (fx0 + 30, fy0 + r)], fill=RED[2] if r % 2 == 0 else P.CLOTH[3])
    d.rectangle([fx0, fy0, fx0 + 12, fy0 + 6], fill=P.SHIRT[1])
    for sx in range(fx0 + 1, fx0 + 12, 2):
        for sy in range(fy0 + 1, fy0 + 6, 2):
            d.point((sx, sy), fill=(255, 255, 255))
    d.rectangle([fx0 - 1, fy0 - 1, fx0 + 31, fy0 + 13], outline=P.OUTLINE)
    # the bell podium balcony with its blue banner
    bx0, bx1, by = 134, 176, 70
    d.rectangle([bx0, by, bx1, by + 12], fill=MARBLE[2], outline=P.OUTLINE)
    d.line([(bx0 + 1, by + 1), (bx1 - 1, by + 1)], fill=MARBLE[4])
    for x in range(bx0 + 3, bx1 - 1, 4):                                # balustrade
        d.line([(x, by - 6), (x, by)], fill=MARBLE[1])
    d.line([(bx0, by - 7), (bx1, by - 7)], fill=GILT[2])
    plate(img, bx0 + 6, by + 2, bx1 - 6, by + 11, fill=(36, 70, 150))
    P.shaded_text(img, 'NYSE', (bx0 + bx1) // 2 + 1, by + 7, P.CLOTH, outline=None, shadow=None)
    d.ellipse([bx1 - 12, by - 15, bx1 - 4, by - 7], fill=GILT[2], outline=P.OUTLINE)   # the bell
    d.point((bx1 - 10, by - 13), fill=GILT[4])
    d.line([(0, FLOOR_Y), (W, FLOOR_Y)], fill=(110, 104, 140))
    for y in range(FLOOR_Y + 8, H, 10):                                 # floor seams
        d.line([(0, y), (W, y)], fill=(62, 58, 92))
    return img


POSTS = (58, 128)                    # x of the two trading posts on the floor


def trading_posts(img, t):
    """NYSE trading posts: a ring of blue screens hung over each post."""
    d = ImageDraw.Draw(img)
    for k, x in enumerate(POSTS):
        d.line([(x - 18, 20), (x - 18, 100)], fill=(120, 110, 130))     # hanging cables
        d.line([(x + 18, 20), (x + 18, 100)], fill=(120, 110, 130))
        d.rounded_rectangle([x - 24, 100, x + 24, 111], radius=3, fill=(40, 50, 90), outline=P.OUTLINE)
        d.line([(x - 22, 101), (x + 22, 101)], fill=(90, 110, 170))
        for j in range(5):                                              # the screens around the ring
            sx = x - 21 + j * 9
            d.rectangle([sx, 103, sx + 6, 108], fill=(40, 110, 200))
            v = hash01(j + int(t * 4), k * 9 + 3)
            d.line([(sx + 1, 107), (sx + 3, 106 - int(v * 2)), (sx + 5, 105)], fill=CANDLE_UP if v > 0.4 else CANDLE_DN)


TICKS_TXT = 'AAPL +1.2  TSLA -4.8  NVDA +2.1  SPY -0.6  BTC -7.3  AMZN +0.4  META -2.2  '


def ticker_band(img, t, y):
    """The scrolling LED stock ticker across the trading-floor wall."""
    d = ImageDraw.Draw(img)
    d.rectangle([0, y - 6, W, y + 6], fill=(12, 12, 26))
    d.line([(0, y - 6), (W, y - 6)], fill=(90, 96, 150))
    d.line([(0, y + 6), (W, y + 6)], fill=(8, 8, 18))
    words = TICKS_TXT.split('  ')
    x = -int(t * 30) % 420 - 420
    while x < W:
        for wd in words:
            if not wd:
                continue
            col = P.MONEY if '+' in wd else RED
            P.shaded_text(img, wd, x, y, col, anchor='lm', outline=None, shadow=None)
            x += text_mask(wd).shape[1] + 10


def mini_screen(img, x, y, t, seed, state):
    """A small trading monitor on a floor desk: 0 green chart, 1 red chart, 2 switched off."""
    d = ImageDraw.Draw(img)
    d.rectangle([x - 7, y - 11, x + 7, y], fill=P.OUTLINE)
    d.rectangle([x - 6, y - 10, x + 6, y - 1], fill=SCREEN_BG if state < 2 else (24, 24, 34))
    d.rectangle([x - 1, y + 1, x + 1, y + 2], fill=A.STEEL[2])
    if state == 2:
        d.point((x + 4, y - 8), fill=(60, 60, 80))
        return
    pts = []
    for i in range(11):
        u = i / 10
        v = 0.5 + 0.35 * math.sin(u * 5 + seed) * 0.4 + (u * 0.4 if state == 0 else -u * u * 0.8 + 0.25)
        v += (hash01(i + int(t * 6), seed) - 0.5) * 0.15
        pts.append((x - 5 + i, y - 2 - clamp(v, 0, 1) * 7))
    d.line(pts, fill=CANDLE_UP if state == 0 else CANDLE_DN)


def s_hook(img, t):
    img.paste(floor_bg())
    ticker_band(img, t, 91)
    trading_posts(img, t)
    if t >= 0.1:                                                        # the big number
        p = back_out(prog(t, 0.1, 0.4))
        y = int(lerp(30, 56, p))
        P.shaded_text(img, '95%', 104, y, RED, scale=4)
    if t >= 3.55:                                                       # the calendar flips to year 2
        cal = calendar(1 if t < 3.9 else 2)
        y = int(lerp(52, 62, back_out(prog(t, 3.55, 3.8))))
        img.paste(cal, (30 - cal.width // 2, y - cal.height // 2), cal)
    for i, (x, top) in enumerate(STATIONS):
        order = int(hash01(i, 77) * 1000)
        leave = 2.95 + (order % 19) * 0.075 if i != SURVIVOR else 99
        losing = t >= 1.86
        state = 2 if t >= leave else 1 if losing else 0
        mini_screen(img, x + 9, top, t, i, state)
        if t >= leave:                                                  # quits: stands up and walks off
            p = (t - leave) / 1.1
            if p < 1:
                dirn = -1 if x < 96 else 1
                xx = x - 4 + dirn * ease_out(p) * 120
                blit(img, trader(i, 'walk', 'sad', int(t * 8)), xx, top + 8, flip=dirn < 0)
        else:
            face = 'grin' if not losing else 'sad'
            blit(img, trader(i, 'idle', face, sweat=losing and i == SURVIVOR), x - 4, top + 8)
        dk = station_desk()
        img.paste(dk, (x - 4 - dk.width // 2 + 4, top + 1), dk)
    if t < 1.8:
        host(img, t, 'happy', 'wave', x=20)
    else:
        host(img, t, 'shock', 'stand', x=20, signs=True)


# ---------------------------------------------------------------- inserts: a full-screen monitor close-up
SCR = (14, 40, 166, 196)            # screen rect of the extreme close-up monitor (stays above the captions)


def big_monitor(img):
    """Extreme close-up: the monitor fills the frame, a dark desk lamp glow behind it."""
    a = np.zeros((H, W, 3), np.uint8)
    for y in range(H):
        a[y] = P.mix((36, 30, 70), (18, 14, 38), y / H)
    img.paste(Image.fromarray(a))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = SCR
    d.rounded_rectangle([x0 - 8, y0 - 8, x1 + 8, y1 + 8], radius=4, fill=(58, 62, 96), outline=P.OUTLINE)
    d.line([(x0 - 5, y0 - 7), (x1 + 5, y0 - 7)], fill=(110, 116, 160))
    d.line([(x0 - 7, y0 - 5), (x0 - 7, y1 + 5)], fill=(84, 90, 130))
    d.rectangle([x0, y0, x1, y1], fill=SCREEN_BG)
    d.point((x1 + 4, y1 + 5), fill=(110, 240, 140))                     # power led
    for gy in range(y0 + 1, y1, 2):                                     # faint scanlines
        d.line([(x0, gy), (x1, gy)], fill=(18, 22, 42))


def s_loss(img, t):
    """'...lose money': the account balance crashes on screen."""
    big_monitor(img)
    x0, y0, x1, y1 = SCR
    d = ImageDraw.Draw(img)
    d.rectangle([x0, y0, x1, y0 + 12], fill=(36, 42, 86))
    P.shaded_text(img, 'MY ACCOUNT', x0 + 6, y0 + 6, P.CLOTH, anchor='lm', outline=None, shadow=None)
    q = ease_io(prog(t, 1.95, 2.75))
    v = int(round(lerp(10000, 1240, q) / 10) * 10)
    col = P.CLOTH if q <= 0 else RED
    P.shaded_text(img, f'${v}', 90, y0 + 32, col, scale=3)
    if t >= 2.4:
        p = back_out(prog(t, 2.4, 2.6))
        P.shaded_text(img, '-88%', 90, int(y0 + 58 + (1 - p) * 6), RED, scale=2)
    cx0, cy0, cx1, cy1 = x0 + 8, y0 + 72, x1 - 8, y1 - 8                # the equity curve: up, then a cliff
    n = int((cx1 - cx0) * clamp(prog(t, 1.82, 2.75)))
    pts = []
    for i in range(n + 1):
        u = i / (cx1 - cx0)
        v = 0.25 + 0.5 * u if u < 0.55 else 0.525 - (u - 0.55) * 1.1
        v += 0.02 * math.sin(i * 0.8)
        pts.append((cx0 + i, cy1 - clamp(v, 0, 1) * (cy1 - cy0)))
    for gy in range(cy0, cy1 + 1, 12):
        d.line([(cx0, gy), (cx1, gy)], fill=(30, 36, 66))
    if len(pts) > 1:
        cut = int(0.55 * (cx1 - cx0))
        d.line(pts[:cut + 1], fill=CANDLE_UP, width=2)
        if len(pts) > cut + 1:
            d.line(pts[cut:], fill=CANDLE_DN, width=2)


# ---------------------------------------------------------------- 2. the trading desk: a real six-screen rig
DESK_TOP = 160
RIG = [  # (x0, y0, x1, y1, content, side)
    (12, 50, 58, 84, candles, -1), (62, 48, 118, 84, volume_chart, 0), (122, 50, 168, 84, news_feed, 1),
    (12, 88, 58, 122, order_book, -1), (62, 88, 118, 124, watchlist, 0), (122, 88, 168, 122, heatmap, 1),
]
TICKS = (9.70, 10.05, 10.35, 10.72)


@lru_cache(None)
def keyboard():
    w = 40
    im = A._vol_sprite(w, 4, lambda v: v.box(0, 0, w - 1, 3, P.ramp((70, 74, 108)), roundx=0.3, roundy=0.6))
    d = ImageDraw.Draw(im)
    for x in range(3, w - 2, 3):
        d.point((x, 2), fill=(150, 156, 196))
    return im


@lru_cache(None)
def mug():
    def b(v):
        v.box(0, 0, 6, 7, P.ramp((230, 230, 240)), roundx=0.8, roundy=0.2)
        v.ellipse(8, 4, 2, 2.4, P.ramp((230, 230, 240)))
    im = A._vol_sprite(10, 8, b)
    ImageDraw.Draw(im).line([(2, 1), (6, 1)], fill=(90, 50, 40))       # coffee
    return im


@lru_cache(None)
def can(k):
    R = (P.ramp((60, 200, 120)), P.ramp((230, 70, 90)), P.ramp((90, 120, 230)))[k % 3]
    im = A._vol_sprite(4, 7, lambda v: v.box(0, 0, 3, 6, R, roundx=0.9, roundy=0.2))
    ImageDraw.Draw(im).line([(1, 1), (4, 1)], fill=A.STEEL[3])
    return im


def office_room(img, t):
    img.paste(office_bg())
    d = ImageDraw.Draw(img)
    q = clamp(prog(t, 6.3, 7.6))                                        # 12 hours: day turns to night outside
    wx0, wy0, wx1, wy1 = 4, 128, 30, 156
    win = Image.fromarray(P.pixel_sky(wy1 - wy0, day_night_bands(q))[:, :wx1 - wx0])
    img.paste(win, (wx0, wy0))
    if q > 0.6:
        d.ellipse([wx0 + 4, wy0 + 4, wx0 + 9, wy0 + 9], fill=(244, 240, 210))
    d.rectangle([wx0 - 2, wy0 - 2, wx1 + 1, wy1 + 1], outline=P.WOOD[2])
    d.line([((wx0 + wx1) // 2, wy0), ((wx0 + wx1) // 2, wy1)], fill=P.WOOD[2])
    spin = (t - 4.75) * 0.3 + 12 * ease_io(prog(t, 5.6, 7.6))
    wall_clock(img, 90, 30, t, spin)


def rig(img, t):
    """Six screens on arms, 3 x 2, the side columns angled in toward the trader."""
    d = ImageDraw.Draw(img)
    d.rectangle([88, 46, 92, DESK_TOP], fill=A.STEEL[1])                 # the stand pole
    d.line([(88, 46), (88, DESK_TOP)], fill=A.STEEL[3])
    for y in (66, 105):
        d.line([(30, y), (150, y)], fill=A.STEEL[1], width=2)           # arms
    tick = max((k for k, tk in enumerate(TICKS) if t >= tk), default=-1)
    panic = 0.0 if tick < 0 else 1.0 + tick * 0.3
    glow = any(0 <= t - tk < 0.12 for tk in TICKS)
    for k, (x0, y0, x1, y1, fn, side) in enumerate(RIG):
        monitor(img, x0, y0, x1, y1, fn, t, 30 + k, panic, side, glow)


def s_desk(img, t):
    office_room(img, t)
    rig(img, t)
    if t < 7.5:
        mood, signs = 'think', False
    elif t < 9.6:
        mood, signs = 'money', False
    else:
        mood, signs = 'shock', True
    host(img, t, mood, 'stand', x=90, y=DESK_TOP + 4, signs=signs, ground=False)
    df = desk_front()
    img.paste(df, (-2, DESK_TOP), df)
    kb = keyboard()
    img.paste(kb, (70, DESK_TOP - 1), kb)
    mg = mug()
    img.paste(mg, (138, DESK_TOP - 6), mg)
    n = 2 + int(clamp(prog(t, 5.0, 7.6)) * 4)                           # energy-drink cans pile up over 12 hours
    for k in range(n):
        c = can(k)
        img.paste(c, (20 + k * 6, DESK_TOP - 5 - (k % 2)), c)
    if t >= 9.6 and any(0 <= t - tk < 0.12 for tk in TICKS):            # red flash from the screens on each tick
        a = np.array(img).astype(np.float32)
        img.paste(Image.fromarray((a * 0.75 + np.array((255, 40, 60)) * 0.25).astype(np.uint8)))


# ---------------------------------------------------------------- insert: buying 'expensive indicators'
SHOP = [('PRO SIGNAL', '$99/MO', 8.04), ('AI ORACLE', '$499/MO', 8.45), ('MOON RADAR', '$999/MO', 8.85)]


@lru_cache(None)
def cursor():
    rows = ['#.......', '##......', '#o#.....', '#oo#....', '#ooo#...', '#oooo#..', '#ooooo#.', '#oo####.',
            '#o#o#...', '##.#o#..', '#...##..']
    a = np.zeros((len(rows), 8, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch == '#':
                a[y, x] = P.OUTLINE + (255,)
            elif ch == 'o':
                a[y, x] = (255, 255, 255, 255)
    return Image.fromarray(a, 'RGBA')


def card_y(k):
    return SCR[1] + 30 + k * 40


def s_shop(img, t):
    big_monitor(img)
    x0, y0, x1, y1 = SCR
    d = ImageDraw.Draw(img)
    d.rectangle([x0, y0, x1, y0 + 12], fill=(36, 42, 86))
    P.shaded_text(img, 'INDICATOR SHOP', x0 + 6, y0 + 6, P.LEMON, anchor='lm', outline=None, shadow=None)
    spent = sum(int(p[1:].split('/')[0]) for _, p, tk in SHOP if t >= tk)
    P.shaded_text(img, 'BALANCE', x0 + 6, y0 + 20, GREY, anchor='lm', outline=None, shadow=None)
    P.shaded_text(img, f'${5000 - spent}', x1 - 6, y0 + 20, RED if spent else P.MONEY, anchor='rm',
                  outline=None, shadow=None)
    for k, (name, price, tk) in enumerate(SHOP):
        cy = card_y(k)
        d.rectangle([x0 + 4, cy, x1 - 4, cy + 34], fill=(32, 38, 76), outline=(70, 80, 130))
        g = gadget(k)
        img.paste(g, (x0 + 9, cy + 17 - g.height // 2), g)
        P.shaded_text(img, name, x0 + 34, cy + 10, P.CLOTH, anchor='lm', outline=None, shadow=None)
        P.shaded_text(img, price, x0 + 34, cy + 22, P.LEMON, anchor='lm', outline=None, shadow=None)
        bx0, by0, bx1, by1 = x1 - 44, cy + 9, x1 - 8, cy + 25
        pressed = tk <= t < tk + 0.15
        owned = t >= tk + 0.15
        dy = 1 if pressed else 0
        fill = (40, 140, 80) if not owned else (70, 74, 100)
        d.rectangle([bx0, by0 + dy, bx1, by1 + dy], fill=fill, outline=P.OUTLINE)
        if not pressed:
            d.line([(bx0 + 1, by0 + 1), (bx1 - 1, by0 + 1)], fill=P.mix(fill, (255, 255, 255), 0.35))
        P.shaded_text(img, 'OWNED' if owned else 'BUY', (bx0 + bx1) // 2 + 1, (by0 + by1) // 2 + dy,
                      GREY if owned else P.CLOTH, outline=None, shadow=None)
        if 0 <= t - tk < 0.3:                                           # click burst
            r = 4 + (t - tk) * 30
            d.ellipse([bx0 + 6 - r, by0 + 8 - r, bx0 + 6 + r, by0 + 8 + r], outline=P.LEMON[3])
    # the cursor hops from BUY to BUY
    path = [(x1 - 30, y1 - 10, 7.5)] + [(x1 - 38, card_y(k) + 17, tk) for k, (_, _, tk) in enumerate(SHOP)]
    cx, cy = path[0][:2]
    for (ax, ay, ta), (bx, by, tb) in zip(path, path[1:]):
        if t >= tb:
            cx, cy = bx, by
        elif t >= tb - 0.3:
            e = ease_io((t - (tb - 0.3)) / 0.3)
            cx, cy = lerp(ax, bx, e), lerp(ay, by, e)
    c = cursor()
    img.paste(c, (int(cx), int(cy)), c)


# ---------------------------------------------------------------- 3. the lazy investor
TREES = (18, 84)
HAMMOCK_Y = 146                      # where the ropes tie onto the trunks
CHART = (100, 62, 174, 134)
LAZY_X, LAZY_FEET = 52, FEET
FLOWER_COLS = ((250, 120, 150), (255, 226, 98), (255, 255, 250), (190, 140, 250), (255, 160, 90))


@lru_cache(None)
def meadow_front():
    """Rolling back hills with a little barn, then the grass with flowers, a dirt path and bushes (RGBA, sky clear)."""
    a = np.zeros((H, W, 3), np.uint8)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    alpha = Image.new('L', (W, H), 0)
    da = ImageDraw.Draw(alpha)
    for cx, cy, rx, col in ((20, 186, 70, (150, 196, 150)), (130, 190, 90, (150, 196, 150)),
                            (70, 196, 80, (118, 182, 104)), (170, 198, 60, (118, 182, 104))):
        box = [cx - rx, cy - 40, cx + rx, cy + 40]
        d.ellipse(box, fill=col)
        da.ellipse(box, fill=255)
        d.arc(box, 200, 300, fill=P.mix(col, (255, 250, 220), 0.35))
    for i in range(9):                                                 # far trees dotted along the hills
        x = 6 + i * 21 + int(hash01(i, 81) * 8)
        y = 160 + int(hash01(i, 82) * 8)
        d.ellipse([x - 3, y - 4, x + 3, y + 2], fill=(84, 146, 96))
        d.point((x - 1, y - 3), fill=(130, 190, 120))
        da.ellipse([x - 3, y - 4, x + 3, y + 2], fill=255)
    bx, by = 136, 166                                                  # the barn, peeking between the sign posts
    d.polygon([(bx - 9, by - 8), (bx, by - 15), (bx + 9, by - 8)], fill=(150, 50, 60))
    d.rectangle([bx - 8, by - 8, bx + 8, by], fill=(196, 70, 70))
    d.line([(bx - 9, by - 8), (bx, by - 15), (bx + 9, by - 8)], fill=(250, 240, 230))
    d.rectangle([bx - 3, by - 6, bx + 3, by], fill=(250, 240, 230))
    d.line([(bx - 3, by - 6), (bx + 3, by)], fill=(196, 70, 70))
    d.line([(bx + 3, by - 6), (bx - 3, by)], fill=(196, 70, 70))
    da.polygon([(bx - 9, by - 8), (bx, by - 15), (bx + 9, by - 8)], fill=255)
    da.rectangle([bx - 8, by - 8, bx + 8, by], fill=255)
    g = A.grass(np.array(img), 176, 50)                                # the meadow
    img = Image.fromarray(g)
    da.rectangle([0, 176, W, H], fill=255)
    d = ImageDraw.Draw(img)
    path = [(70, H), (110, H), (96, 250), (78, 214), (60, 186), (50, 178), (42, 186), (56, 214), (64, 250)]
    d.polygon(path, fill=(196, 160, 110))                              # dirt path up to the hammock
    d.line(path[2:6], fill=(222, 192, 140))
    for i in range(40):
        x, y = 50 + hash01(i, 90) * 50, 190 + hash01(i, 91) * 120
        d.point((x, y), fill=(170, 134, 92))
    for i in range(140):                                               # flowers: tiny far away, bigger up front
        x = int(hash01(i, 60) * W)
        y = 178 + int(hash01(i, 61) ** 1.4 * (H - 182))
        if 44 < x < 110 and y > 200:
            continue
        col = FLOWER_COLS[i % len(FLOWER_COLS)]
        if y < 230:
            d.point((x, y), fill=col)
        else:
            d.line([(x, y + 1), (x, y + 3)], fill=(56, 128, 72))
            d.point([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], fill=col)
            d.point((x, y), fill=(255, 220, 90))
    out = img.convert('RGBA')
    out.putalpha(alpha)
    for bx, by, r in ((8, 286, 14), (174, 270, 16), (150, 300, 12)):  # bushes along the bottom
        bush = A._vol_sprite(r * 2, r + 4, lambda v, r=r: (v.ellipse(r * 0.7, r * 0.75 + 2, r * 0.7, r * 0.6, LEAF),
                                                             v.ellipse(r * 1.3, r * 0.8 + 2, r * 0.7, r * 0.55, LEAF),
                                                             v.ellipse(r, r * 0.55, r * 0.6, r * 0.5, LEAF)))
        for k in range(3):
            P.paint(bush, [(int(r * 0.6 + k * r * 0.4), int(r * 0.5 + (k % 2) * 3), FLOWER_COLS[k])])
        out.alpha_composite(bush, (bx - bush.width // 2, by - bush.height))
    return out


def butterflies(img, t):
    d = ImageDraw.Draw(img)
    for k, (x0, y0, col) in enumerate(((40, 190, (255, 160, 90)), (84, 198, (190, 140, 250)))):
        x = x0 + math.sin(t * 0.9 + k * 2) * 12
        y = y0 + math.sin(t * 2.1 + k) * 4
        open_ = int(t * 10 + k) % 2 == 0
        d.point((x, y), fill=P.OUTLINE)
        if open_:
            d.point([(x - 1, y - 1), (x - 2, y - 1), (x + 1, y - 1), (x + 2, y - 1), (x - 1, y), (x + 1, y)], fill=col)
        else:
            d.point([(x, y - 1), (x, y - 2)], fill=col)


def birds(img, t):
    d = ImageDraw.Draw(img)
    for k in range(3):
        x = (t * 14 + k * 9) % (W + 40) - 20
        y = 40 + k * 5 + math.sin(t * 2 + k) * 1.5
        flap = int(t * 6 + k) % 2
        d.line([(x - 3, y - 1 - flap), (x, y), (x + 3, y - 1 - flap)], fill=(60, 70, 120))


def meadow(img, t):
    img.paste(hill_bg())
    P.clouds(img, t)
    birds(img, t)
    f = meadow_front()
    img.paste(f, (0, 0), f)


HAM_A, HAM_B = TREES[0] + 10, TREES[1] - 10       # where the fabric starts and ends (spreader bars)


def ham_top(x):
    """Front lip of the hammock: a gentle sag between the spreader bars."""
    u = clamp((x - HAM_A) / (HAM_B - HAM_A))
    return HAMMOCK_Y + 8 + 12 * math.sin(math.pi * u)


def ham_bot(x):
    u = clamp((x - HAM_A) / (HAM_B - HAM_A))
    return ham_top(x) + 1 + 5 * math.sin(math.pi * u)


def hammock(img, front):
    """Striped canvas cradle: the back half is drawn behind Sprout, the front lip in front (it only covers the feet)."""
    d = ImageDraw.Draw(img)
    if not front:
        for x0, xb in ((TREES[0] + 3, HAM_A), (TREES[1] - 3, HAM_B)):   # ropes from the trunks to the bars
            for dy in (-4, 4):
                d.line([(x0, HAMMOCK_Y), (xb, ham_top(xb) + dy + 2)], fill=P.WOOD[3])
        for x in range(HAM_A, HAM_B + 1):                               # back fabric, in shade
            u = clamp((x - HAM_A) / (HAM_B - HAM_A))
            y0 = ham_top(x) - 9 * math.sin(math.pi * u)
            col = RED[1] if (x // 3) % 2 else P.CLOTH[1]
            d.line([(x, y0), (x, ham_bot(x))], fill=col)
            d.point((x, y0), fill=P.mix(col, P.OUTLINE, 0.5))
        return
    for x in range(HAM_A, HAM_B + 1):
        top, bot = ham_top(x), ham_bot(x)
        base = RED if (x // 3) % 2 else P.CLOTH
        d.line([(x, top), (x, bot)], fill=base[2])
        d.point((x, top), fill=base[4])
        d.point((x, bot), fill=base[0])
        d.point((x, bot + 1), fill=P.OUTLINE)
    for xb in (HAM_A, HAM_B):                                          # wooden spreader bars
        d.line([(xb, ham_top(xb) - 2), (xb, ham_bot(xb) + 3)], fill=P.WOOD[1], width=2)
        d.point((xb, ham_top(xb) - 2), fill=P.WOOD[3])


def s_lazy(img, t):
    meadow(img, t)
    d = ImageDraw.Draw(img)
    for x in TREES:
        tr = tree()
        blit(img, tr, x, 186, ground=True)
    P.local_shadow(img, LAZY_X, 186, 46, 3)
    hammock(img, front=False)
    # the sign board with the race chart
    if t >= 16.30:
        p = back_out(prog(t, 16.30, 16.55))
        x0, y0, x1, y1 = CHART
        dy = int((1 - p) * 70)
        for px in (x0 + 8, x1 - 8):
            if y1 + dy >= 186:                                          # still rising out of the ground
                continue
            d.rectangle([px - 1, y1 + dy, px + 1, 186], fill=P.WOOD[1])
            d.line([(px - 1, y1 + dy), (px - 1, 186)], fill=P.WOOD[3])
        plate(img, x0, y0 + dy, x1, y1 + dy)
        P.shaded_text(img, 'LAZY', x0 + 6, y0 + dy + 7, INK_GREEN, anchor='lm', outline=None, shadow=None)
        P.shaded_text(img, 'HEDGE FUNDS', x0 + 6, y0 + dy + 16, INK_GREY, anchor='lm', outline=None, shadow=None)
        cx0, cy0, cx1, cy1 = x0 + 5, y0 + dy + 24, x1 - 5, y1 + dy - 5
        d.line([(cx0, cy0), (cx0, cy1), (cx1, cy1)], fill=INK[1])
        q = clamp(prog(t, 16.6, 19.4))
        n = int((cx1 - cx0) * q)
        for line, rise, wob, col in ((0, 0.45, 3, GREY[1]), (1, 0.95, 1.5, GREEN[1])):
            pts = []
            for i in range(n + 1):
                u = i / (cx1 - cx0)
                v = rise * u ** (1.6 if line else 1.0) + wob / 40 * math.sin(i * (0.9 if line == 0 else 0.5) + line)
                pts.append((cx0 + 1 + i, cy1 - 2 - v * (cy1 - cy0 - 4)))
            if len(pts) > 1:
                d.line(pts, fill=col, width=2 if line else 1)
        if t >= 19.35:
            sparkles(img, t, [(cx1 - 2, cy0 + 2)])
    # Sprout: one coin into the chest, then off to the hammock
    ch = chest()
    chx, chy = 128, 196
    if t < 16.3:
        blit(img, ch, chx, chy, ground=True)
    if t < 15.9:
        host(img, t, 'happy' if t < 14.4 else 'wink', 'point' if 13.0 <= t < 14.4 else 'stand', x=LAZY_X + 40)
        if t < 14.5:
            blit(img, coin(), LAZY_X + 40 + 20, LAZY_FEET - 20, anchor='mm')
        fly(img, coin(), t, 14.5, 0.45, (LAZY_X + 60, LAZY_FEET - 20), (chx, chy - 18), arc=16)
        if 14.95 <= t < 15.9:
            sparkles(img, t, [(chx - 8, chy - 26), (chx + 10, chy - 22)])
    else:
        p = clamp(prog(t, 15.9, 16.4))
        hx = lerp(LAZY_X + 40, LAZY_X, ease_io(p))
        hy = lerp(LAZY_FEET, ham_bot(LAZY_X) + 2, ease_io(p)) - 20 * math.sin(math.pi * p)
        host(img, t, 'sleep' if p >= 1 else 'happy', 'stand', x=hx, y=hy, signs=p >= 1, ground=p < 1)
    hammock(img, front=True)
    butterflies(img, t)


# ---------------------------------------------------------------- 4. the casino vs the algorithms
def s_casino(img, t):
    img.paste(casino_bg())
    d = ImageDraw.Draw(img)
    plate(img, 52, 30, 128, 46, fill=(70, 20, 50))                        # CASINO marquee with chasing bulbs
    P.shaded_text(img, 'CASINO', 90, 38, P.LEMON)
    for i, x in enumerate(range(54, 128, 6)):
        on = (i + int(t * 8)) % 3 == 0
        for y in (28, 48):
            d.point((x, y), fill=(255, 240, 160) if on else (140, 90, 60))
    for lx in (40, 140):                                                  # lamp cones
        d.polygon([(lx - 3, 60), (lx + 3, 60), (lx + 22, TABLE_TOP), (lx - 22, TABLE_TOP)], fill=(130, 46, 74))
        d.rectangle([lx - 4, 56, lx + 4, 60], fill=P.LEMON[2], outline=P.OUTLINE)
    flash = 22.74 <= t < 23.6
    rob = server_robot(eyes_on=not flash or int(t * 10) % 2 == 0)
    rx = 128
    sweep = prog(t, 23.66, 24.05)
    img.paste(rob, (rx - rob.width // 2, TABLE_TOP + 6 - rob.height), rob)
    if t >= 22.74:                                                        # a billion on its chest
        plate(img, rx - 33, TABLE_TOP - 54, rx + 33, TABLE_TOP - 42, fill=(20, 40, 30))
        P.shaded_text(img, '$1 BILLION', rx + 1, TABLE_TOP - 48, GREEN, outline=None, shadow=None)
    if t < 22.74:
        mood = 'idle' if t < 21.0 else 'happy'
    elif t < 23.8:
        mood = 'shock'
    else:
        mood = 'sad'
    host(img, t, mood, 'stand', x=40, y=TABLE_TOP + 6, signs=mood in ('shock', 'sad'), ground=False)
    tb = casino_table()
    img.paste(tb, (-2, TABLE_TOP), tb)
    for dx, n, col in ROBOT_STACKS:                                     # the robot's chips, sorted by colour
        st = chip_stack(n, col)
        img.paste(st, (rx + dx - st.width // 2, TABLE_TOP + 9 - st.height), st)
    # Sprout's last little stack: pushed in, then swept away by the robot's arm
    push = ease_out(prog(t, 21.1, 21.5))
    chx = lerp(64, 92, push)
    if sweep > 0:
        chx = lerp(92, rx - 42, ease_io(sweep))
    if sweep < 1:
        st = chip_stack(3, 0)
        img.paste(st, (int(chx - st.width // 2), TABLE_TOP + 9 - st.height), st)
    if 23.4 <= t < 24.3:                                                 # the arm reaches out across the felt
        reach = clamp(prog(t, 23.4, 23.66)) * (1 - clamp(prog(t, 24.05, 24.3)))
        hand = chx + 6 if sweep > 0 else lerp(rx - 20, 98, reach)
        d.line([(rx - 26, TABLE_TOP - 20), (hand, TABLE_TOP + 3)], fill=ROBOT[1], width=3)
        d.line([(rx - 26, TABLE_TOP - 21), (hand, TABLE_TOP + 2)], fill=ROBOT[3])
        d.rectangle([hand - 3, TABLE_TOP, hand + 3, TABLE_TOP + 5], fill=ROBOT[2], outline=P.OUTLINE)


# ---------------------------------------------------------------- 5. the index fund: own the whole downtown
CITY_BASE = 184
CITY = [  # (x centre, width, height, body ramp) of the near office towers; the middle one carries the S&P sign
    (14, 26, 92, P.ramp((150, 186, 222))), (44, 28, 118, P.ramp((226, 186, 150))), (90, 36, 130, P.ramp((196, 200, 214))),
    (136, 28, 110, P.ramp((180, 214, 166))), (166, 24, 86, P.ramp((234, 160, 140))),
]
FAR = [(i * 13 - 4, 50 + int(hash01(i, 44) * 62)) for i in range(15)]      # (x, height) of the far skyline
FLAG_T = [26.60 + k * 0.22 for k in range(14)]
FLAGS = [('near', 1), ('far', 3), ('near', 3), ('far', 9), ('near', 0), ('far', 5), ('near', 4), ('far', 1),
         ('far', 12), ('far', 7), ('far', 13), ('far', 2), ('far', 10), ('far', 6)]


@lru_cache(None)
def office_tower(k, lvl):
    """A downtown office tower; lvl 0..4 is how many of its windows glow gold (the companies you own)."""
    _, w, h, R = CITY[k]
    im = A._vol_sprite(w, h, lambda v: (v.box(0, 5, w - 1, h - 1, R, roundx=0.7, roundy=0.05),
                                        v.box(3, 0, w - 4, 5, R, roundx=0.7, roundy=0.6)))
    d = ImageDraw.Draw(im)
    for y in range(12, h - 12, 6):
        for x in range(4, w - 4, 5):
            on = hash01(x * 13 + y, k + 70) < lvl / 4 * 0.8
            d.rectangle([x, y, x + 2, y + 3], fill=(255, 220, 110) if on else P.mix(P.GLASS[1], R[1], 0.3))
            if not on:
                d.point((x, y), fill=P.GLASS[3])
    d.rectangle([w // 2 - 4, h - 9, w // 2 + 4, h - 1], fill=P.GLASS[1])                # glass lobby doors
    d.line([(w // 2, h - 9), (w // 2, h - 1)], fill=P.OUTLINE)
    return im


def roof_flag(img, x, y, t, t0):
    """A little gold pennant popping up on a rooftop: one more company owned."""
    p = back_out(prog(t, t0, t0 + 0.25))
    if p <= 0:
        return
    d = ImageDraw.Draw(img)
    top = int(y - 9 * p)
    d.line([(x, y), (x, top)], fill=A.STEEL[3])
    wave = int(t * 6) % 2
    d.polygon([(x + 1, top), (x + 6, top + 2 + wave), (x + 1, top + 4)], fill=P.LEMON[3], outline=P.LEMON[0])


def us_flag(img, x, y, t):
    d = ImageDraw.Draw(img)
    d.line([(x, y), (x, y - 16)], fill=A.STEEL[3])
    for r in range(7):
        off = round(math.sin(t * 5 + r * 0.6) * 0.6)
        d.line([(x + 1, y - 16 + r + off), (x + 13, y - 16 + r + off)], fill=RED[2] if r % 2 == 0 else P.CLOTH[3])
    d.rectangle([x + 1, y - 16, x + 5, y - 13], fill=P.SHIRT[2])
    d.point([(x + 2, y - 15), (x + 4, y - 15)], fill=(255, 255, 255))


def s_index(img, t):
    a = np.zeros((H, W, 3), np.uint8)
    a[:CITY_BASE] = sky_array(CITY_BASE)
    img.paste(Image.fromarray(a))
    P.clouds(img, t)
    d = ImageDraw.Draw(img)
    count = 0 if t < 26.38 else 500 if t >= 29.12 else int(round(500 * ease_io(prog(t, 26.38, 29.12))))
    lvl = min(4, count * 5 // 500)
    far_col = P.mix((112, 138, 196), P.SKY_BOT, 0.45)
    for i, (x, h) in enumerate(FAR):                                     # the far skyline
        d.rectangle([x, CITY_BASE - h, x + 11, CITY_BASE], fill=far_col)
        d.line([(x, CITY_BASE - h), (x, CITY_BASE)], fill=P.mix(far_col, (255, 244, 220), 0.25))
        for wy in range(CITY_BASE - h + 4, CITY_BASE - 2, 5):
            for wx in (x + 3, x + 7):
                on = hash01(wx + wy * 3, i) < lvl / 4 * 0.7
                d.point((wx, wy), fill=(255, 226, 130) if on else P.mix(far_col, (255, 244, 220), 0.4))
    for k, (kind, j) in enumerate(FLAGS):
        if kind == 'far':
            x, h = FAR[j]
            roof_flag(img, x + 5, CITY_BASE - h, t, FLAG_T[k])
    for k, (x, w, h, R) in enumerate(CITY):
        tw = office_tower(k, lvl)
        img.paste(tw, (x - tw.width // 2, CITY_BASE - tw.height + 1), tw)
    for k, (kind, j) in enumerate(FLAGS):
        if kind == 'near':
            x, w, h, _ = CITY[j]
            roof_flag(img, x - 3, CITY_BASE - h - 1, t, FLAG_T[k])
    us_flag(img, CITY[1][0] + 6, CITY_BASE - CITY[1][2] - 1, t)
    # the S&P 500 billboard on the tallest tower, counting the companies you own
    top = CITY_BASE - CITY[2][2]
    for lx in (76, 104):
        d.line([(lx, top - 3), (lx, top)], fill=A.STEEL[2])
    plate(img, 60, top - 24, 120, top - 3)
    P.shaded_text(img, 'S&P 500', 91, top - 18, INK, outline=None, shadow=None)
    if count:
        P.shaded_text(img, f'{count} OWNED', 91, top - 9, INK_GREEN, outline=None, shadow=None)
    if t >= 29.12:
        sparkles(img, t, [(56, top - 22), (124, top - 16), (90, top - 30)])
    # street: sidewalk and road
    d.rectangle([0, CITY_BASE + 1, W, 200], fill=(206, 202, 218))
    for x in range(0, W, 14):
        d.line([(x, CITY_BASE + 1), (x, 200)], fill=(170, 166, 196))
    d.line([(0, CITY_BASE + 1), (W, CITY_BASE + 1)], fill=(130, 126, 160))
    d.rectangle([0, 201, W, H], fill=(76, 74, 98))
    d.line([(0, 201), (W, 201)], fill=(150, 146, 176))
    for x in range(0, W, 24):
        d.line([(x, 214), (x + 12, 214)], fill=P.LEMON[2])
    host(img, t, 'happy', 'cheer' if t >= 29.12 else 'point' if t >= 25.6 else 'stand', x=30)


# ---------------------------------------------------------------- 6. the companies work around the clock
SPROUT_W = (30, FEET)
COIN_STACK = [(x * 8 - 16 + 4 * r, r * 6) for r, n in enumerate((5, 4, 2, 1)) for x in range(n)]
POT = (72, FEET)


def beach_chair(img, x, feet, front):
    d = ImageDraw.Draw(img)
    if not front:
        for k in range(14):                                           # striped canvas back
            col = (RED[2] if (k // 3) % 2 else P.CLOTH[3])
            d.line([(x - 14 + k // 2, feet - 34 + k * 2), (x + 14 + k // 2, feet - 34 + k * 2)], fill=col)
        d.line([(x - 15, feet - 35), (x - 7, feet - 6)], fill=P.WOOD[1], width=2)
        d.line([(x + 13, feet - 35), (x + 21, feet - 6)], fill=P.WOOD[1], width=2)
    else:
        d.line([(x - 16, feet - 6), (x + 18, feet - 6)], fill=P.WOOD[2], width=2)
        d.line([(x - 16, feet - 6), (x - 20, feet)], fill=P.WOOD[1], width=2)
        d.line([(x + 18, feet - 6), (x + 22, feet)], fill=P.WOOD[1], width=2)


RAIL_Y = 150                         # top of the rooftop's glass railing
DECK_Y = 170                         # where the deck boards start


@lru_cache(None)
def roof_deck():
    """Sprout's rooftop sun deck across from the towers: glass railing, wooden boards, potted plants (RGBA)."""
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    glass = (170, 214, 240, 150)
    for x0 in range(0, W, 30):                                          # glass panels with steel posts
        d.rectangle([x0 + 1, RAIL_Y + 2, x0 + 28, DECK_Y - 1], fill=glass)
        d.line([(x0 + 4, DECK_Y - 3), (x0 + 12, RAIL_Y + 4)], fill=(235, 248, 255, 200))
        d.rectangle([x0 - 1, RAIL_Y, x0 + 1, DECK_Y], fill=A.STEEL[2] + (255,))
    d.rectangle([0, RAIL_Y - 1, W, RAIL_Y + 1], fill=A.STEEL[3] + (255,))  # handrail
    d.line([(0, RAIL_Y - 1), (W, RAIL_Y - 1)], fill=A.STEEL[4] + (255,))
    for y in range(DECK_Y, H):                                          # deck boards, lighter far away
        f = (y - DECK_Y) / (H - DECK_Y)
        d.line([(0, y), (W, y)], fill=P.mix(P.WOOD[3], P.WOOD[2], f) + (255,))
    for row, y in enumerate(range(DECK_Y + 3, H, 6)):
        d.line([(0, y), (W, y)], fill=P.WOOD[1] + (255,))
        d.line([(0, y + 1), (W, y + 1)], fill=P.mix(P.WOOD[3], P.WOOD[4], 0.5) + (255,))
        for x in range(int(hash01(row, 7) * 40), W, 44):
            d.line([(x, y - 5), (x, y)], fill=P.WOOD[1] + (255,))
    d.line([(0, DECK_Y), (W, DECK_Y)], fill=P.WOOD[0] + (255,))
    for x, feet, r in ((158, 192, 8), (176, 200, 7), (8, 270, 9), (170, 284, 10)):   # potted plants
        pot = A._vol_sprite(r + 4, r + 2, lambda v, r=r: v.box(0, 0, r + 3, r + 1, P.ramp((196, 110, 80)), roundx=0.8, roundy=0.3))
        leaves = A._vol_sprite(r * 2 + 4, r + 6, lambda v, r=r: (v.ellipse(r * 0.7 + 2, r * 0.7 + 3, r * 0.7, r * 0.6, LEAF),
                                                                   v.ellipse(r * 1.3 + 2, r * 0.7 + 3, r * 0.7, r * 0.6, LEAF),
                                                                   v.ellipse(r + 2, r * 0.45 + 1, r * 0.55, r * 0.5, LEAF)))
        d.ellipse([x - r, feet - 2, x + r, feet + 2], fill=P.mix(P.WOOD[1], (40, 46, 96), 0.4) + (255,))   # contact shadow
        img.alpha_composite(leaves, (x - leaves.width // 2, feet - pot.height - leaves.height + 4))
        img.alpha_composite(pot, (x - pot.width // 2, feet - pot.height))
    return img


def string_lights(img, t, q):
    """Fairy lights strung along the railing; they glow when the sky goes dark."""
    d = ImageDraw.Draw(img)
    pts = [(x, RAIL_Y - 8 + 4 * math.sin(math.pi * ((x % 60) / 60))) for x in range(0, W + 1, 3)]
    d.line(pts, fill=(60, 56, 80))
    for i, (x, y) in enumerate(pts[::3]):
        col = (255, 226, 120) if q >= 0.5 or (i + int(t * 3)) % 4 else (150, 130, 90)
        d.point((x, y + 1), fill=col)


def s_work(img, t):
    q = work_sky(t)
    a = np.zeros((H, W, 3), np.uint8)
    a[:176] = P.pixel_sky(176, day_night_bands(q))
    if q < 0.5:
        a[:176] = P.sun_glow(a[:176], *P.SUN)
    img.paste(Image.fromarray(a))
    stars(img, 150, q)
    if q >= 0.5:
        ImageDraw.Draw(img).ellipse([142, 30, 152, 40], fill=(244, 240, 210))
    else:
        P.clouds(img, t)
    lit = q >= 0.5
    for k, (x, h, names, R) in enumerate(TOWERS):
        t0 = TOWER_T[k]
        if t < t0:
            continue
        p = back_out(prog(t, t0, t0 + 0.3))
        tw = tower(k, lit)
        top = TOWER_BASE - int(h * min(p, 1.06))
        img.paste(tw.crop((0, 0, tw.width, TOWER_BASE - top + 1)), (x - tw.width // 2, top))
        if p >= 0.98:                                                 # name plate on the roof
            tws = [text_mask(s).shape[1] for s in names]
            pw = max(tws) + 6
            ph = 9 * len(names) + 2
            plate(img, x - pw // 2, top - ph - 1, x + pw // 2, top - 1)
            for j, s in enumerate(names):
                P.shaded_text(img, s, x + 1, top - ph + 4 + j * 9, INK, outline=None, shadow=None)
    img.paste(roof_deck(), (0, 0), roof_deck())
    string_lights(img, t, q)
    sx, feet = SPROUT_W
    beach_chair(img, sx, feet, front=False)
    host(img, t, 'happy', 'stand', x=sx + 2, y=feet - 4, outfit='shades', ground=False)
    beach_chair(img, sx, feet, front=True)
    P.local_shadow(img, sx + 2, feet, 34, 2)
    px, pf = POT
    collected = sum(1 for k in range(12) if t >= 34.9 + k * 0.12 + 0.5)
    for k, (cx, cy) in enumerate(COIN_STACK[:collected]):           # the coins pile up beside Sprout
        c = coin()
        img.paste(c, (px + cx - c.width // 2, pf - cy - c.height), c)
    for k in range(12):                                              # coins tumble out of every front door
        t0 = 34.9 + k * 0.12
        src = (TOWERS[k % 4][0], TOWER_BASE - 34)                   # out of the office windows
        fly(img, coin(), t, t0, 0.5, src, (px, pf - 10), arc=18)
    if t >= 35.4:
        sparkles(img, t, [(px - 8, pf - 18), (px + 20, pf - 14)])


# ---------------------------------------------------------------- 7. buy the whole haystack
@lru_cache(None)
def needle_small():
    """The needle stuck in the haystack: steel shaft, eye at the top, a red thread tail."""
    im = Image.new('RGBA', (16, 11), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.line([(1, 9), (12, 2)], fill=A.STEEL[2])
    d.line([(2, 9), (13, 2)], fill=A.STEEL[4])
    d.point((12, 2), fill=(0, 0, 0, 0))                                 # the eye
    d.line([(13, 1), (15, 3), (14, 6), (15, 9)], fill=RED[2])
    return P.outline_img(im)


@lru_cache(None)
def needle_closeup():
    """Extreme close-up: straw fills the frame, a steel needle half buried in it."""
    rng = np.random.RandomState(4)
    a = np.zeros((H, W, 3), np.uint8)
    for y in range(H):
        a[y] = P.mix(HAY[2], HAY[1], y / H)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)

    def straws(n, seed, wide):
        r = np.random.RandomState(seed)
        for _ in range(n):
            x, y = r.uniform(-20, W + 20), r.uniform(0, 230)
            ang = r.uniform(-0.5, 0.5) + (0.0 if r.rand() < 0.7 else 1.2)
            L = r.uniform(18, 46)
            x2, y2 = x + math.cos(ang) * L, y + math.sin(ang) * L
            lit = (x + y) / (W + 230) < 0.5
            d.line([(x, y), (x2, y2)], fill=HAY[1], width=wide + 1)
            d.line([(x, y - 1), (x2, y2 - 1)], fill=HAY[4] if lit else HAY[3], width=wide)
    straws(480, 1, 2)
    tip, eye = (34, 176), (152, 82)                                      # the needle
    dx, dy = eye[0] - tip[0], eye[1] - tip[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    for i in range(int(L)):
        w = min(3.0, 0.4 + i * 0.12)
        cx, cy = tip[0] + ux * i, tip[1] + uy * i
        d.line([(cx - nx * w, cy - ny * w), (cx + nx * w, cy + ny * w)], fill=A.STEEL[2])
        d.point((cx - nx * (w - 0.5), cy - ny * (w - 0.5)), fill=A.STEEL[4])
        d.point((cx + nx * w, cy + ny * w), fill=A.STEEL[0])
    ex, ey = eye[0] - ux * 9, eye[1] - uy * 9
    d.line([(ex - ux * 4, ey - uy * 4), (ex + ux * 4, ey + uy * 4)], fill=HAY[1], width=2)    # the eye slot
    d.line([(ex - 8, ey + 18), (ex - 2, ey + 2), (ex + 6, ey - 4), (ex + 14, ey + 6), (ex + 18, ey + 22)],
           fill=RED[2], width=2)                                         # red thread through the eye
    straws(34, 2, 2)                                                     # a few straws lie across it
    return img


def s_needle(img, t):
    img.paste(needle_closeup())
    p = ease_out(prog(t, 39.2, 39.6))                                    # the magnifying glass slides in
    cx, cy = lerp(214, 112, p), lerp(40, 104, p) + math.sin(t * 6) * 1.5
    r = 30
    a = np.array(img).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    lens = (xx - cx) ** 2 + (yy - cy) ** 2 < r * r
    a[lens] = a[lens] * 0.8 + np.array((210, 236, 255)) * 0.2
    img.paste(Image.fromarray(a.astype(np.uint8)))
    d = ImageDraw.Draw(img)
    hx, hy = cx + r * 0.72, cy + r * 0.72
    d.line([(hx, hy), (hx + 26, hy + 26)], fill=P.WOOD[1], width=6)
    d.line([(hx, hy - 1), (hx + 26, hy + 25)], fill=P.WOOD[3], width=2)
    d.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], outline=P.OUTLINE, width=1)
    d.ellipse([cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1], outline=A.STEEL[2], width=3)
    d.arc([cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4], 200, 250, fill=(255, 255, 255), width=2)
    if t >= 39.6:
        P.sparkle(img, 140, 90, t)
        P.sparkle(img, 70, 150, t + 0.3)


STACK_X, STACK_BOT = 120, 196
DIGGER = 84


def s_haystack(img, t):
    img.paste(sunset_bg())
    sunset_clouds(img, t)
    hs = haystack()
    blit(img, hs, STACK_X, STACK_BOT, ground=True)
    d = ImageDraw.Draw(img)
    digging = 37.0 <= t < 41.1
    if digging:                                                       # straw flying out of the stack
        for i in range(8):
            age = (t * 3 + hash01(i, 31)) % 1
            hx = STACK_X - 30 + age * (-22 - i * 2)
            hy = STACK_BOT - 30 - math.sin(age * math.pi) * (14 + i * 2)
            d.line([(hx, hy), (hx + 2, hy - 1)], fill=HAY[3 if i % 2 else 2])
    if t >= 37.0 and t < 41.1:                                           # the needle, right under the trader's nose
        nd = needle_small()
        img.paste(nd, (STACK_X - 34, STACK_BOT - 30), nd)
        if int(t * 2) % 2 == 0:
            P.sparkle(img, STACK_X - 22, STACK_BOT - 28, t, col=(220, 236, 255))
    shocked = t >= 41.1
    face = 'o' if shocked else 'sad'
    tr = trader(3, 'hold' if not shocked else 'idle', face, sweat=not shocked)
    blit(img, tr, DIGGER, STACK_BOT, ground=True)
    if not shocked:
        mg = magnifier()
        bob = int(math.sin(t * 9) * 1)
        img.paste(mg, (DIGGER + 2, STACK_BOT - 20 + bob), mg)
    else:
        mg = magnifier()
        img.paste(mg, (DIGGER + 8, STACK_BOT - 10), mg)
    # Sprout: thinks, then hops up and claims the whole stack
    top = STACK_BOT - hs.height + 6
    if t < 41.1:
        host(img, t, 'think' if t < 40.7 else 'happy', 'point' if 38.6 <= t < 40.2 else 'stand', x=30,
             signs=t < 40.7)
    else:
        p = clamp(prog(t, 41.1, 41.55))
        x = lerp(30, STACK_X - 2, ease_io(p))
        y = lerp(FEET, top, ease_io(p)) - 26 * math.sin(math.pi * p)
        host(img, t, 'happy', 'cheer' if p >= 1 else 'stand', x=x, y=y, ground=False)
        if p >= 1:
            sparkles(img, t, [(STACK_X - 30, top - 6), (STACK_X + 28, top - 2), (STACK_X - 18, top + 18),
                              (STACK_X + 22, top + 22)])


# ---------------------------------------------------------------- 8. sign-off
CTA_X = 70


def s_cta(img, t):
    img.paste(sunset_bg())
    sunset_clouds(img, t)
    hs = haystack()
    blit(img, hs, STACK_X + 20, STACK_BOT, ground=True)
    waving = t >= 42.95
    host(img, t, 'happy', 'wave' if waving else 'cheer', x=CTA_X)
    if waving:
        text_bubble(img, 'FOLLOW!', CTA_X + 12, FEET - 54, tail_x=CTA_X + 6)


SCENE_FN = {'hook': s_hook, 'loss': s_loss, 'desk': s_desk, 'shop': s_shop, 'lazy': s_lazy, 'casino': s_casino,
            'index': s_index, 'work': s_work, 'haystack': s_haystack, 'needle': s_needle, 'cta': s_cta}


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


def scene_at(t):
    name = SCENES[0][1]
    for s, n in SCENES:
        if t >= s:
            name = n
    return name


# ---------------------------------------------------------------- camera
# Shots: (start, pixel size, focus x, focus y, move duration), same rules as the crash Short:
# 6 is the full wide shot, 12 a 2x close-up; only the short snap between shots passes in-between sizes.
CAM = [
    (0.00, 6, 90, 140, 0),
    (4.75, 6, 90, 140, 0),
    (9.55, 12, 90, 150, 0), (10.05, 18, 90, 150, 0), (10.72, 24, 90, 149, 0),      # panic: closer on every tick
    (11.80, 6, 90, 140, 0), (14.45, 18, 122, 180, 0), (15.60, 6, 90, 140, 0),      # ECU: the one coin goes in
    (20.25, 7, 90, 140, 0), (22.74, 15, 128, 86, 0), (23.55, 7, 90, 140, 0),       # ECU: the robot's face
    (24.75, 7, 90, 140, 0), (29.12, 18, 90, 34, 0), (29.95, 7, 90, 140, 0),        # ECU: 500 OWNED
    (30.55, 6, 90, 140, 0), (35.40, 12, 54, 174, 0),                               # ECU: collecting the coins
    (36.50, 7, 90, 140, 0), (39.20, 6, 90, 140, 0), (40.40, 7, 90, 140, 0), (41.05, 7, 98, 140, 0.3),
    (42.70, 6, 90, 140, 0), (42.80, 12, CTA_X + 6, 172, 0.25),
]
OUT_W, OUT_H = W * 6, H * 6
CENTER = (540, 840)                  # output pixel where the focus lands


def camera_at(t):
    p, fx, fy = 6.0, 90.0, 140.0
    for t0, p1, x1, y1, dur in CAM:
        if t < t0:
            break
        if dur and t < t0 + dur:
            e = ease_io((t - t0) / dur)
            return lerp(p, p1, e), lerp(fx, x1, e), lerp(fy, y1, e)
        p, fx, fy = p1, x1, y1
    return p, fx, fy


def shoot(a, p, fx, fy):
    """Frame the logical picture a (display coordinates) through the camera, straight to output pixels."""
    fy += SHIFT
    fx = clamp(fx, CENTER[0] / p, W - (OUT_W - CENTER[0]) / p)
    fy = clamp(fy, CENTER[1] / p, H - (OUT_H - CENTER[1]) / p)
    xs = np.clip(np.floor((np.arange(OUT_W) - CENTER[0]) / p + fx).astype(int), 0, W - 1)
    ys = np.clip(np.floor((np.arange(OUT_H) - CENTER[1]) / p + fy).astype(int), 0, H - 1)
    return a[ys][:, xs]


def render_logical(t, fi=0):
    """The finished 1080x1920 frame minus captions: the scene through the camera, wipes on top at 6x."""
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
    under = big[::6, ::6].copy()
    over = Image.fromarray(under)
    wipe(over, t)
    over = np.array(over)
    m = (over != under).any(-1).repeat(6, 0).repeat(6, 1)
    big[m] = over.repeat(6, 0).repeat(6, 1)[m]
    return big
