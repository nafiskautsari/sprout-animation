"""Paper money makes no sense!: every scene of the Short, painted style, Sprout hosting.

Render with  python src/render.py --video paper_money --style painted --mascot sprout
Timings live in paper_money_timeline.py; the story is in scripts/paper_money/SCRIPT.md.
Hook concept from Tuttle Twins' "Paper money makes no sense!": an indignant claim, answered by the gold-standard
story. Sprout is real gold, so a slip of paper buying more than it does is personal.

Shots vary on purpose: Sprout close-ups, prop macros with no Sprout, wide story shots and a cross-section tilt.
Props shared with the inflation Short (coins, gold bars, shears, plates, foreground) are imported from there.
"""
import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw

import painted as P
import painted_assets as A
import sprout
import inflation_scenes as IS
from pixel import W, H, GROUND, FPS, hash01, prog, lerp, ease_out, ease_io, back_out, clamp, blit, text_mask
import paper_money_timeline as TL
from paper_money_timeline import WIPES, SCENES, SHAKES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VO = os.path.join(ROOT, 'voice-over', 'vo-paper money makes no sense.mp3')
SHIFT = IS.SHIFT
FEET = IS.FEET
_FRAME = [0]

INK, INK_RED, GOLD, STEEL, RED, GREEN = IS.INK, IS.INK_RED, IS.GOLD, IS.STEEL, IS.RED, P.MONEY
MARBLE, STONE, BRICK = IS.MARBLE, IS.STONE, IS.BRICK
PAPER = P.ramp((236, 226, 196))
BURLAP = P.ramp((196, 156, 100), cool=(90, 50, 50))
SOIL = P.ramp((150, 100, 70), cool=(60, 30, 40))
VELVET = P.ramp((190, 40, 70))
ORANGE = P.ramp((247, 147, 26), cool=(130, 50, 40))
APPLE = P.ramp((222, 56, 60))
plate, sparkles, fly, text_bubble = IS.plate, IS.sparkles, IS.fly, IS.text_bubble


# ---------------------------------------------------------------- Sprout (the host)
@lru_cache(None)
def _talk():
    return sprout.mouth_track(VO, FPS)


def host(img, t, mood='idle', pose='stand', x=90, y=FEET, flip=False, signs=False, ground=True):
    """Sprout, lip-synced to the VO. Always drawn from sprout.py, never redrawn here."""
    fi = _FRAME[0]
    a = int(t * 7)
    talk = _talk()
    lv = talk[fi] if fi < len(talk) else 0
    spr = sprout.painted_sprite(mood, pose, a, talk=lv, blink=a % 22 == 0, signs=signs)
    spr = spr.crop((0, 0, spr.width, 39))          # feet on the bottom row, so 'mb' grounds them
    return blit(img, spr, x, y, flip=flip, ground=ground)


def townsperson(i, pose='idle', face='happy', step=0, sweat=False):
    return A.crowd_person(i, pose=pose, face=face, step=step, sweat=sweat).hi


# ---------------------------------------------------------------- props
@lru_cache(None)
def big_bill(w, h, pale=0.0):
    """A banknote drawn natively at w x h: lit from the top-left, framed border, corner 100s, a '$' seal.
    pale 0..1 washes it toward grey paper (the dollar losing its value)."""
    ramp = [P.mix(c, (176, 180, 170), pale * 0.8) for c in GREEN]
    a = np.zeros((h, w, 3), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    light = 1 - (xx / w * 0.5 + yy / h * 0.5)                                    # top-left is brightest
    lvl = np.clip(np.floor(light * 2.4 + 2), 2, 4).astype(int)
    for k in (2, 3, 4):
        a[lvl == k] = ramp[k - 1] if k < 4 else ramp[3]
    b = max(2, h // 9)
    border = (xx < b) | (yy < b) | (xx >= w - b) | (yy >= h - b)
    a[border] = ramp[1]
    inner = ((xx == b + 1) | (xx == w - b - 2)) & (yy > b) & (yy < h - b - 1) | \
            ((yy == b + 1) | (yy == h - b - 2)) & (xx > b) & (xx < w - b - 1)
    a[inner] = ramp[0]
    a[(yy == 0) | (xx == 0)] = ramp[4]
    seal_r = h * 0.3
    seal = ((xx - (w - 1) / 2) ** 2 + (yy - (h - 1) / 2) ** 2) <= seal_r ** 2
    a[seal] = ramp[4]
    ring = np.abs(np.hypot(xx - (w - 1) / 2, yy - (h - 1) / 2) - seal_r) < 0.7
    a[ring] = ramp[1]
    im = Image.fromarray(np.dstack([a, np.full((h, w), 255, np.uint8)]), 'RGBA')
    big = h >= 40
    P.shaded_text(im, '$', w // 2 + 1, h // 2 + 1, [tuple(c) for c in (ramp[0],) * 2 + (ramp[1],) * 3],
                  scale=3 if big else 1 if h < 26 else 2, outline=None, shadow=None)
    if h >= 26:
        for cx, cy in ((b + 9, b + 6), (w - b - 9, h - b - 6)):
            P.shaded_text(im, '100', cx, cy, [tuple(c) for c in (ramp[0],) * 3 + (ramp[1],) * 2], outline=None, shadow=None)
    return P.outline_img(im)


def crinkle(im, amp, t):
    """Bend a paper sprite: each column slides up or down on a travelling wave (the bill flapping)."""
    if amp < 0.5:
        return im
    a = np.array(im)
    pad = int(math.ceil(amp)) + 1
    out = np.zeros((a.shape[0] + 2 * pad, a.shape[1], 4), np.uint8)
    for x in range(a.shape[1]):
        dy = int(round(amp * math.sin(x * 0.22 + t * 22)))
        out[pad + dy:pad + dy + a.shape[0], x] = a[:, x]
    return Image.fromarray(out, 'RGBA')


@lru_cache(None)
def gold_sack(big=False):
    """A burlap sack bulging with gold, its mouth open on a heap of coins."""
    w, h = (26, 24) if big else (16, 15)
    def b(v):
        v.ellipse(w / 2, h * 0.62, w / 2 - 0.5, h * 0.38, BURLAP)
        v.box(w * 0.3, h * 0.12, w * 0.7, h * 0.32, BURLAP, roundx=0.8, roundy=0.5)
        v.ellipse(w / 2, h * 0.14, w * 0.26, h * 0.12, GOLD)
    im = A._vol_sprite(w, h, b)
    d = ImageDraw.Draw(im)
    d.line([(w * 0.3 + 1, h * 0.34 + 1), (w * 0.7 + 1, h * 0.34 + 1)], fill=P.WOOD[1])       # the tie
    for x in range(int(w * 0.35), int(w * 0.68), 3):
        d.point((x + 1, int(h * 0.12)), fill=GOLD[4])
    return im


@lru_cache(None)
def receipt(small=False):
    """The goldsmith's paper receipt: cream paper, ink lines, 'RECEIPT / 10 GOLD' and a gold seal."""
    w, h = (14, 10) if small else (66, 34)
    im = A._vol_sprite(w, h, lambda v: v.box(0, 0, w - 1, h - 1, PAPER, roundx=0.3, roundy=0.2))
    d = ImageDraw.Draw(im)
    if small:
        for y in (3, 5, 7):
            d.line([(3, y), (w - 4, y)], fill=PAPER[1])
        d.point((w - 3, h - 3), fill=GOLD[2])
        return im
    P.shaded_text(im, 'RECEIPT', w // 2 + 1, 9, INK, outline=None, shadow=None)
    d.line([(6, 15), (w - 7, 15)], fill=PAPER[1])
    P.shaded_text(im, '10 GOLD', w // 2 - 6, 23, IS.INK_RED, outline=None, shadow=None)
    seal = IS.face_coin(4)
    im.alpha_composite(seal, (w - 14, 18))
    for x in range(2, w - 1, 4):                                         # torn bottom edge
        d.point((x, h), fill=(0, 0, 0, 0))
    return im


@lru_cache(None)
def big_gold_bar():
    def b(v):
        v.box(0, 7, 39, 21, GOLD, roundx=0.6, roundy=0.5)
        v.box(5, 0, 34, 7, GOLD, roundx=0.7, roundy=0.6)
    im = A._vol_sprite(40, 22, b)
    return P.paint(im, [(x, 1, GOLD[4]) for x in range(8, 30)] + [(x, 9, GOLD[4]) for x in range(3, 14)])


@lru_cache(None)
def apple():
    def b(v):
        v.ellipse(5, 6, 4.6, 4.2, APPLE)
    im = A._vol_sprite(10, 10, b)
    return P.paint(im, [(5, 0, P.WOOD[1]), (5, 1, P.WOOD[1]), (6, 0, (96, 168, 72)), (7, 0, (96, 168, 72))])


@lru_cache(None)
def btc_coin():
    r = 9
    s = 2 * r + 1
    v = P.Volume(s, s)
    v.ellipse(s / 2, s / 2, r, r, ORANGE)
    im = v.finish()
    d = ImageDraw.Draw(im)
    c = s // 2 + 1
    d.ellipse([c - r + 3, c - r + 3, c + r - 3, c + r - 3], outline=ORANGE[1])
    P.shaded_text(im, 'B', c, c, [(255, 250, 230)] * 5, outline=ORANGE[0], shadow=None)
    d.line([(c - 1, c - 6), (c - 1, c - 5)], fill=(255, 250, 230)); d.line([(c + 1, c - 6), (c + 1, c - 5)], fill=(255, 250, 230))
    d.line([(c - 1, c + 5), (c - 1, c + 6)], fill=(255, 250, 230)); d.line([(c + 1, c + 5), (c + 1, c + 6)], fill=(255, 250, 230))
    return im


@lru_cache(None)
def grocery_cart():
    """The shop cart heaped with bread, milk, chips and apples (lemons would read as gold here)."""
    base = A.cart(0)
    im = Image.new('RGBA', (base.width, base.height + 10), (0, 0, 0, 0))
    for g, x, y in ((IS.snack_bag(0), 4, 0), (IS.milk(), 15, 0), (IS.loaf(), 2, 9), (apple(), 22, 7), (apple(), 16, 10)):
        im.alpha_composite(g, (x, y))
    im.alpha_composite(base, (0, 10))
    return im


@lru_cache(None)
def envelope():
    w, h = 26, 17
    im = A._vol_sprite(w, h, lambda v: v.box(0, 0, w - 1, h - 1, P.CLOTH, roundx=0.4, roundy=0.3))
    d = ImageDraw.Draw(im)
    d.line([(1, 1), (w // 2, h // 2)], fill=P.CLOTH[1]); d.line([(w, 1), (w // 2 + 1, h // 2)], fill=P.CLOTH[1])
    P.shaded_text(im, 'TAX', w // 2 + 1, h - 5, IS.INK_RED, outline=None, shadow=None)
    return im


@lru_cache(None)
def cushion():
    return A._vol_sprite(50, 14, lambda v: (v.ellipse(25, 8, 24.5, 6, VELVET),))


# ---------------------------------------------------------------- 1. rant: Sprout close-up
def s_rant(img, t):
    img.paste(IS.hook_bg())
    IS.spotlight(img, 90, 0, FEET, 30, 40)
    q = ease_out(prog(t, 0.25, 0.7))                                     # the bill flutters down beside Sprout
    bx, by = 120 + int(3 * math.sin(t * 4)), int(lerp(100, 168, q)) + int(2 * math.sin(t * 6))
    bl = crinkle(A.bill(), 1.2 if q < 1 else 0, t)
    blit(img, bl, bx, by, anchor='mm')
    if t < TL.WAVE_END:
        host(img, t, 'happy', 'wave', x=84)
    else:
        host(img, t, 'angry', 'point', x=84, signs=True)


# ---------------------------------------------------------------- 2. macro: it's just paper
@lru_cache(None)
def desk_bg():
    """A wooden desk seen from above under a warm lamp."""
    a = np.zeros((H, W, 3), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    for y in range(H):
        a[y] = P.WOOD[2]
    for k in range(26):                                                  # long planks + grain
        y = int(hash01(k, 3) * H)
        a[y, :] = P.WOOD[1]
        a[min(H - 1, y + 1), :] = P.WOOD[3]
    for i in range(120):
        x, y = int(hash01(i, 5) * W), int(hash01(i, 6) * H)
        a[y, x:x + 8] = P.WOOD[1]
    for x in range(0, W, 45):
        a[:, x] = P.WOOD[0]
    lamp = np.clip(1 - np.hypot(xx - 80, yy - 90) / 150, 0, 1)[..., None]
    a = (a * (0.55 + 0.6 * lamp) + np.array((255, 220, 150)) * lamp * 0.12).clip(0, 255).astype(np.uint8)
    return Image.fromarray(a)


def s_macro(img, t):
    img.paste(desk_bg())
    bill = big_bill(150, 68)
    amp = 3.5 * max(0.0, 1 - (t - TL.PAPER) / 0.9) if t >= TL.PAPER else 0
    bl = crinkle(bill, amp, t)
    rise = int(lerp(14, 0, ease_out(prog(t, 2.5, 2.9))))
    P.local_shadow(img, 92, 140 + rise, 150, 6, 0.5)
    img.paste(bl, (90 - bl.width // 2, 104 - bl.height // 2 + rise), bl)
    if t >= TL.COST:                                                      # the print-cost tag pops in under it
        q = back_out(prog(t, TL.COST, TL.COST + 0.25))
        y = int(lerp(196, 160, q))
        plate(img, 46, y - 14, 134, y + 16)
        P.shaded_text(img, 'PRINT COST', 90, y - 6, INK, outline=None, shadow=None)
        P.shaded_text(img, '$0.09', 90, y + 7, INK_RED, scale=2, outline=None, shadow=None)


# ---------------------------------------------------------------- 3. the scale: gold vs paper
PIVOT = (90, 108)
ARM = 46
CHAIN = 34


@lru_cache(None)
def store_dressed():
    """The grocery backdrop with goods on its shelves."""
    img = A.store_bg().copy()
    goods = [IS.loaf, IS.milk, lambda: IS.snack_bag(0), apple]
    for row, sy in enumerate((112, 140, 168)):
        x = 8 + row * 5
        k = row
        while x < W - 8:
            g = goods[k % 4]()
            img.paste(g, (x, sy - g.height), g)
            x += g.width + 3 + int(hash01(k, row) * 4)
            k += 1
    a = np.array(img).astype(np.float32)                                  # push the shelves back a little
    a[60:186] = a[60:186] * 0.8 + np.array((60, 50, 90)) * 0.2
    return Image.fromarray(a.astype(np.uint8))


def scale_tilt(t):
    wob = 3 * math.sin((t - TL.BILL_LAND) * 18) * max(0.0, 1 - (t - TL.BILL_LAND) / 0.6) if t >= TL.BILL_LAND else 0
    return 13 + wob


def pan(img, cx, top):
    """A shallow brass pan hanging from three chains."""
    v = P.Volume(40, 9)
    v.ellipse(20, 1, 19, 7.5, IS.BRASS, clip=lambda x, y: y > 1)
    im = v.finish()
    img.paste(im, (int(cx - 20), int(top - 1)), im)
    d = ImageDraw.Draw(img)
    d.line([(cx - 18, top), (cx + 18, top)], fill=IS.BRASS[4])


def s_scale(img, t):
    img.paste(store_dressed())
    tilt = scale_tilt(t)
    px, py = PIVOT
    lx, ly = px - ARM, py + tilt
    rx, ry = px + ARM, py - tilt
    P.local_shadow(img, px, FEET - 1, 44, 4)
    base = A._vol_sprite(40, 70, lambda v: (v.box(17, 0, 22, 62, IS.BRASS, roundx=0.95, roundy=0.05),
                                             v.box(2, 62, 37, 69, IS.BRASS, roundx=0.7, roundy=0.6)))
    img.paste(base, (px - 20, FEET - 70), base)
    v = P.Volume(W, 50)
    v.capsule((lx, ly - py + 25), (rx, ry - py + 25), 2.6, IS.BRASS)
    v.ellipse(px, 25, 5, 5, GOLD)
    beam = v.finish()
    img.paste(beam, (0, py - 25), beam)
    d = ImageDraw.Draw(img)
    for ex, ey in ((lx, ly), (rx, ry)):                                   # chains down to the pans
        for dx in (-17, 17):                                               # two solid chains per pan, beam end to rim
            d.line([(ex, ey), (ex + dx, ey + CHAIN)], fill=STEEL[0], width=2)
            for k in range(0, CHAIN, 3):                                   # chain links catch the light
                d.point((ex + dx * k / CHAIN, ey + k), fill=STEEL[3])
        d.ellipse([ex - 2, ey - 2, ex + 2, ey + 2], fill=IS.BRASS[3], outline=P.OUTLINE)
    pan(img, lx, ly + CHAIN)
    pan(img, rx, ry + CHAIN)
    if t >= TL.BILL_LAND - 0.5:                                           # the bill flutters onto the right pan
        q = ease_out(prog(t, TL.BILL_LAND - 0.5, TL.BILL_LAND))
        bl = crinkle(A.bill(), 1 if q < 1 else 0, t)
        blit(img, bl, rx + int(6 * math.sin(t * 5) * (1 - q)), int(lerp(30, ry + CHAIN, q)))
    if t >= TL.CART:                                                      # a full cart rolls in under the bill
        q = ease_out(prog(t, TL.CART, TL.CART + 0.5))
        blit(img, grocery_cart(), int(lerp(210, 146, q)), FEET, ground=True)
        if q >= 1:
            sparkles(img, t, [(150, FEET - 30), (164, FEET - 24)])
    if t >= TL.APPLE:                                                     # Sprout's whole gold gets one apple
        q = back_out(prog(t, TL.APPLE, TL.APPLE + 0.25))
        blit(img, apple(), 20, FEET - int((1 - q) * 12), ground=True)
    mood, pose = ('angry', 'point') if t < TL.CART else ('shock', 'stand') if t < TL.APPLE else ('sad', 'stand')
    host(img, t, mood, pose, x=lx, y=int(ly + CHAIN + 3), signs=True, ground=False)


# ---------------------------------------------------------------- 4. old town: money was gold
def lane(img, t):
    """Sky, drifting clouds, then the houses and cobbles in front of them."""
    img.paste(lane_sky())
    P.clouds(img, t)
    f = lane_front()
    img.paste(f, (0, 0), f)


@lru_cache(None)
def lane_sky():
    return Image.fromarray(IS.sky_array(H))


@lru_cache(None)
def lane_front():
    full = np.array(lane_bg())
    sky = np.zeros_like(full)
    sky[:186] = IS.sky_array(186)
    a = np.dstack([full, np.where((full != sky).any(-1), 255, 0).astype(np.uint8)])
    a[186:, :, 3] = 255
    return Image.fromarray(a, 'RGBA')


def carrier(img, t, i, x, face='happy', sweat=False, big=False, bob=True):
    step = int(t * 5) % 2
    p = townsperson(i, 'hold', face, step, sweat)
    y = FEET - 4 + (step if bob else 0)
    blit(img, p, x, y, ground=True)
    sk = gold_sack(big)                                                   # hugged in both arms, in front of the belly
    img.paste(sk, (int(x - sk.width // 2), int(y - p.height * 0.36 - sk.height // 2)), sk)


def s_oldtown(img, t):
    lane(img, t)
    for k, (i, x0, sp) in enumerate(((3, -30, 26), (8, 60, 18), (12, 130, 22))):
        x = x0 + sp * (t - 9.2)
        carrier(img, t, i, x, 'grin' if k != 1 else 'happy')
        if t >= TL.GOLD_WAS + k * 0.15:
            sparkles(img, t + k, [(x + 4, FEET - 66)])


# ---------------------------------------------------------------- 5. like me: Sprout close-up, proud
def s_likeme(img, t):
    lane(img, t)
    host(img, t, 'happy', 'proud', x=86, signs=False)
    sparkles(img, t, [(66, 168), (108, 160), (100, 184)])


# ---------------------------------------------------------------- 6. heavy: a man staggers to the goldsmith
@lru_cache(None)
def lane_bg():
    """A cobbled lane: plaster houses close up and the goldsmith's shop on the right."""
    a = np.zeros((H, W, 3), np.uint8)
    a[:186] = IS.sky_array(186)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for x0, x1, top, col in ((-4, 40, 70, (226, 196, 160)), (40, 98, 54, (196, 176, 210)), (98, 180, 60, (230, 214, 176))):
        r = P.ramp(col)
        d.rectangle([x0, top, x1, 186], fill=r[2], outline=P.OUTLINE)
        d.line([(x0 + 1, top + 1), (x1 - 1, top + 1)], fill=r[4])
        d.line([(x1 - 1, top + 1), (x1 - 1, 185)], fill=r[1])
        d.polygon([(x0 - 4, top), ((x0 + x1) // 2, top - 22), (x1 + 4, top)], fill=IS.BRICK[2], outline=P.OUTLINE)
        d.line([(x0 + 2, top - 1), ((x0 + x1) // 2, top - 20)], fill=IS.BRICK[4])
        for wx in range(x0 + 8, x1 - 10, 18):                               # upstairs windows with shutters
            d.rectangle([wx, top + 12, wx + 9, top + 26], fill=P.GLASS[1], outline=P.OUTLINE)
            d.line([(wx + 1, top + 13), (wx + 8, top + 13)], fill=P.GLASS[3])
    # the goldsmith's shopfront
    d.rectangle([108, 120, 134, 186], fill=P.WOOD[1], outline=P.OUTLINE)               # door
    d.line([(109, 121), (109, 185)], fill=P.WOOD[3])
    d.point((130, 154), fill=GOLD[4])
    d.rectangle([140, 118, 174, 150], fill=P.GLASS[1], outline=P.OUTLINE)              # window with gold inside
    for k in range(3):
        gb = IS.gold_bar()
        img.paste(gb, (143 + k * 10, 138 - (k % 2) * 4), gb)
    d.line([(141, 119), (173, 119)], fill=P.GLASS[3])
    plate(img, 104, 92, 176, 108)
    P.shaded_text(img, 'GOLDSMITH', 141, 100, INK_RED, outline=None, shadow=None)
    a = np.array(img)
    yy = np.arange(H)[:, None]
    a[186:] = STONE[2]
    for y in range(186, H, 6):                                           # cobbles
        off = 0 if (y // 6) % 2 else 5
        a[y, :] = STONE[1]
        for x in range(off, W, 10):
            a[y:y + 6, x] = STONE[1]
            a[y + 1, x + 1:x + 9] = STONE[3]
    a[186] = STONE[0]
    return Image.fromarray(a)


def s_heavy(img, t):
    lane(img, t)
    if t >= TL.GOLDSMITH:                                                 # the sign glints when it's named
        sparkles(img, t, [(108, 94), (174, 106)])
    x = lerp(-8, 96, ease_io(prog(t, 12.6, 15.25)))
    buckle = TL.HEAVY <= t < TL.HEAVY + 0.6
    step = int(t * 4) % 2
    p = townsperson(5, 'hold', 'o' if buckle else 'sad', step, sweat=True)
    y = FEET - 4 + (3 if buckle else step)
    blit(img, p, x, y, ground=True)
    sk = gold_sack(True)                                                  # the heavy sack hugged in front, sagging low
    img.paste(sk, (int(x - sk.width // 2 + 2), int(y - p.height * 0.3 - sk.height // 2)), sk)
    if buckle:                                                            # a coin bounces out of the sack
        q = prog(t, TL.HEAVY, TL.HEAVY + 0.6)
        blit(img, IS.face_coin(3), x + 14 + q * 16, y - p.height * 0.55 - 14 * math.sin(math.pi * q) + q * 30, anchor='mm')


# ---------------------------------------------------------------- 7. counter close-up: gold in, receipt out
COUNTER_TOP = 150


@lru_cache(None)
def shop_bg():
    a = IS.wall_bg((128, 92, 70), (90, 62, 56), COUNTER_TOP)
    img = Image.fromarray(a)
    vd = IS.vault_door()
    img.paste(vd, (150 - vd.width // 2, 92 - vd.height // 2), vd)
    d = ImageDraw.Draw(img)
    for sy in (58, 96):                                                   # shelves of gold on the left wall
        d.rectangle([4, sy, 86, sy + 4], fill=P.WOOD[3], outline=P.OUTLINE)
        d.line([(5, sy + 1), (85, sy + 1)], fill=P.WOOD[4])
        for k in range(5):
            gb = IS.gold_bar()
            img.paste(gb, (8 + k * 15, sy - gb.height + 1), gb)
    return img


def counter_front(img):
    d = ImageDraw.Draw(img)
    d.rectangle([-1, COUNTER_TOP, W, COUNTER_TOP + 6], fill=P.WOOD[4], outline=P.OUTLINE)
    d.rectangle([-1, COUNTER_TOP + 7, W, H], fill=P.WOOD[2], outline=P.OUTLINE)
    d.line([(0, COUNTER_TOP + 1), (W, COUNTER_TOP + 1)], fill=(255, 226, 170))
    for x in range(20, W, 46):
        d.rectangle([x, COUNTER_TOP + 14, x + 34, COUNTER_TOP + 50], outline=P.WOOD[1])
        d.line([(x + 1, COUNTER_TOP + 15), (x + 33, COUNTER_TOP + 15)], fill=P.WOOD[3])


def s_counter(img, t):
    img.paste(shop_bg())
    smith = A.person('s', 'k', 'w', pose='hold' if t < TL.RECEIPT[0] else 'point', face='grin', mustache=True).hi
    blit(img, smith, 112, COUNTER_TOP + 8)
    counter_front(img)
    sk = gold_sack(True)
    if t < 15.75:                                                         # the sack slides in and is taken
        x = lerp(-20, 56, ease_out(prog(t, 15.3, 15.5)))
        img.paste(sk, (int(x - sk.width // 2), COUNTER_TOP - sk.height + 2), sk)
    elif t < 16.0:
        q = prog(t, 15.75, 16.0)
        x = lerp(56, 112, ease_io(q))
        img.paste(sk, (int(x - sk.width // 2), int(COUNTER_TOP - sk.height + 2 - 6 * math.sin(math.pi * q))), sk)
    if t >= TL.RECEIPT[0]:                                                # the receipt slides across to us
        q = ease_out(prog(t, TL.RECEIPT[0], TL.RECEIPT[1]))
        rc = receipt()
        x, y = lerp(108, 60, q), lerp(COUNTER_TOP - 10, COUNTER_TOP + 8, q)
        img.paste(rc, (int(x - rc.width // 2), int(y - rc.height // 2)), rc)
        if q >= 1:
            sparkles(img, t, [(x + 26, y - 18)])


# ---------------------------------------------------------------- 8. trade: the receipt becomes money
TRADERS = [(2, 22), (9, 64), (14, 122), (6, 160)]            # (crowd look, x)
SWAPS = [IS.loaf, apple, lambda: IS.face_coin(4)]


def s_trade(img, t):
    lane(img, t)
    hold_y = FEET - 30
    for k, (i, x) in enumerate(TRADERS):
        busy = any(TL.TRADES[j] - 0.1 <= t < TL.TRADES[j] + 0.4 for j in (k - 1, k) if 0 <= j < 3)
        p = townsperson(i, 'hold' if busy else 'idle', 'grin' if busy else 'happy')
        blit(img, p, x, FEET - 4, flip=k % 2 == 1, ground=True)
    small = receipt(True)
    if t < TL.PAPER_MONEY:                                                # the receipt hops along the line
        k = sum(1 for s in TL.TRADES if t >= s + 0.35)
        moving = [j for j, s in enumerate(TL.TRADES) if s <= t < s + 0.35]
        if moving:
            j = moving[0]
            a, b = TRADERS[j][1], TRADERS[j + 1][1]
            fly(img, small, t, TL.TRADES[j], 0.35, (a + 8, hold_y), (b - 8, hold_y), arc=16)
            item = SWAPS[j]()                                              # and goods go the other way, lower
            fly(img, item, t, TL.TRADES[j], 0.35, (b - 8, hold_y + 8), (a + 8, hold_y + 8), arc=-10)
        else:
            blit(img, small, TRADERS[min(k, 3)][1] + (8 if k < 3 else -8), hold_y, anchor='mm')
    else:                                                                 # "That's paper money!"
        q = ease_out(prog(t, TL.PAPER_MONEY, TL.PAPER_MONEY + 0.35))
        x, y = lerp(152, 90, q), lerp(hold_y, 96, q) - 20 * math.sin(math.pi * q)
        if q < 1:
            blit(img, small, x, y, anchor='mm')
        else:
            bb = big_bill(48, 22)
            pq = back_out(prog(t, TL.PAPER_MONEY + 0.35, TL.PAPER_MONEY + 0.6))
            img.paste(bb, (90 - bb.width // 2, int(lerp(100, 88, pq)) - bb.height // 2), bb)
            sparkles(img, t, [(62, 82), (118, 96), (90, 70)])
        rise = back_out(prog(t, TL.PAPER_MONEY, TL.PAPER_MONEY + 0.3))
        host(img, t, 'happy', 'cheer', x=92, y=int(lerp(FEET + 44, FEET, rise)))


# ---------------------------------------------------------------- 9 + 11. the cross-section: bill above, gold below
STREET = 70
HOLDER_X = 74
BILL_AT = (92, 40)
CHAMBER = (24, 128, 156, 196)
HATCH_X = 90


@lru_cache(None)
def xsec_bg():
    a = np.zeros((H, W, 3), np.uint8)
    a[:STREET] = P.sun_glow(P.pixel_sky(STREET), 20, 18)
    yy, xx = np.mgrid[0:H, 0:W]
    depth = np.clip((yy - STREET) / (H - STREET), 0, 1)
    for k, y0 in enumerate(range(STREET + 6, H, 40)):                        # soil strata, darker with depth
        band = (yy >= y0) & (yy < y0 + 40)
        a[band] = P.mix(SOIL[3 - min(k, 2)], (40, 26, 44), min(0.6, k * 0.12))
    a[STREET + 6:STREET + 8] = SOIL[1]
    img = Image.fromarray(a)
    a = A.grass(np.array(img), STREET - 2, 77)[:STREET + 6]
    img.paste(Image.fromarray(np.ascontiguousarray(a)), (0, 0))
    d = ImageDraw.Draw(img)
    for i in range(36):                                                   # pebbles and rocks
        x, y = int(hash01(i, 81) * W), STREET + 12 + int(hash01(i, 82) * (H - STREET - 12))
        if CHAMBER[0] - 6 < x < CHAMBER[2] + 6 and CHAMBER[1] - 6 < y < CHAMBER[3] + 6:
            continue
        r = 1 + int(hash01(i, 83) * 3)
        d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=SOIL[4] if i % 3 else STONE[2], outline=SOIL[0])
    x0, y0, x1, y1 = CHAMBER                                              # the steel vault chamber
    d.rectangle([x0 - 4, y0 - 4, x1 + 4, y1 + 4], fill=STEEL[1], outline=P.OUTLINE)
    d.rectangle([x0, y0, x1, y1], fill=(44, 46, 84))
    for y in range(y0 + 10, y1, 12):
        d.line([(x0 + 1, y), (x1 - 1, y)], fill=(54, 58, 100))
    d.line([(x0 - 3, y0 - 3), (x1 + 3, y0 - 3)], fill=STEEL[4])
    for bx in range(x0 - 2, x1 + 4, 10):                                  # rivets
        d.point((bx, y0 - 2), fill=STEEL[4]); d.point((bx, y1 + 2), fill=STEEL[3])
    gb = IS.gold_bar()
    for row, n in enumerate((7, 6, 5, 3)):                                # the pile of gold bars
        for k in range(n):
            x = (x0 + x1) // 2 - n * 8 + k * 16 + (row % 2) * 0
            img.paste(gb, (x, y1 - (row + 1) * 9 + 1), gb)
    return img


def holder(img, t, face='happy'):
    p = A.person('s', 'H', 'g', 'N', pose='hold', face=face).hi
    blit(img, p, HOLDER_X, STREET + 1, ground=True)
    bl = A.bill()
    blit(img, crinkle(bl, 0.8, t), BILL_AT[0], BILL_AT[1], anchor='mm')


def gold_line(img, t, y0, y1, flow=True):
    """A dotted line of light from the bill down to the gold: the claim each bill carried."""
    d = ImageDraw.Draw(img)
    off = (t * 24) % 6 if flow else 0
    y = y0 + off
    while y < y1:
        d.rectangle([HATCH_X - 1, y, HATCH_X, y + 2], fill=GOLD[4])
        d.point((HATCH_X + 1, y + 1), fill=GOLD[1])
        y += 6


def hatch(img, closed_q):
    x0, y0 = HATCH_X - 9, CHAMBER[1] - 5
    d = ImageDraw.Draw(img)
    if closed_q <= 0:
        d.rectangle([x0 + 3, y0, x0 + 15, y0 + 5], fill=(30, 30, 60))
        return
    w = int(18 * closed_q)
    d.rectangle([x0, y0 - 1, x0 + w, y0 + 6], fill=STEEL[3], outline=P.OUTLINE)
    d.line([(x0 + 1, y0), (x0 + w - 1, y0)], fill=STEEL[4])


def s_vault(img, t):
    img.paste(xsec_bg())
    P.clouds(img, t)
    holder(img, t)
    gold_line(img, t, BILL_AT[1] + 8, CHAMBER[1] - 4)
    hatch(img, 0)
    if t >= TL.REAL_GOLD:
        x0, y0, x1, y1 = CHAMBER
        sparkles(img, t, [(x0 + 30, y1 - 30), (x1 - 34, y1 - 22), ((x0 + x1) // 2, y1 - 38)])


def s_snip(img, t):
    img.paste(xsec_bg())
    P.clouds(img, t)
    cut = t >= TL.SNIP
    holder(img, t, 'o' if cut else 'happy')
    mid = 98
    if not cut:
        gold_line(img, t, BILL_AT[1] + 8, CHAMBER[1] - 4)
    else:                                                                 # the two ends spring apart and fade
        q = ease_out(prog(t, TL.SNIP, TL.SNIP + 0.45))
        gold_line(img, t, BILL_AT[1] + 8, lerp(mid, BILL_AT[1] + 10, q), flow=False)
        if t < TL.SLAM:
            gold_line(img, t, lerp(mid + 6, CHAMBER[1] - 6, q), CHAMBER[1] - 4, flow=False)
    if TL.SNIP - 0.6 <= t < TL.SNIP + 0.35:                               # the shears come in, snip, leave
        q = ease_out(prog(t, TL.SNIP - 0.6, TL.SNIP - 0.25))
        open_q = 1 - clamp(prog(t, TL.SNIP - 0.15, TL.SNIP))
        sh = IS.shears(open_q)
        x = lerp(200, HATCH_X, q) if t < TL.SNIP + 0.1 else lerp(HATCH_X, 210, prog(t, TL.SNIP + 0.1, TL.SNIP + 0.35))
        img.paste(sh, (int(x - 17), mid - 22), sh)
    hatch(img, clamp(prog(t, TL.SLAM - 0.12, TL.SLAM)))
    if t >= TL.SLAM:                                                      # dust puffs off the slammed hatch
        q = prog(t, TL.SLAM, TL.SLAM + 0.5)
        if q < 1:
            d = ImageDraw.Draw(img)
            for s in (-1, 1):
                d.ellipse([HATCH_X + s * (8 + q * 14) - 2, CHAMBER[1] - 9 - q * 4, HATCH_X + s * (8 + q * 14) + 2,
                           CHAMBER[1] - 5 - q * 4], fill=SOIL[4])


# ---------------------------------------------------------------- 10. calendar close-up: 1971
@lru_cache(None)
def wallpaper_bg():
    a = IS.wall_bg((214, 200, 170), (176, 160, 140), H)
    for x in range(0, W, 14):                                             # stripes
        a[:, x:x + 5] = (a[:, x:x + 5] * 0.93).astype(np.uint8)
    return Image.fromarray(a)


@lru_cache(None)
def calendar_page(year, final=False, circled=False):
    w, h = 112, 112
    im = A._vol_sprite(w, h, lambda v: (v.box(0, 14, w - 1, h - 1, P.CLOTH, roundx=0.3, roundy=0.2),
                                        v.box(0, 0, w - 1, 20, RED, roundx=0.4, roundy=0.6)))
    d = ImageDraw.Draw(im)
    for x in (24, w - 25):
        d.rectangle([x, 0, x + 3, 6], fill=STEEL[3], outline=P.OUTLINE)
    P.shaded_text(im, 'AUG' if final else 'JAN', w // 2 + 1, 12, P.CLOTH, outline=P.OUTLINE, shadow=None)
    P.shaded_text(im, str(year), w // 2 + 1, 50, INK_RED if final else INK, scale=4, outline=None, shadow=None)
    for r in range(4):                                                    # little day grid
        for c in range(7):
            x, y = 14 + c * 13, 74 + r * 8
            d.rectangle([x, y, x + 9, y + 5], fill=P.CLOTH[2], outline=P.CLOTH[1])
    if circled:                                                           # Aug 15 circled
        d.ellipse([14 + 3 * 13 - 3, 74 + 2 * 8 - 3, 14 + 3 * 13 + 12, 74 + 2 * 8 + 8], outline=RED[2], width=2)
    return im


def s_calendar(img, t):
    """The calendar already reads 1971; on "1971" Aug 15 gets circled and the page gives a little bump."""
    img.paste(wallpaper_bg())
    cx, cy = 90, 100
    hit = t >= TL.YEAR_1971
    bump = int(4 * math.sin(math.pi * clamp(prog(t, TL.YEAR_1971, TL.YEAR_1971 + 0.25))))
    P.local_shadow(img, cx + 4, cy + 58, 110, 4, 0.5)
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 2, cy - 64, cx + 2, cy - 60], fill=STEEL[3], outline=P.OUTLINE)      # the nail
    cur = calendar_page(1971, True, hit)
    img.paste(cur, (cx - cur.width // 2, cy - cur.height // 2 - bump), cur)
    if hit:
        sparkles(img, t, [(cx - 50, cy - 30), (cx + 52, cy + 10), (cx - 14, cy + 18)])


# ---------------------------------------------------------------- 12. the gold window shuts
WIN = (30, 60, 150, 150)


@lru_cache(None)
def window_bg():
    a = IS.wall_bg((180, 164, 146), (130, 118, 110), H)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for y in range(0, H, 12):                                             # stone blocks
        off = 0 if (y // 12) % 2 else 15
        d.line([(0, y), (W, y)], fill=STONE[1])
        for x in range(off, W, 30):
            d.line([(x, y), (x, y + 11)], fill=STONE[1])
    x0, y0, x1, y1 = WIN
    d.rectangle([x0 - 5, y0 - 5, x1 + 5, y1 + 4], fill=MARBLE[2], outline=P.OUTLINE)
    d.line([(x0 - 4, y0 - 4), (x1 + 4, y0 - 4)], fill=MARBLE[4])
    d.rectangle([x0, y0, x1, y1], fill=(46, 40, 70))
    for k in range(4):                                                    # gold on the shelf inside
        gb = IS.gold_bar()
        img.paste(gb, (x0 + 18 + k * 22, y1 - 30), gb)
    d.rectangle([x0 + 8, y1 - 21, x1 - 8, y1 - 18], fill=P.WOOD[2], outline=P.OUTLINE)
    for x in range(x0 + 6, x1, 12):                                       # brass bars
        d.line([(x, y0), (x, y1 - 40)], fill=IS.BRASS[2], width=2)
        d.line([(x, y0), (x, y1 - 40)], fill=IS.BRASS[4])
    d.rectangle([x0 - 10, y1 + 2, x1 + 10, y1 + 12], fill=MARBLE[3], outline=P.OUTLINE)        # the ledge
    d.line([(x0 - 9, y1 + 3), (x1 + 9, y1 + 3)], fill=MARBLE[4])
    plate(img, 44, 30, 136, 46)
    P.shaded_text(img, 'GOLD WINDOW', 90, 38, INK, outline=None, shadow=None)
    return img


def s_window(img, t):
    img.paste(window_bg())
    x0, y0, x1, y1 = WIN
    drop = ease_in_out_bounce(prog(t, TL.SHUTTER - 0.18, TL.SHUTTER + 0.2))
    if t >= TL.SHUTTER - 0.18:                                             # the steel shutter crashes down
        sh_y = int(lerp(y0, y1, drop))
        d = ImageDraw.Draw(img)
        d.rectangle([x0, y0, x1, sh_y], fill=STEEL[2], outline=P.OUTLINE)
        for y in range(y0 + 3, sh_y, 5):
            d.line([(x0 + 1, y), (x1 - 1, y)], fill=STEEL[1])
            d.line([(x0 + 1, y + 1), (x1 - 1, y + 1)], fill=STEEL[3])
        if drop >= 1:                                                     # the CLOSED sign swings on its hook
            sw = int(3 * math.sin((t - TL.SHUTTER) * 9) * max(0.0, 1 - (t - TL.SHUTTER) / 1.2))
            d.line([(90, y0 + 18), (66 + sw, y0 + 32)], fill=P.OUTLINE); d.line([(90, y0 + 18), (114 + sw, y0 + 32)], fill=P.OUTLINE)
            plate(img, 60 + sw, y0 + 32, 120 + sw, y0 + 50)
            P.shaded_text(img, 'CLOSED', 90 + sw, y0 + 41, INK_RED, outline=None, shadow=None)
    # the arm and the dollar stay in front of the shutter: it slams shut in their face
    reach = ease_out(prog(t, 27.6, 28.3)) - ease_io(prog(t, TL.SHUTTER + 0.2, TL.SHUTTER + 0.7))
    hx, hy = lerp(-10, 72, reach), y1 + 4                                  # an arm slides a dollar onto the ledge
    if hx > -6:
        v = P.Volume(W, 80)                                               # local y 40 = the ledge
        v.capsule((-34, 80), (hx - 24, 50), 11, P.SHIRT)                     # sleeve, up from below the frame
        v.ellipse(hx - 23, 49, 7, 9, P.CLOTH)                                 # cuff
        v.capsule((hx - 20, 47), (hx - 2, 40), 5.5, P.SKIN)                  # forearm
        v.ellipse(hx + 3, 38, 7, 5, P.SKIN)                                   # hand, fingers on the bill
        v.ellipse(hx + 1, 33, 2.4, 3, P.SKIN)                                 # thumb
        arm = v.finish(casters=(P.SHIRT,))
        img.paste(arm, (0, int(hy - 40)), arm)
        blit(img, A.bill(), hx + 12, hy - 1)


def ease_in_out_bounce(p):
    p = clamp(p)
    if p < 0.6:
        return (p / 0.6) ** 2
    q = (p - 0.6) / 0.4
    return 1 - 0.08 * math.sin(math.pi * q) * (1 - q)


# ---------------------------------------------------------------- 13. ask: "So what backs it now?"
def s_ask(img, t):
    img.paste(IS.hook_bg())
    IS.spotlight(img, 90, 0, FEET, 30, 40)
    host(img, t, 'think', 'stand', x=84, signs=True)
    bl = crinkle(A.bill(), 0.8, t)
    blit(img, bl, 118, 166 + int(2 * math.sin(t * 4)), anchor='mm')
    if t >= TL.BACKS:
        q = back_out(prog(t, TL.BACKS, TL.BACKS + 0.25))
        P.shaded_text(img, '?', 118, int(lerp(156, 148, q)), P.LEMON, scale=2)


# ---------------------------------------------------------------- 14. trust: everyone holds it up
@lru_cache(None)
def glow_bg():
    a = np.zeros((H, W, 3), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    for y in range(H):
        a[y] = P.mix((40, 46, 100), (22, 20, 56), y / H)
    ang = np.arctan2(yy - 110, xx - 90)
    rays = (np.sin(ang * 9) > 0.6) & (yy < 190)
    a[rays] = (a[rays] * 0.85 + np.array((80, 80, 150)) * 0.15).astype(np.uint8)
    a[172:] = (34, 30, 70)
    a[172] = (70, 70, 130)
    return Image.fromarray(a)


CROWD = [(1, 30, 0), (4, 74, 0), (7, 112, 0), (10, 152, 0),            # (look, x, back row?) first four
         (13, 12, 1), (15, 52, 1), (17, 92, 1), (19, 132, 1), (21, 170, 1)]


def s_trust(img, t):
    img.paste(glow_bg())
    glow = 0.4 + 0.6 * clamp(prog(t, TL.TRUST, TL.TRUST + 0.5))
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).ellipse([20, 50, 160, 180], fill=int(70 * glow))
    img.paste((255, 226, 150), (0, 0), m)
    by = 132 + int(1 * math.sin(t * 2.4))                                 # the bill rests on the raised hands
    for back in (1, 0):                                                   # the back row, then the front row
        for k, (i, x, row) in enumerate(CROWD):
            if row != back:
                continue
            t0 = 31.2 if k < 4 else TL.EVERYONE + (k - 4) * 0.12
            if t < t0:
                continue
            q = back_out(prog(t, t0, t0 + 0.3))
            p = townsperson(i, 'cheer', 'grin', 0)
            if back:
                a = np.array(p)
                a[..., :3] = (a[..., :3] * 0.7 + np.array((30, 30, 80)) * 0.3).astype(np.uint8)
                p = Image.fromarray(a, 'RGBA')
            y = (FEET - 14 if back else FEET - 2) + int((1 - q) * 30)
            blit(img, p, x + int(math.sin(t * 3 + k) * 1), y)
    bb = big_bill(72, 34)
    img.paste(bb, (90 - bb.width // 2, by - bb.height // 2), bb)
    if t >= TL.TRUST:
        q = back_out(prog(t, TL.TRUST, TL.TRUST + 0.3))
        y = int(lerp(80, 66, q))
        plate(img, 50, y - 10, 130, y + 10)
        P.shaded_text(img, 'TRUST', 90, y, INK, scale=2, outline=None, shadow=None)
        sparkles(img, t, [(40, 96), (140, 104)])
    if t >= TL.TAXES - 0.5:                                               # the tax envelope sails in from the right
        q = ease_out(prog(t, TL.TAXES - 0.5, TL.TAXES))
        ev = envelope()
        blit(img, ev, lerp(210, 140, q), lerp(150, by + 2, q) - 14 * math.sin(math.pi * q), anchor='mm')


# ---------------------------------------------------------------- 15. the money press
PRESS_SLOT = (128, 112)
PILE_X = 136


PIPE = P.ramp((150, 96, 80), cool=(60, 30, 50))
HAZARD = P.ramp((244, 194, 50))


@lru_cache(None)
def factory_bg():
    """The mint's factory floor: sooty brick, tall gridded windows letting in shafts of light, pipes with a
    red valve wheel, a gauge panel, steel floor plates and a hazard stripe."""
    a = IS.wall_bg((112, 76, 74), (66, 46, 60), FEET)
    for y in range(4, FEET, 6):                                           # brick courses
        off = 0 if (y // 6) % 2 else 6
        a[y] = (a[y] * 0.8).astype(np.uint8)
        for x in range(off, W, 12):
            a[y:y + 6, x] = (a[y:y + 6, x] * 0.84).astype(np.uint8)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for x0 in (6, 66, 126):                                               # tall factory windows
        x1, y0, y1 = x0 + 48, 10, 66
        d.rectangle([x0 - 2, y0 - 2, x1 + 2, y1 + 3], fill=STONE[2], outline=P.OUTLINE)
        sky = P.pixel_sky(y1 - y0 + 1)
        img.paste(Image.fromarray(np.ascontiguousarray(sky[:, :x1 - x0 + 1])), (x0, y0))
        for gx in range(x0, x1 + 1, 12):
            d.line([(gx, y0), (gx, y1)], fill=(52, 50, 70))
        for gy in range(y0, y1 + 1, 11):
            d.line([(x0, gy), (x1, gy)], fill=(52, 50, 70))
        d.line([(x0 - 1, y1 + 2), (x1 + 1, y1 + 2)], fill=STONE[4])
    m = Image.new('L', (W, H), 0)                                         # dusty light shafts down to the floor
    md = ImageDraw.Draw(m)
    for x0 in (6, 66, 126):
        md.polygon([(x0, 66), (x0 + 48, 66), (x0 + 18, FEET), (x0 - 30, FEET)], fill=34)
    img.paste((255, 230, 170), (0, 0), m)
    pipes = P.Volume(W, 40)                                               # pipe run along the wall + a riser
    pipes.capsule((-4, 8), (W + 4, 8), 4, PIPE)
    pipes.capsule((168, 8), (168, 39), 4, PIPE)
    pv = pipes.finish()
    img.paste(pv, (0, 70), pv)
    pipe2 = A._vol_sprite(10, FEET - 110, lambda v: v.box(1, 0, 8, FEET - 111, PIPE, roundx=0.95, roundy=0.02))
    img.paste(pipe2, (163, 110), pipe2)
    for fx in (20, 70, 120):                                              # flanges
        d.rectangle([fx, 72, fx + 3, 85], fill=PIPE[3], outline=P.OUTLINE)
    wheel = A._vol_sprite(15, 15, lambda v: v.ellipse(7.5, 7.5, 7, 7, RED, flat=0.5))
    img.paste(wheel, (160, 94), wheel)
    d.line([(167, 96), (167, 107)], fill=RED[1]); d.line([(162, 101), (173, 101)], fill=RED[1])
    panel = A._vol_sprite(26, 34, lambda v: v.box(0, 0, 25, 33, STEEL, roundx=0.5, roundy=0.3))
    img.paste(panel, (140, 120), panel)                                   # gauge panel on the wall
    for gx, gy in ((147, 128), (159, 128)):
        d.ellipse([gx - 4, gy - 4, gx + 4, gy + 4], fill=P.CLOTH[3], outline=P.OUTLINE)
        d.line([(gx, gy), (gx + 2, gy - 3)], fill=RED[1])
    for k in range(3):
        d.rectangle([145 + k * 6, 140, 148 + k * 6, 144], fill=(GREEN[3], RED[3], P.LEMON[3])[k], outline=P.OUTLINE)
    fl = np.array(img)                                                    # steel floor plates
    fl[FEET:] = STEEL[1]
    for y in range(FEET + 8, H, 10):
        fl[y] = STEEL[0]
    for x in range(0, W, 30):
        fl[FEET:, x] = STEEL[0]
    for y in range(FEET + 3, H, 10):
        for x in range(4, W, 6):
            fl[y, x] = STEEL[2]
    for x in range(W):                                                    # hazard stripe along the base of the wall
        for y in range(FEET - 4, FEET):
            fl[y, x] = HAZARD[3] if ((x + y) // 4) % 2 else (40, 34, 50)
    fl[FEET] = P.OUTLINE
    return Image.fromarray(fl)


@lru_cache(None)
def press_bg():
    img = factory_bg().copy()
    body = A._vol_sprite(104, 120, lambda v: (v.box(4, 10, 99, 119, STEEL, roundx=0.6, roundy=0.2),
                                               v.box(0, 0, 103, 14, STEEL, roundx=0.5, roundy=0.6),
                                               v.box(20, 34, 84, 84, P.CLOTH, roundx=0.4, roundy=0.3)))
    img.paste(body, (24, FEET - 120), body)
    plate(img, 40, FEET - 112, 112, FEET - 98)
    P.shaded_text(img, 'MONEY PRESS', 76, FEET - 105, INK, outline=None, shadow=None)
    d = ImageDraw.Draw(img)
    d.rectangle([PRESS_SLOT[0] - 2, PRESS_SLOT[1] - 3, PRESS_SLOT[0] + 2, PRESS_SLOT[1] + 3], fill=(20, 16, 34))
    return img


def s_press(img, t):
    img.paste(press_bg())
    fast = t >= TL.UNTIL
    spin = t * (14 if fast else 4)
    d = ImageDraw.Draw(img)
    cx, cy = 76, FEET - 61                                                # the big flywheel in the window
    d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=STEEL[1], outline=P.OUTLINE)
    for k in range(4):
        a = spin + k * math.pi / 4
        d.line([(cx - 18 * math.cos(a), cy - 18 * math.sin(a)), (cx + 18 * math.cos(a), cy + 18 * math.sin(a))],
               fill=STEEL[3], width=2)
    d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=GOLD[3], outline=P.OUTLINE)
    for i in range(3 if fast else 1):                                     # steam from the stack on top
        ph = (t * (1.6 if fast else 0.8) + i * 0.33) % 1
        r = 3 + ph * 5
        x, y = 40 + i * 4 + ph * 6, FEET - 126 - ph * 30
        d.ellipse([x - r, y - r, x + r, y + r], fill=P.mix((214, 214, 236), (90, 84, 120), ph))
    # bills: one every 0.3 s, then a flood; each later bill a little paler
    times, s = [], 36.5
    while s < 39.3:
        times.append(s)
        s += 0.3 if s < TL.UNTIL else 0.07
    landed = 0
    for n, t0 in enumerate(times):
        if t < t0:
            break
        pale = clamp(prog(t0, TL.UNTIL, 39.2)) * 0.9
        bl = big_bill(21, 10, round(pale * 4) / 4)
        p = (t - t0) / 0.45
        u = hash01(n, 91) * 2 - 1
        lx = PILE_X + u * 30
        ly = FEET - 4 - (1 - u * u) * min(n, 60) * 0.45                  # the mound grows, highest in the middle
        if p < 1:
            x = lerp(PRESS_SLOT[0], lx, ease_out(p))
            y = PRESS_SLOT[1] + (ly - PRESS_SLOT[1]) * p * p - 12 * math.sin(math.pi * p)
            blit(img, bl, x, y, anchor='mm')
        else:
            blit(img, bl, lx, ly, anchor='mm')
            landed += 1


# ---------------------------------------------------------------- 16. the price of gold
PLINTH = (118, 40)                                          # x, height


def money_fmt(v):
    return f'${int(v):,}'


def s_price(img, t):
    img.paste(IS.hook_bg())
    IS.spotlight(img, PLINTH[0], 0, FEET, 26, 50)
    px, ph = PLINTH
    d = ImageDraw.Draw(img)
    P.local_shadow(img, px, FEET - 1, 40, 3)
    d.rectangle([px - 16, FEET - ph, px + 16, FEET - 1], fill=MARBLE[2], outline=P.OUTLINE)
    d.rectangle([px - 19, FEET - ph - 4, px + 19, FEET - ph], fill=MARBLE[3], outline=P.OUTLINE)
    d.line([(px - 15, FEET - ph + 1), (px - 15, FEET - 2)], fill=MARBLE[4])
    gb = big_gold_bar()
    img.paste(gb, (px - gb.width // 2, FEET - ph - 4 - gb.height + 1), gb)
    sparkles(img, t, [(px - 14, FEET - ph - 20), (px + 16, FEET - ph - 10)])
    if t >= TL.P1971:                                                     # the price card above the bar
        today = t >= TL.TODAY
        head = 'TODAY' if today else '1971'
        if today:
            e = clamp(prog(t, TL.COUNT[0], TL.COUNT[1]))
            v = 35 * (3900 / 35) ** (e ** 1.5)
            price = '$3,900+' if e >= 1 else money_fmt(round(v / 5) * 5 if v > 100 else v)
        else:
            price = '$35' if t >= TL.P35 else '$--'
        q = back_out(prog(t, TL.P1971, TL.P1971 + 0.25))
        y = int(lerp(110, 96, q))
        plate(img, px - 46, y - 18, px + 46, y + 18)
        P.shaded_text(img, head, px, y - 9, INK_RED if today else INK, outline=None, shadow=None)
        bump = int(3 * math.sin(math.pi * clamp(prog(t, TL.P35, TL.P35 + 0.2)))) if not today else 0
        P.shaded_text(img, price, px, y + 6 - bump, GOLD if not today else INK_RED, scale=2,
                      outline=P.OUTLINE if not today else None, shadow=None)
        if today and t >= TL.COUNT[1]:
            q2 = back_out(prog(t, TL.COUNT[1], TL.COUNT[1] + 0.25))
            P.shaded_text(img, 'X100+', px, int(lerp(y - 26, y - 32, q2)), RED, scale=2)
    if t < TL.TODAY:
        host(img, t, 'think' if t < TL.P35 else 'happy', 'point' if t >= TL.P35 else 'stand', x=40, signs=t < TL.P35)
    elif t < TL.COUNT[1]:
        host(img, t, 'shock', 'clutch', x=40, signs=True)
    else:
        host(img, t, 'angry', 'point', x=40, signs=True)


# ---------------------------------------------------------------- 17. compare: the gold stayed, the paper changed
@lru_cache(None)
def compare_bg():
    a = np.zeros((H, W, 3), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    warm = np.clip(1 - np.hypot(xx - 45, yy - 130) / 110, 0, 1)[..., None]
    cool = np.clip(1 - np.hypot(xx - 135, yy - 130) / 110, 0, 1)[..., None]
    left = np.array((90, 56, 50)) * (1 - warm) + np.array((214, 150, 70)) * warm
    right = np.array((40, 44, 70)) * (1 - cool) + np.array((110, 120, 150)) * cool
    a[:] = np.where(xx[..., None] < 90, left, right).astype(np.uint8)
    a[:, 89:91] = P.OUTLINE
    img = Image.fromarray(a)
    plate(img, 18, 36, 72, 52)
    P.shaded_text(img, 'GOLD', 45, 44, INK, outline=None, shadow=None)
    plate(img, 108, 36, 162, 52)
    P.shaded_text(img, 'PAPER', 135, 44, INK, outline=None, shadow=None)
    return img


def s_compare(img, t):
    img.paste(compare_bg())
    for cx in (45, 135):
        c = cushion()
        P.local_shadow(img, cx, 152, 52, 3)
        img.paste(c, (cx - 25, 140), c)
    gb = big_gold_bar()
    glow = 0.5 + 0.5 * math.sin(t * 5) if t >= TL.GOLD_SAME else 0
    img.paste(gb, (45 - gb.width // 2, 122), gb)
    if t >= TL.GOLD_SAME:
        sparkles(img, t, [(30, 118), (60, 126), (45, 108)])
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).ellipse([18, 104, 72, 150], fill=int(30 + 20 * glow))
        img.paste((255, 236, 170), (0, 0), m)
        img.paste(gb, (45 - gb.width // 2, 122), gb)
    step = 0 if t < TL.PAPER_DID else 1 + min(2, int((t - TL.PAPER_DID) / 0.3))
    w, h = ((70, 32), (56, 26), (44, 20), (34, 16))[step]
    bb = big_bill(w, h, step * 0.3)
    droop = crinkle(bb, 1.5 if step else 0.6, t)
    img.paste(droop, (135 - droop.width // 2, 144 - droop.height), droop)


# ---------------------------------------------------------------- 18. CTA: things nobody can print
CTA_X = 58


def s_cta(img, t):
    IS.hill(img, t)
    d = ImageDraw.Draw(img)
    for x, t0, spr in ((108, TL.CTA_GOLD, IS.gold_bar()), (138, TL.CTA_BTC, btc_coin())):
        P.local_shadow(img, x, 181, 22, 3)
        rock = A._vol_sprite(24, 10, lambda v: v.ellipse(12, 6, 11.5, 5, STONE))
        img.paste(rock, (x - 12, 172), rock)
        if t >= t0:
            q = back_out(prog(t, t0, t0 + 0.3))
            blit(img, spr, x, int(174 - q * 2 - (1 - q) * 20))
            sparkles(img, t, [(x + 8, 156)])
    if t < TL.CTA_GOLD:
        host(img, t, 'wink', 'stand', x=CTA_X)
    elif t < TL.FOLLOW:
        host(img, t, 'happy', 'point', x=CTA_X)
    elif t < TL.SIGN_OFF:
        host(img, t, 'happy', 'cheer', x=CTA_X)
        text_bubble(img, 'FOLLOW!', CTA_X + 12, FEET - 54, tail_x=CTA_X + 6)
    else:
        host(img, t, 'happy', 'wave', x=CTA_X)
        text_bubble(img, 'FOLLOW!', CTA_X + 12, FEET - 54, tail_x=CTA_X + 6)


SCENE_FN = {'rant': s_rant, 'macro': s_macro, 'scale': s_scale, 'oldtown': s_oldtown, 'likeme': s_likeme,
            'heavy': s_heavy, 'counter': s_counter, 'trade': s_trade, 'vault': s_vault, 'calendar': s_calendar,
            'snip': s_snip, 'window': s_window, 'ask': s_ask, 'trust': s_trust, 'press': s_press, 'price': s_price,
            'compare': s_compare, 'cta': s_cta}


# ---------------------------------------------------------------- foreground (the plane nearest the camera)
def fg_none(img, t):
    pass


def fg_town(img, t):
    IS.near_ground(img)
    L = IS.fg_layer()
    IS.put(L, IS.crate_big(), 18, IS.FG_CUT)
    IS.put(L, IS.sack_big(), 160, IS.FG_CUT + 6)
    IS.fg_composite(img, L)


FOREGROUND = {'rant': IS.fg_hook, 'scale': IS.fg_snack, 'oldtown': fg_town, 'likeme': fg_town, 'heavy': fg_town,
              'trade': fg_town, 'ask': IS.fg_hook, 'price': IS.fg_hook, 'cta': IS.fg_cta}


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
    for c in WIPES:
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
# Shots: (start, pixel size, focus x, focus y, move duration). 6 = the full wide shot, 12 = a 2x close-up.
CU = (12, 92, 176)                                          # the Sprout close-up framing
CAM = [
    (0.00, 10, 90, 170, 0), (0.62, *CU, 0.15),
    (2.50, 6, 90, 140, 0), (2.60, 7, 90, 120, 3.0),
    (5.85, 6, 90, 140, 0), (TL.APPLE - 0.1, 7, 90, 150, 0.25),
    (9.20, 6, 90, 140, 0), (9.25, 7, 96, 150, 2.5),
    (11.80, *CU, 0),
    (12.60, 7, 30, 150, 0), (12.70, 7, 110, 146, 2.5),
    (15.30, 6, 90, 140, 0),
    (17.00, 6, 90, 140, 0), (TL.PAPER_MONEY - 0.1, 7, 90, 140, 0.25),
    (20.55, 10, 90, 84, 0), (21.0, 10, 90, 165, 1.3),
    (23.75, 6, 90, 140, 0), (24.0, 6.5, 90, 120, 1.2),
    (25.70, 6, 90, 140, 0), (TL.SLAM - 0.05, 7, 90, 126, 0.15),
    (27.50, 6, 90, 140, 0), (TL.SHUTTER + 0.1, 7, 90, 120, 0.2),
    (29.70, *CU, 0),
    (31.20, 6, 90, 140, 0), (TL.EVERYONE, 6, 90, 140, 0), (TL.TAXES - 0.2, 7, 100, 136, 0.3),
    (36.30, 6, 90, 140, 0), (TL.PRINTED, 7, 104, 150, 0.3),
    (39.30, 6, 90, 140, 0), (TL.TODAY - 0.05, 7, 96, 140, 0.25),
    (45.80, 6, 90, 140, 0),
    (48.30, 6, 90, 140, 0), (48.6, 8, 98, 158, 1.6),
]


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


def render_logical(t, fi=0):
    """The finished 1080x1920 frame minus captions: the scene through the camera, wipes on top at 6x."""
    _FRAME[0] = fi
    img = Image.new('RGB', (W, H), P.OUTLINE)
    name = scene_at(t)
    SCENE_FN[name](img, t)
    FOREGROUND.get(name, fg_none)(img, t)
    full = Image.new('RGB', (W, H))
    row = np.array(img)[0]
    cols, counts = np.unique(row, axis=0, return_counts=True)
    full.paste(tuple(int(v) for v in cols[counts.argmax()]), (0, 0, W, SHIFT))   # sky colour above the scene
    full.paste(img.crop((0, 0, W, H - SHIFT)), (0, SHIFT))
    dx, dy = shake_offset(t, fi)
    if dx or dy:
        full = ImageChops.offset(full, dx, dy)
    big = IS.shoot(np.array(full), *camera_at(t))
    under = big[::6, ::6].copy()                                  # the wipe is drawn over what the camera sees
    over = Image.fromarray(under)
    wipe(over, t)
    over = np.array(over)
    m = (over != under).any(-1).repeat(6, 0).repeat(6, 1)
    big[m] = over.repeat(6, 0).repeat(6, 1)[m]
    return big
