"""Inflation, explained with Roman coins: every scene of the Short, painted style, Sprout hosting.

Render with  python src/render.py --video inflation --style painted --mascot sprout
Timings live in inflation_timeline.py; the story is in scripts/inflation/SCRIPT.md.
Hook concept from Tuttle Twins' "How do you make money out of money?": a riddle answered by Rome shaving its
coins. Sprout is a gold coin itself, so it clutches its own rim whenever coins lose value.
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
import inflation_timeline as TL
from inflation_timeline import CUTS, SCENES, SHAKES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VO = os.path.join(ROOT, 'voice-over', 'vo-inflation.mp3')
SHIFT = 18                     # scenes are drawn 18px higher than shown, freeing the bottom for captions
FEET = GROUND + 4              # where Sprout stands in a wide shot (face stays above the captions)
_FRAME = [0]

INK = A.ramp((34, 30, 64), cool=(14, 10, 30), warm=(70, 66, 110))
INK_RED = A.ramp((150, 34, 50), cool=(70, 10, 30), warm=(210, 70, 70))
GOLD = P.ramp((252, 206, 66), cool=(150, 70, 52))
BREAD = P.ramp((214, 138, 66), cool=(110, 50, 44))
MARBLE = P.ramp((226, 214, 190))
STONE = P.ramp((176, 160, 140))
BARK = P.ramp((132, 84, 60))
LEAF = P.ramp((96, 170, 80))
BRICK = P.ramp((190, 96, 76))
BAG = P.ramp((230, 70, 70))
NAVY = P.ramp((52, 70, 120))
STEEL = A.STEEL
RED = P.CAP
GREEN = P.MONEY


# ---------------------------------------------------------------- Sprout (the host)
@lru_cache(None)
def _talk():
    return sprout.mouth_track(VO, FPS)


def host(img, t, mood='idle', pose='stand', x=90, y=FEET, outfit=None, flip=False, signs=False, ground=True):
    """Sprout, lip-synced to the VO. Always drawn from sprout.py, never redrawn here."""
    fi = _FRAME[0]
    a = int(t * 7)
    talk = _talk()
    lv = talk[fi] if fi < len(talk) else 0
    spr = sprout.painted_sprite(mood, pose, a, outfit=outfit, talk=lv, blink=a % 22 == 0, signs=signs)
    spr = spr.crop((0, 0, spr.width, 39))          # feet on the bottom row, so 'mb' grounds them
    return blit(img, spr, x, y, flip=flip, ground=ground)


HAND = (20, 20)                # a held prop sits this far right of / above Sprout's feet: beside the hand, not the face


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


def wall_bg(top, bot, y1=H):
    """Indoor wall: a soft vertical gradient with faint plaster blotches."""
    a = np.zeros((H, W, 3), np.uint8)
    for y in range(H):
        a[y] = P.mix(top, bot, min(1.0, y / y1))
    for i in range(40):
        x, y = int(hash01(i, 61) * W), int(hash01(i, 62) * y1)
        a[y:y + 2, x:x + 3] = (a[y:y + 2, x:x + 3] * 0.94).astype(np.uint8)
    return a


# ---------------------------------------------------------------- props (painted volumes)
@lru_cache(None)
def coin_side():
    """A gold coin seen edge-on, for stacks."""
    im = A._vol_sprite(12, 4, lambda v: v.box(0, 0, 11, 3, GOLD, roundx=0.9, roundy=0.7))
    return P.paint(im, [(x, 0, GOLD[4]) for x in range(2, 9)])


def coin_stack(img, x, bottom, n, pop=None):
    """n coins stacked on the ground at x; pop(k) -> 0..1 lets each coin bounce in."""
    if n <= 0:
        return
    P.local_shadow(img, x, bottom - 1, 16, 3)
    cs = coin_side()
    for k in range(n):
        q = 1.0 if pop is None else pop(k)
        if q <= 0:
            continue
        dy = int((1 - back_out(q)) * 10)
        img.paste(cs, (int(x - cs.width // 2 + (hash01(k, 7) - 0.5) * 2), bottom - 4 - k * 3 - dy), cs)


@lru_cache(None)
def face_coin(r=6, shaved=False):
    """A coin seen face-on. shaved=True: the emperor clipped a big chunk off its right side (a flat cut plus a
    bite near the top), so it clearly is not a full circle any more."""
    s = 2 * r + 1
    clip = None
    if shaved:
        cut, bx, by, br = s - r * 0.55, s - 0.5, s * 0.3, r * 0.6
        clip = lambda x, y: (x < cut) & ((x - bx) ** 2 + (y - by) ** 2 > br * br)
    v = P.Volume(s, s)
    v.ellipse(s / 2, s / 2, r, r, GOLD, clip=clip)
    im = v.finish()
    ring = Image.new('RGBA', im.size, (0, 0, 0, 0))
    c = s // 2 + 1
    ImageDraw.Draw(ring).ellipse([c - r + 3, c - r + 3, c + r - 3, c + r - 3], outline=GOLD[1])
    body = np.array(im)[..., 3] > 0
    if shaved:                                                  # the ring stops at the cut, it never floats outside it
        inner = np.zeros_like(body)
        inner[1:-1, 1:-1] = clip(*np.meshgrid(np.arange(s) + 0.5, np.arange(s) + 0.5))
        body &= inner
    rg = np.array(ring)
    rg[~body] = 0
    im.alpha_composite(Image.fromarray(rg, 'RGBA'))
    if shaved:                                                  # bright fresh metal along the cut edges
        a = np.array(im)
        ys, xs = np.nonzero(a[..., 3] > 0)
        for y, x in zip(ys, xs):
            if x + 1 < a.shape[1] and a[y, x + 1, 3] == 0 and 1 <= x - 1 and a[y, x - 1, 3] > 0 and x > c:
                a[y, x - 1, :3] = GOLD[4]
        im = Image.fromarray(a, 'RGBA')
    return im


@lru_cache(None)
def big_coin_halves():
    """The cutaway: a big coin split down the middle, each cut face solid shining gold."""
    im = P.coin(31)
    w, h = im.size
    lh, rh = im.crop((0, 0, w // 2, h)), im.crop((w // 2, 0, w, h))
    a, b = np.array(lh), np.array(rh)
    for y in range(h):                                  # the cut faces: a band of bright solid metal
        if a[y, -1, 3]:
            a[y, -3:, :3] = (255, 250, 214) if y < h * 0.4 else GOLD[4]
        if b[y, 0, 3]:
            b[y, :3, :3] = GOLD[4] if y < h * 0.4 else GOLD[3]
    return Image.fromarray(a, 'RGBA'), Image.fromarray(b, 'RGBA')


@lru_cache(None)
def loaf():
    def b(v):
        v.ellipse(8, 5, 7.6, 4.4, BREAD)
    im = A._vol_sprite(16, 9, b)
    return P.paint(im, [(x, 3 + (x % 4 == 0), BREAD[1]) for x in (4, 5, 8, 9, 12)] + [(5, 2, BREAD[4]), (6, 2, BREAD[4])])


@lru_cache(None)
def gold_bar():
    def b(v):
        v.box(0, 3, 15, 8, GOLD, roundx=0.6, roundy=0.5)
        v.box(2, 0, 13, 3, GOLD, roundx=0.7, roundy=0.6)
    return A._vol_sprite(16, 9, b)


@lru_cache(None)
def column(h):
    def b(v):
        v.box(1, 4, 8, h - 4, MARBLE, roundx=0.95, roundy=0.05)
        v.box(0, 0, 9, 4, MARBLE, roundx=0.6, roundy=0.6)
        v.box(0, h - 4, 9, h - 1, MARBLE, roundx=0.6, roundy=0.6)
    im = A._vol_sprite(10, h, b)
    a = np.array(im)
    for x in (4, 7):                                    # flutes
        a[7:h - 3, x, :3] = (a[7:h - 3, x, :3] * 0.86).astype(np.uint8)
    return Image.fromarray(a, 'RGBA')


def person(shirt, face='happy', pose='idle', hair='h', mustache=False):
    return A.person('s', hair, shirt, 'B', pose=pose, face=face, mustache=mustache).hi


def laurel(img, x, y):
    """Gold laurel wreath on the emperor's head (x, y = top centre of the head)."""
    d = ImageDraw.Draw(img)
    for i in range(6):
        for side in (-1, 1):
            lx = x + side * (3 + i * 2)
            ly = y + 2 + int(i * i * 0.25)
            d.ellipse([lx - 1, ly - 1, lx + 1, ly], fill=GOLD[3 if side < 0 else 2], outline=GOLD[1])
    d.point((x - 3, y + 1), fill=GOLD[4])


@lru_cache(None)
def shears(open_q):
    """Big steel shears, blades pointing down at the coin and red handles on top; open_q 0 = shut, 1 = wide open."""
    w, h = 34, 30
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ang = 0.12 + 0.42 * open_q
    for side in (-1, 1):
        v = P.Volume(w, h)
        px, py = 17, 11
        tip = (px + side * math.sin(ang) * 16, py + math.cos(ang) * 17)
        handle = (px - side * math.sin(ang) * 9, py - math.cos(ang) * 7)
        v.capsule((px, py), tip, 1.6, STEEL)
        v.ellipse(handle[0], handle[1], 3.4, 3.0, RED)
        part = v.finish()
        im.alpha_composite(part)
    d = ImageDraw.Draw(im)
    d.ellipse([16, 10, 19, 13], fill=STEEL[4], outline=P.OUTLINE)
    return im


@lru_cache(None)
def melt_pot(glow):
    def b(v):
        v.ellipse(13, 13, 12.5, 9, STEEL)
        v.box(1, 2, 25, 6, STEEL, roundx=0.95, roundy=0.6)
    im = A._vol_sprite(26, 22, b)
    d = ImageDraw.Draw(im)
    hot = P.mix(GOLD[3], (255, 250, 220), glow)
    d.ellipse([4, 2, 23, 7], fill=GOLD[2], outline=P.OUTLINE)
    d.ellipse([6, 3, 21, 6], fill=hot)
    return im


@lru_cache(None)
def calendar(year):
    w, h = 36, 30
    im = A._vol_sprite(w, h, lambda v: (v.box(0, 5, w - 1, h - 1, P.CLOTH, roundx=0.4, roundy=0.3),
                                        v.box(0, 0, w - 1, 7, RED, roundx=0.5, roundy=0.6)))
    d = ImageDraw.Draw(im)
    for x in (8, w - 7):
        d.rectangle([x, 0, x + 1, 3], fill=STEEL[3], outline=P.OUTLINE)
    P.shaded_text(im, str(year), w // 2 + 1, 20, INK, outline=None, shadow=None)
    return im


@lru_cache(None)
def snack_bag(size):
    """The chip bag, drawn natively at three sizes (2 = full, 1 = smaller, 0 = sad little bag). Never resized."""
    bw, bh = ((18, 22), (24, 30), (30, 38))[size]
    def b(v):
        v.box(1, 3, bw - 2, bh - 3, BAG, roundx=0.95, roundy=0.35)
        v.box(0, 0, bw - 1, 3, BAG, roundx=0.8, roundy=0.8)
        v.box(0, bh - 3, bw - 1, bh - 1, BAG, roundx=0.8, roundy=0.8)
    im = A._vol_sprite(bw, bh, b)
    d = ImageDraw.Draw(im)
    cy = bh // 2 + 1
    d.ellipse([bw // 2 - bw // 4, cy - bw // 4, bw // 2 + bw // 4, cy + bw // 4], fill=P.LEMON[3], outline=P.LEMON[1])
    if size == 2:
        P.shaded_text(im, 'CHIPS', bw // 2 + 1, 7, P.CLOTH, outline=P.OUTLINE, shadow=None)
    for x in range(2, bw - 1, 3):                                   # crimped seals
        d.point((x, 2), fill=BAG[1]); d.point((x, bh - 2), fill=BAG[1])
    return im


@lru_cache(None)
def price_tag(text, w=None):
    tw = text_mask(text).shape[1]
    w = w or tw + 9
    im = Image.new('RGBA', (w + 2, 13), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 6), (5, 0), (w + 1, 0), (w + 1, 12), (5, 12)], fill=P.LEMON[3], outline=P.OUTLINE)
    d.line([(6, 1), (w, 1)], fill=P.LEMON[4]); d.line([(6, 11), (w, 11)], fill=P.LEMON[1])
    d.point((3, 6), fill=P.OUTLINE)
    P.shaded_text(im, text, 5 + (w - 3) // 2, 6, INK, outline=None, shadow=None)
    return im


# ---------------------------------------------------------------- backgrounds
VAULT = (124, 92, 40)                                    # x, y, radius of the round vault door behind the stack


@lru_cache(None)
def vault_door():
    r = VAULT[2]
    s = 2 * r + 2
    def b(v):
        v.ellipse(s / 2, s / 2, r, r, STEEL)
        v.ellipse(s / 2, s / 2, r * 0.72, r * 0.72, STEEL, flat=0.4)
        v.ellipse(s / 2, s / 2, 6, 6, GOLD)
    im = A._vol_sprite(s, s, b)
    d = ImageDraw.Draw(im)
    c = s / 2 + 1
    for k in range(12):                                                  # bolts round the rim
        a = k * math.pi / 6
        bx, by = c + math.cos(a) * r * 0.86, c + math.sin(a) * r * 0.86
        d.ellipse([bx - 1.5, by - 1.5, bx + 1.5, by + 1.5], fill=STEEL[4], outline=STEEL[0])
    for k in range(3):                                                   # the spoked wheel
        a = k * math.pi / 3 + 0.3
        dx, dy = math.cos(a) * r * 0.55, math.sin(a) * r * 0.55
        d.line([(c - dx, c - dy), (c + dx, c + dy)], fill=GOLD[1], width=3)
        d.line([(c - dx, c - dy - 1), (c + dx, c + dy - 1)], fill=GOLD[3])
        for e in (-1, 1):
            d.ellipse([c + e * dx - 2.5, c + e * dy - 2.5, c + e * dx + 2.5, c + e * dy + 2.5], fill=GOLD[3], outline=GOLD[0])
    return im


@lru_cache(None)
def hook_bg():
    """A bank vault at night: blue steel-brick walls, a big round vault door, a polished floor."""
    a = wall_bg((58, 70, 124), (30, 34, 74), FEET)
    for y in range(8, FEET, 9):                                          # steel wall panels
        off = 0 if (y // 9) % 2 else 11
        a[y] = P.mix(tuple(int(v) for v in a[y, 0]), (16, 18, 44), 0.45)
        for x in range(off, W, 22):
            a[y:y + 9, x] = P.mix(tuple(int(v) for v in a[min(y + 4, H - 1), 0]), (16, 18, 44), 0.35)
    a[FEET:] = (34, 36, 76)
    for y in range(FEET + 6, H, 12):                                     # floor tiles
        a[y] = (44, 48, 96)
    for x in range(0, W, 24):
        a[FEET:, x] = (44, 48, 96)
    a[FEET] = (90, 100, 160)
    img = Image.fromarray(a)
    vd = vault_door()
    img.paste(vd, (VAULT[0] - vd.width // 2, VAULT[1] - vd.height // 2), vd)
    d = ImageDraw.Draw(img)
    d.rectangle([VAULT[0] + VAULT[2] - 2, VAULT[1] - 8, VAULT[0] + VAULT[2] + 5, VAULT[1] + 8], fill=STEEL[2], outline=P.OUTLINE)
    return img


def spotlight(img, x, top, bottom, half_w, strength=60):
    """A soft warm cone of light from the ceiling onto the floor."""
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([(x - 6, top), (x + 6, top), (x + half_w, bottom), (x - half_w, bottom)], fill=strength)
    img.paste((255, 236, 170), (0, 0), m)
    m2 = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m2).ellipse([x - half_w, bottom - 4, x + half_w, bottom + 4], fill=strength + 30)
    img.paste((255, 236, 170), (0, 0), m2)


ROME_GROUND = 186


@lru_cache(None)
def rome_bg():
    """Ancient Rome: blue sky, a far hill with cypresses, a temple portico, cobbled street."""
    a = np.zeros((H, W, 3), np.uint8)
    a[:ROME_GROUND] = sky_array(ROME_GROUND)
    yy, xx = np.mgrid[0:H, 0:W]
    hill = yy > 128 - 14 * np.cos((xx - 40) / 40)
    a[hill & (yy < ROME_GROUND)] = P.mix((120, 170, 110), (86, 140, 96), 0.4)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for i, x in enumerate((8, 22, 150, 168)):                             # cypress trees
        h = 26 + int(hash01(i, 31) * 12)
        d.ellipse([x - 3, 126 - h, x + 3, 132], fill=(54, 104, 72), outline=(34, 70, 56))
        d.line([(x - 1, 130 - h + 6), (x - 1, 128)], fill=(80, 136, 90))
    # a big temple across the back: the pediment and frieze rise well above the bakery's awning
    d.polygon([(-4, 62), (86, 26), (176, 62)], fill=MARBLE[3], outline=P.OUTLINE)
    d.polygon([(14, 58), (86, 32), (158, 58)], fill=MARBLE[2], outline=MARBLE[1])          # recessed tympanum
    d.line([(6, 60), (86, 28)], fill=MARBLE[4])
    d.rectangle([-2, 62, 174, 74], fill=MARBLE[3], outline=P.OUTLINE)                        # frieze
    d.line([(-1, 63), (173, 63)], fill=MARBLE[4])
    d.line([(-1, 73), (173, 73)], fill=MARBLE[1])
    for x in range(4, 172, 8):                                                              # triglyphs
        d.line([(x, 66), (x, 71)], fill=MARBLE[1])
    for k in range(8):
        c = column(ROME_GROUND - 75)
        img.paste(c, (2 + k * 22, 75), c)
    P.shaded_text(img, 'ROMA', 86, 49, INK_RED, outline=None, shadow=None)
    a = np.array(img)
    st = (yy >= ROME_GROUND)
    a[st] = STONE[2]
    for y in range(ROME_GROUND, H, 6):                                   # cobbles
        off = 0 if (y // 6) % 2 else 5
        a[y, :] = STONE[1]
        for x in range(off, W, 10):
            a[y:y + 6, x] = STONE[1]
            a[y + 1, x + 1:x + 9] = STONE[3]
    a[ROME_GROUND] = STONE[0]
    return Image.fromarray(a)


@lru_cache(None)
def mint_bg():
    """The emperor's mint: warm stone walls, a furnace glow on the right, a stone floor."""
    a = wall_bg((112, 82, 76), (70, 50, 58), 160)
    yy, xx = np.mgrid[0:H, 0:W]
    for y in range(20, 160, 10):                                         # stone blocks
        off = 0 if (y // 10) % 2 else 12
        a[y] = (a[y] * 0.82).astype(np.uint8)
        for x in range(off, W, 24):
            a[y:y + 10, x] = (a[y:y + 10, x] * 0.84).astype(np.uint8)
    glow = np.clip(1 - np.hypot(xx - 160, yy - 120) / 70, 0, 1)[..., None]
    a = (a * (1 - glow * 0.4) + np.array((255, 170, 90)) * glow * 0.4).astype(np.uint8)
    a[160:] = STONE[1]
    for y in range(160, H, 8):
        a[y] = STONE[0]
    a[160] = P.OUTLINE
    return Image.fromarray(a)


TABLE = (46, 150, 178, 166)                                              # x0, top, x1, front bottom


def mint_table(img):
    x0, y0, x1, y1 = TABLE
    d = ImageDraw.Draw(img)
    P.local_shadow(img, (x0 + x1) / 2, FEET - 1, x1 - x0 + 10, 4)
    for lx in (x0 + 6, x1 - 8):
        d.rectangle([lx, y1, lx + 4, FEET - 1], fill=P.WOOD[1], outline=P.OUTLINE)
        d.line([(lx + 1, y1 + 1), (lx + 1, FEET - 2)], fill=P.WOOD[3])
    d.rectangle([x0, y0, x1, y0 + 3], fill=P.WOOD[4], outline=P.OUTLINE)
    d.rectangle([x0, y0 + 4, x1, y1], fill=P.WOOD[2], outline=P.OUTLINE)
    d.line([(x0 + 1, y0 + 1), (x1 - 1, y0 + 1)], fill=P.WOOD[4])
    d.line([(x0 + 1, y1 - 1), (x1 - 1, y1 - 1)], fill=P.WOOD[1])


@lru_cache(None)
def street_bg():
    """A modern street: sky, a far skyline, a brick shop with a big window, a pavement."""
    a = np.zeros((H, W, 3), np.uint8)
    a[:186] = sky_array(186)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for i in range(10):                                                  # far skyline
        x = i * 19 - 6
        h = 40 + int(hash01(i, 44) * 50)
        d.rectangle([x, 150 - h, x + 16, 150], fill=P.mix((150, 176, 220), (120, 140, 200), hash01(i, 45)))
        for wy in range(150 - h + 4, 148, 6):
            for wx in (x + 3, x + 9):
                d.rectangle([wx, wy, wx + 2, wy + 2], fill=(200, 220, 246))
    a = np.array(img)
    a[150:186] = P.mix((120, 140, 190), (100, 116, 170), 0.5)
    a[186:] = (168, 170, 186)
    for x in range(0, W, 16):
        a[186:, x] = (140, 142, 162)
    a[186] = P.OUTLINE
    a[187] = (200, 202, 216)
    return Image.fromarray(a)


SHOP = (58, 98, 176, 186)                                                # x0, roof y, x1, ground


@lru_cache(None)
def shop_front():
    x0, y0, x1, y1 = SHOP
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([x0, y0, x1, y1], fill=BRICK[2], outline=P.OUTLINE)
    for y in range(y0 + 4, y1, 5):
        d.line([(x0 + 1, y), (x1 - 1, y)], fill=BRICK[1])
        off = 0 if (y // 5) % 2 else 5
        for x in range(x0 + 1 + off, x1, 10):
            d.line([(x, y - 4), (x, y - 1)], fill=BRICK[1])
    d.line([(x0 + 1, y0 + 1), (x1 - 1, y0 + 1)], fill=BRICK[4])
    d.rectangle([x0 - 2, y0 - 4, x1 + 2, y0], fill=STEEL[2], outline=P.OUTLINE)   # roof ledge
    d.line([(x0 - 1, y0 - 3), (x1 + 1, y0 - 3)], fill=STEEL[4])
    plate(im, x0 + 26, y0 + 6, x1 - 26, y0 + 20)                                    # sign
    P.shaded_text(im, 'SHOP', (x0 + x1) // 2 + 1, y0 + 13, INK_RED, outline=None, shadow=None)
    wx0, wy0, wx1, wy1 = WINDOW
    d.rectangle([wx0, wy0, wx1, wy1], fill=P.GLASS[1], outline=P.OUTLINE)
    for k in range(4):                                                              # glass glare
        d.line([(wx0 + 6 + k * 24, wy0 + 1), (wx0 + 1 + k * 24, wy0 + 6)], fill=P.GLASS[3])
    d.rectangle([wx0 + 1, wy1 - 9, wx1 - 1, wy1 - 1], fill=P.WOOD[2])               # display shelf
    d.line([(wx0 + 1, wy1 - 9), (wx1 - 1, wy1 - 9)], fill=P.WOOD[4])
    return im


WINDOW = (64, 124, 170, 178)
GOODS = [  # (x, item) in the shop window; each carries a price tag that climbs
    (80, 'loaf'), (116, 'milk'), (152, 'chips'),
]


@lru_cache(None)
def milk():
    def b(v):
        v.box(1, 6, 11, 19, P.CLOTH, roundx=0.8, roundy=0.2)
        v.box(2, 2, 10, 6, P.CLOTH, roundx=0.6, roundy=0.6)
        v.box(4, 0, 8, 2, RED, roundx=0.5, roundy=0.5)
    im = A._vol_sprite(12, 20, b)
    d = ImageDraw.Draw(im)
    d.rectangle([3, 10, 10, 15], fill=P.SHIRT[2])
    return im


@lru_cache(None)
def room_bg():
    """A bedroom: pale wall, a window with a sunbeam, wooden floor."""
    a = wall_bg((222, 206, 176), (190, 170, 150), 170)
    a[170:] = P.WOOD[2]
    for y in range(170, H, 7):
        a[y] = P.WOOD[1]
    a[170] = P.OUTLINE
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    wx0, wy0, wx1, wy1 = ROOM_WINDOW
    d.rectangle([wx0 - 2, wy0 - 2, wx1 + 2, wy1 + 2], fill=P.WOOD[3], outline=P.OUTLINE)
    sky = P.pixel_sky(wy1 - wy0, P.SKY_BANDS)
    img.paste(Image.fromarray(sky[:, :wx1 - wx0]), (wx0, wy0))
    d.line([(wx0 + (wx1 - wx0) // 2, wy0), (wx0 + (wx1 - wx0) // 2, wy1)], fill=P.WOOD[3], width=2)
    d.line([(wx0, wy0 + (wy1 - wy0) // 2), (wx1, wy0 + (wy1 - wy0) // 2)], fill=P.WOOD[3], width=2)
    d.ellipse([wx0 + 4, wy0 + 4, wx0 + 14, wy0 + 14], fill=(255, 238, 170))
    return img


ROOM_WINDOW = (112, 56, 160, 100)
BED = (14, 132, 104, 170)                                                # x0, mattress top, x1, floor


def sunbeam(img, q=1.0):
    """A soft warm shaft of light from the window down to the bed foot."""
    wx0, wy0, wx1, wy1 = ROOM_WINDOW
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([(wx0, wy1), (wx1, wy1), (64, 176), (10, 176)], fill=int(70 * q))
    img.paste((255, 236, 150), (0, 0), m)


def bed(img, front):
    x0, top, x1, floor = BED
    d = ImageDraw.Draw(img)
    if not front:
        P.local_shadow(img, (x0 + x1) / 2, floor, x1 - x0 + 8, 4)
        d.rectangle([x0 - 4, top - 30, x0 + 2, floor], fill=P.WOOD[2], outline=P.OUTLINE)   # headboard
        d.line([(x0 - 3, top - 29), (x0 - 3, floor - 1)], fill=P.WOOD[4])
        return
    d.rectangle([x0, top, x1, top + 12], fill=P.CLOTH[3], outline=P.OUTLINE)               # mattress
    d.line([(x0 + 1, top + 1), (x1 - 1, top + 1)], fill=P.CLOTH[4])
    for x in range(x0 + 8, x1, 10):
        d.point((x, top + 6), fill=P.CLOTH[1])
    d.rectangle([x0 + 30, top - 3, x1, top + 9], fill=P.SHIRT[2], outline=P.OUTLINE)       # blanket
    d.line([(x0 + 31, top - 2), (x1 - 1, top - 2)], fill=P.SHIRT[3])
    d.ellipse([x0 + 2, top - 7, x0 + 26, top + 3], fill=P.CLOTH[4], outline=P.OUTLINE)     # pillow
    d.rectangle([x0, top + 13, x1, top + 20], fill=P.WOOD[2], outline=P.OUTLINE)           # frame
    d.line([(x0 + 1, top + 14), (x1 - 1, top + 14)], fill=P.WOOD[4])
    for lx in (x0 + 1, x1 - 5):
        d.rectangle([lx, top + 20, lx + 4, floor], fill=P.WOOD[1], outline=P.OUTLINE)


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


# ---------------------------------------------------------------- the bakery (rome + bakery scenes)
STALL_X, STALL_BOT = 116, FEET - 2
PRICE_SIGN = (64, 128)                                    # centre of the counter price sign (scene coords)


def baker_behind(img, t, holding=False):
    bk = person('w', 'happy', 'wave' if holding else 'idle', mustache=True)
    blit(img, bk, STALL_X + 18, STALL_BOT - 44)
    for k, lx in enumerate((STALL_X - 38, STALL_X - 22, STALL_X + 34, STALL_X + 48)):   # loaves on the counter
        lf = loaf()
        img.paste(lf, (lx - lf.width // 2, STALL_BOT - 58), lf)


def counter_sign(img, t, price, flip_t=None):
    """The baker's price sign on the counter: a loaf icon and the price in coins. Flips over when it changes."""
    cx, cy = PRICE_SIGN
    h = 18
    if flip_t is not None and flip_t <= t < flip_t + 0.3:
        h = max(2, int(18 * abs(math.cos(math.pi * (t - flip_t) / 0.3))))
    plate(img, cx - 15, cy - h // 2, cx + 15, cy + h // 2)
    d = ImageDraw.Draw(img)
    d.rectangle([cx - 1, cy + h // 2, cx + 1, STALL_BOT - 48], fill=P.WOOD[1])
    if h >= 14:
        lf = loaf()
        img.paste(lf, (cx - 14, cy - lf.height // 2), lf)
        P.shaded_text(img, str(price), cx + 8, cy, INK_RED if price > 1 else INK, outline=None, shadow=None)


def stall(img, t, price=1, flip_t=None, holding=False):
    A.draw_stand(img, STALL_X, STALL_BOT, scale=2, sign='BAKERY', signc='r',
                 behind=lambda im: baker_behind(im, t, holding))
    counter_sign(img, t, price, flip_t)


# ---------------------------------------------------------------- 1. hook: 10 coins -> 20
STACK_X = 124


PEDESTAL = (70, 16)                                      # x, height of the marble plinth holding the gold bar


def s_hook(img, t):
    img.paste(hook_bg())
    spotlight(img, STACK_X, 0, FEET, 22)
    if t >= 2.66:
        spotlight(img, PEDESTAL[0], 0, FEET, 14, int(50 * clamp(prog(t, 2.66, 2.9))))
    for i in range(8):                                                  # dust glinting in the light
        ph = (t * 0.25 + hash01(i, 40)) % 1
        x = STACK_X - 14 + int(hash01(i, 41) * 28) + int(3 * math.sin(t * 2 + i))
        ImageDraw.Draw(img).point((x, int(40 + ph * 130)), fill=(255, 244, 200))
    n = 10 if t < TL.STACK_20 else 20
    def pop(k):
        if k < 10:
            return clamp(prog(t, TL.STACK_10 + k * 0.1 - 0.9, TL.STACK_10 + k * 0.1)) if t < TL.STACK_10 + 1.2 else 1
        return clamp(prog(t, TL.STACK_20 + (k - 10) * 0.035, TL.STACK_20 + (k - 10) * 0.035 + 0.2))
    coin_stack(img, STACK_X, FEET, n, pop)
    top = FEET - 4 - n * 3
    if TL.STACK_20 - 0.35 <= t < TL.STACK_20 + 0.6:                    # ten more coins rain down onto the stack
        for k in range(10):
            p = (t - (TL.STACK_20 - 0.35 + k * 0.05)) / 0.4
            if 0 <= p < 1:
                y = lerp(20, FEET - 34 - k * 3, p * p)
                blit(img, face_coin(), STACK_X + int((hash01(k, 12) - 0.5) * 16), y, anchor='mm')
    if t >= TL.STACK_10 and not (TL.STACK_20 - 0.4 <= t < TL.STACK_20 + 0.6):   # no label while coins rain past
        label = '10' if t < TL.STACK_20 else '20'
        t0 = TL.STACK_20 + 0.6 if t >= TL.STACK_20 else TL.STACK_10
        q = back_out(prog(t, t0, t0 + 0.25))
        P.shaded_text(img, label, STACK_X, int(lerp(top - 4, top - 18, q)), P.LEMON, scale=3)
    if t >= TL.STACK_20:
        sparkles(img, t, [(STACK_X - 12, top + 10), (STACK_X + 12, top + 30)])
    px, ph = PEDESTAL                                                   # a marble plinth waiting for gold
    d = ImageDraw.Draw(img)
    P.local_shadow(img, px, FEET - 1, 26, 3)
    d.rectangle([px - 10, FEET - ph, px + 10, FEET - 1], fill=MARBLE[2], outline=P.OUTLINE)
    d.rectangle([px - 12, FEET - ph - 3, px + 12, FEET - ph], fill=MARBLE[3], outline=P.OUTLINE)
    d.line([(px - 9, FEET - ph + 1), (px - 9, FEET - 2)], fill=MARBLE[4])
    if t >= 2.66:                                                       # "...without finding any more gold?"
        gb = gold_bar()
        q = back_out(prog(t, 2.66, 2.9))
        blit(img, gb, px, FEET - ph - 3)
        if q < 1 or t < 4.8:
            P.shaded_text(img, '?', px, int(lerp(FEET - ph - 16, FEET - ph - 30, q)), P.CLOTH, scale=2)
    if t < TL.STACK_10:
        host(img, t, 'happy', 'wave', x=32)
    elif t < 2.66:
        host(img, t, 'happy', 'point', x=32)
    else:
        host(img, t, 'think', 'stand', x=32, signs=True)


# ---------------------------------------------------------------- 2. rome: a coin is worth its gold
def s_rome(img, t):
    img.paste(rome_bg())
    P.clouds(img, t)
    stall(img, t, holding=TL.LOAF - 0.4 <= t < TL.LOAF)
    hx = 30
    if TL.CUTAWAY <= t < TL.PAY - 0.15:                                 # the big coin opens: solid gold inside
        q = back_out(prog(t, TL.CUTAWAY, TL.CUTAWAY + 0.25))
        gap = int(lerp(0, 12, ease_out(prog(t, TL.CUTAWAY + 0.2, TL.CUTAWAY + 0.5))))
        lh, rh = big_coin_halves()
        cx, cy = 50, int(lerp(76, 64, q))                # up in the open sky, clear of the stall and the frame edge
        img.paste(lh, (cx - lh.width - gap // 2, cy - lh.height // 2), lh)
        img.paste(rh, (cx + gap // 2, cy - rh.height // 2), rh)
        if gap >= 8:
            sparkles(img, t, [(cx, cy - 6), (cx, cy + 7)])
        plate(img, cx - 26, cy + 20, cx + 26, cy + 32)
        P.shaded_text(img, 'REAL GOLD', cx, cy + 26, INK, outline=None, shadow=None)
    mood = 'wink' if t < 7.2 else 'happy'
    host(img, t, mood, 'point' if TL.CUTAWAY <= t < TL.PAY else 'stand', x=hx)
    fc = face_coin()
    if t < TL.PAY:
        blit(img, fc, hx + HAND[0], FEET - HAND[1], anchor='mm')
    fly(img, fc, t, TL.PAY, 0.45, (hx + HAND[0], FEET - HAND[1]), (STALL_X - 30, STALL_BOT - 52), arc=18)
    lf = loaf()
    fly(img, lf, t, TL.LOAF, 0.45, (STALL_X - 20, STALL_BOT - 56), (hx + HAND[0] + 2, FEET - HAND[1]), arc=18)
    if t >= TL.LOAF + 0.45:
        blit(img, lf, hx + HAND[0] + 2, FEET - HAND[1], anchor='mm')
        sparkles(img, t, [(hx + HAND[0] + 8, FEET - HAND[1] - 6)])


# ---------------------------------------------------------------- 3. the mint: shave every coin, melt, make more
ROW = [60 + k * 16 for k in range(5)]                     # the five original coins on the table
NEW_ROW = [68 + k * 16 for k in range(5)]                 # the five "brand new" coins made from the shavings
POT = (162, 148)


def s_mint(img, t):
    img.paste(mint_bg())
    emp = person('u', 'happy')
    ex = 148
    blit(img, emp, ex, TABLE[1] + 2)
    laurel(img, ex + 1, TABLE[1] + 2 - emp.height + 7)
    mint_table(img)
    pot = melt_pot(clamp(prog(t, TL.MELT, TL.MELT + 0.4)) * (0.6 + 0.4 * math.sin(t * 12)))
    blit(img, pot, POT[0], POT[1] + 2)
    k_now = int((t - TL.SHAVE[0]) / 0.39) if t >= TL.SHAVE[0] else -1
    k_now = k_now if k_now < len(ROW) else -1
    for k, x in enumerate(ROW):
        shaved = t >= TL.SHAVE[0] + k * 0.39 + 0.2
        fc = face_coin(6, shaved)
        blit(img, fc, x, TABLE[1] + 1)
        if shaved:                                       # the sliver falls into the pot
            p = (t - (TL.SHAVE[0] + k * 0.39 + 0.2)) / 0.6
            if p < 1:
                sx = lerp(x + 6, POT[0], ease_io(p))
                sy = lerp(TABLE[1] - 6, POT[1] - 20, ease_io(p)) - 16 * math.sin(math.pi * p)
                ImageDraw.Draw(img).rectangle([sx, sy, sx + 1, sy + 4], fill=GOLD[4], outline=GOLD[1])
    if k_now >= 0:                                    # the shears over the coin being clipped
        ph = (t - TL.SHAVE[0]) % 0.39 / 0.39
        sh = shears(1 - abs(math.sin(math.pi * ph)))
        x = ROW[k_now] + 6
        img.paste(sh, (int(x - 17), TABLE[1] - 34), sh)
    if t >= TL.NEW_COINS[0]:                              # brand new coins hop out of the pot onto the table
        for k, x in enumerate(NEW_ROW):
            t0 = TL.NEW_COINS[0] + k * 0.18
            p = fly(img, face_coin(), t, t0, 0.35, (POT[0] - 14, POT[1] - 14), (x, TABLE[1] - 6), arc=8)   # low hop, under the emperor's chin
            if p > 1:
                blit(img, face_coin(), x, TABLE[1] - 5)
    if t >= TL.MELT:
        for i in range(3):                                # bubbles + glow sparks over the pot
            ph = (t * 1.4 + i * 0.33) % 1
            ImageDraw.Draw(img).point((POT[0] - 6 + i * 6, POT[1] - 22 - int(ph * 8)), fill=(255, 236, 170))
    if t >= TL.TWICE:
        sparkles(img, t, [(ROW[1], TABLE[1] - 16), (NEW_ROW[3], TABLE[1] - 20), (NEW_ROW[4], TABLE[1] - 14)])
        q = back_out(prog(t, TL.TWICE, TL.TWICE + 0.25))
        P.shaded_text(img, 'X2 COINS', 92, int(lerp(TABLE[1] - 26, TABLE[1] - 40, q)), P.LEMON)
    # Sprout: clutches its own rim the moment the shears come out
    if t < TL.SHAVE[0]:
        host(img, t, 'think', 'stand', x=38)
    elif t < TL.TWICE:
        host(img, t, 'shock', 'clutch', x=38 - int(4 * ease_out(prog(t, TL.SHAVE[0], TL.SHAVE[0] + 0.4))), signs=True)
    else:
        host(img, t, 'think', 'clutch', x=34)


# ---------------------------------------------------------------- 4. close-up: "won't that make each coin worth less?"
def s_ask(img, t):
    img.paste(mint_bg())
    mood = 'think' if t < 21.84 else 'sad'
    host(img, t, mood, 'clutch' if t >= 21.84 else 'stand', x=86, signs=t < 21.84)
    fc = face_coin(6, True)                                # the clipped coin, held beside its hand
    blit(img, fc, 86 + HAND[0] + 6, FEET - HAND[1] + 2, anchor='mm')
    if t >= 22.08:
        q = back_out(prog(t, 22.08, 22.35))
        P.shaded_text(img, 'WORTH LESS?', 90, int(lerp(146, 138, q)), RED)


# ---------------------------------------------------------------- 5. the bakery: two coins for one loaf
SAME_ICONS = [(42, 'gold'), (90, 'bread'), (138, 'coins')]


def s_bakery(img, t):
    img.paste(rome_bg())
    P.clouds(img, t)
    price = 2 if t >= TL.SIGN_FLIP + 0.15 else 1
    stall(img, t, price, flip_t=TL.SIGN_FLIP)
    for k, (x, kind) in enumerate(SAME_ICONS):            # "same gold, same bread, but twice the coins"
        if t < TL.SAME[k] or t >= TL.SIGN_FLIP - 0.3:
            continue
        q = back_out(prog(t, TL.SAME[k], TL.SAME[k] + 0.25))
        y = int(lerp(70, 58, q))
        plate(img, x - 20, y - 14, x + 20, y + 16)
        if kind == 'gold':
            blit(img, gold_bar(), x, y + 4)
            P.shaded_text(img, 'SAME', x, y + 10, INK, outline=None, shadow=None)
        elif kind == 'bread':
            blit(img, loaf(), x, y + 4)
            P.shaded_text(img, 'SAME', x, y + 10, INK, outline=None, shadow=None)
        else:
            for j in range(4):
                blit(img, face_coin(4), x - 9 + j * 6, y + 2 - (j % 2) * 3)
            P.shaded_text(img, 'X2', x, y + 10, INK_RED, outline=None, shadow=None)
    if TL.SIGN_FLIP <= t < TL.SIGN_FLIP + 1.0:
        sparkles(img, t, [(PRICE_SIGN[0] + 14, PRICE_SIGN[1] - 10)])
    hx = 38
    if t < TL.SAME[0]:
        host(img, t, 'think', 'stand', x=hx)
    elif t < TL.SIGN_FLIP:
        host(img, t, 'idle', 'point', x=hx)
    elif t < TL.INFLATION:
        host(img, t, 'shock', 'clutch', x=hx, signs=True)
    else:
        host(img, t, 'angry', 'stand', x=hx, signs=True)
    if t < TL.SAME[0]:                                     # still holding the one-coin loaf from the last scene
        blit(img, loaf(), hx + HAND[0] + 2, FEET - HAND[1], anchor='mm')


# ---------------------------------------------------------------- 6. today: new money, rising price tags
def good_price(k, t):
    base = (2, 3, 4)[k]
    if t < TL.PRICES_UP + k * 0.12:
        return base
    return base + (1, 2, 2)[k]


def s_today(img, t):
    img.paste(street_bg())
    P.clouds(img, t)
    if t >= TL.CREATED:                                    # new money puffs up from behind the shop roof
        for i in range(10):
            t0 = TL.CREATED + 0.25 * i
            p = (t - t0) / 2.2
            if 0 <= p < 1:
                x = SHOP[0] + 14 + (i * 37) % (SHOP[2] - SHOP[0] - 28) + 10 * math.sin(p * 5 + i)
                y = SHOP[1] - 4 - p * 50
                if y > 64:                                 # stays well below the HUD, even in the close-up
                    blit(img, A.bill(), x, y, anchor='mm')
    sf = shop_front()
    img.paste(sf, (0, 0), sf)
    wx0, wy0, wx1, wy1 = WINDOW
    for k, (x, kind) in enumerate(GOODS):
        item = loaf() if kind == 'loaf' else milk() if kind == 'milk' else snack_bag(0)
        blit(img, item, x, wy1 - 9)
        pr = good_price(k, t)
        tag = price_tag(f'${pr}', 20)
        bump = int(3 * math.sin(math.pi * clamp(prog(t, TL.PRICES_UP + k * 0.12, TL.PRICES_UP + k * 0.12 + 0.25))))
        img.paste(tag, (x - tag.width // 2, wy0 + 6 - bump), tag)
        if t >= TL.PRICES_UP + k * 0.12 and t < TL.PRICES_UP + 1.6:
            d = ImageDraw.Draw(img)
            ax = x + tag.width // 2 + 2
            d.polygon([(ax, wy0 + 6), (ax + 3, wy0 + 10), (ax - 3, wy0 + 10)], fill=RED[3], outline=P.OUTLINE)
    hx = 38
    if t < TL.CREATED:
        host(img, t, 'idle', 'walk' if t < 33.4 else 'stand', x=int(lerp(-10, hx, ease_out(prog(t, 32.4, 33.4)))))
    elif t < TL.PRICES_UP:
        host(img, t, 'think', 'stand', x=hx, signs=True)
    else:
        host(img, t, 'shock', 'clutch', x=hx, signs=True)


# ---------------------------------------------------------------- 7. shrinkflation: same price, smaller bag
COUNTER_Y = 176
BAG_X = 104


def s_snack(img, t):
    img.paste(Image.fromarray(wall_bg((160, 196, 210), (110, 150, 176), COUNTER_Y)))
    d = ImageDraw.Draw(img)
    for r, y in enumerate(range(30, COUNTER_Y, 22)):      # shelves of goods behind the counter
        for i in range(9):
            gx = i * 21 + int(hash01(i, r) * 6)
            gh = 8 + int(hash01(i, r + 9) * 8)
            col = (P.CAP, P.SHIRT, P.LEMON, P.MONEY)[int(hash01(i, r + 3) * 4)]
            d.rectangle([gx, y + 18 - gh, gx + 9, y + 17], fill=col[2], outline=P.OUTLINE)
            d.line([(gx + 1, y + 19 - gh), (gx + 1, y + 16)], fill=col[3])
        d.rectangle([0, y + 18, W, y + 20], fill=P.WOOD[2], outline=P.OUTLINE)
    d.rectangle([0, COUNTER_Y, W, H], fill=P.WOOD[2])
    d.rectangle([0, COUNTER_Y, W, COUNTER_Y + 3], fill=P.WOOD[4], outline=P.OUTLINE)
    size = 2 - sum(t >= s for s in TL.SHRINK[:2])
    if t >= TL.SHRINK[2]:
        size = 0
    bag = snack_bag(max(0, size))
    bx, by = BAG_X, COUNTER_Y + 1
    blit(img, bag, bx, by, ground=True)
    if any(s <= t < s + 0.25 for s in TL.SHRINK):
        sparkles(img, t, [(bx - 18, by - 30), (bx + 18, by - 20)])
    tag = price_tag('$4', 20)
    img.paste(tag, (bx + 22, by - 30), tag)
    if t >= TL.SHRINK[0]:                                  # the old size, as a dashed ghost outline
        ghost = snack_bag(2)
        gx, gy = bx - ghost.width // 2, by - ghost.height
        for x in range(gx, gx + ghost.width, 3):
            d.point((x, gy), fill=P.CLOTH[4]); d.point((x, by - 1), fill=P.CLOTH[4])
        for y in range(gy, by, 3):
            d.point((gx, y), fill=P.CLOTH[4]); d.point((gx + ghost.width - 1, y), fill=P.CLOTH[4])
    if 40.92 <= t < TL.SNEAKY - 0.1:
        q = back_out(prog(t, 40.92, 41.15))
        y = int(lerp(96, 88, q))
        plate(img, 70, y - 8, 138, y + 7)
        P.shaded_text(img, 'SAME PRICE', 104, y, INK_RED, outline=None, shadow=None)
    hx = 56
    if t < TL.SHRINK[0]:
        host(img, t, 'happy', 'point', x=hx)
    elif t < TL.SNEAKY:
        host(img, t, 'shock', 'stand', x=hx, signs=True)
    else:
        host(img, t, 'wink', 'point', x=hx)


# ---------------------------------------------------------------- 8. the years: prices double every 24 years
YEARS_WINDOW = (106, 46, 166, 100)
POLE_X, TABLE_TOP = 114, 160


@lru_cache(None)
def years_bg():
    """A cosy kitchen: striped wallpaper, a wainscot rail, wooden floor."""
    a = wall_bg((236, 214, 170), (206, 180, 140), FEET)
    for x in range(0, W, 12):                                            # wallpaper stripes
        a[:150, x:x + 4] = (a[:150, x:x + 4] * 0.93).astype(np.uint8)
    a[150:FEET] = P.WOOD[3]
    for x in range(6, W, 14):                                            # wainscot panels
        a[154:FEET - 4, x] = P.WOOD[2]
        a[154:FEET - 4, x + 1] = P.WOOD[4]
    a[150] = P.OUTLINE
    a[151] = P.WOOD[4]
    a[FEET:] = P.WOOD[2]
    for y in range(FEET + 7, H, 8):
        a[y] = P.WOOD[1]
    a[FEET] = P.OUTLINE
    return Image.fromarray(a)


def years_window(img, q):
    """The window: day and night race past while the years flip."""
    x0, y0, x1, y1 = YEARS_WINDOW
    d = ImageDraw.Draw(img)
    d.rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], fill=P.WOOD[3], outline=P.OUTLINE)
    night = 0.5 - 0.5 * math.cos(q * 24 * 2 * math.pi)                  # one day/night per year flipped
    for y in range(y0, y1 + 1):
        u = (y - y0) / (y1 - y0)
        day = P.mix((86, 140, 230), (170, 210, 246), u)
        dark = P.mix((16, 18, 52), (50, 46, 104), u)
        d.line([(x0, y), (x1, y)], fill=P.mix(day, dark, night))
    sx = x0 + 8 + (q * 24 % 1) * (x1 - x0 - 16)                        # sun by day, moon by night
    body = (255, 236, 160) if night < 0.5 else (230, 234, 255)
    d.ellipse([sx - 4, y0 + 10, sx + 4, y0 + 18], fill=body)
    if night > 0.5:
        for i in range(8):
            d.point((x0 + 3 + int(hash01(i, 9) * (x1 - x0 - 6)), y0 + 3 + int(hash01(i, 10) * 30)), fill=(255, 250, 220))
    d.line([((x0 + x1) // 2, y0), ((x0 + x1) // 2, y1)], fill=P.WOOD[3], width=2)
    d.line([(x0, (y0 + y1) // 2), (x1, (y0 + y1) // 2)], fill=P.WOOD[3], width=2)
    d.rectangle([x0 - 5, y1 + 3, x1 + 5, y1 + 6], fill=P.WOOD[4], outline=P.OUTLINE)   # sill
    pot = (x0 + 6, y1 + 3)                                              # a plant on the sill grows with the years
    h = int(4 + 14 * q)
    d.line([(pot[0], pot[1] - 4), (pot[0], pot[1] - 4 - h)], fill=LEAF[1])
    for k in range(1 + int(q * 4)):
        d.ellipse([pot[0] + (-4 if k % 2 else 1), pot[1] - 8 - k * 4, pot[0] + (-1 if k % 2 else 4), pot[1] - 6 - k * 4],
                  fill=LEAF[3], outline=LEAF[0])
    d.rectangle([pot[0] - 3, pot[1] - 5, pot[0] + 3, pot[1]], fill=BRICK[2], outline=P.OUTLINE)


def wall_clock(img, cx, cy, q):
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=P.WOOD[2], outline=P.OUTLINE)
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=P.CLOTH[3], outline=P.WOOD[0])
    for k in range(12):
        a = k * math.pi / 6
        d.point((cx + math.cos(a) * 7, cy + math.sin(a) * 7), fill=INK[1])
    for L, sp in ((5, 24), (7, 288)):                                   # hands spin as the years race by
        a = q * sp * 2 * math.pi - math.pi / 2
        d.line([(cx, cy), (cx + math.cos(a) * L, cy + math.sin(a) * L)], fill=INK[0])
    d.point((cx, cy), fill=RED[2])


def s_years(img, t):
    img.paste(years_bg())
    q = clamp(prog(t, TL.FLIP[0], TL.FLIP[1]))
    years_window(img, q)
    wall_clock(img, 84, 66, q)
    year = 2026 + int(round(24 * ease_io(q)))
    cal = calendar(year)
    img.paste(cal, (40 - cal.width // 2, 90), cal)
    # a little side table; the loaf's price tag slides up a pole as the years flip
    d = ImageDraw.Draw(img)
    P.local_shadow(img, POLE_X, FEET - 1, 40, 3)
    for lx in (POLE_X - 16, POLE_X + 13):
        d.rectangle([lx, TABLE_TOP + 4, lx + 3, FEET - 1], fill=P.WOOD[1], outline=P.OUTLINE)
    d.rectangle([POLE_X - 20, TABLE_TOP, POLE_X + 20, TABLE_TOP + 4], fill=P.WOOD[4], outline=P.OUTLINE)
    d.rectangle([POLE_X - 1, 92, POLE_X + 1, TABLE_TOP], fill=STEEL[3], outline=P.OUTLINE)
    blit(img, loaf(), POLE_X - 8, TABLE_TOP + 1)
    price = 1 + ease_io(q)
    tag = price_tag(f'${price:.2f}')
    ty = int(lerp(144, 96, ease_io(q)))
    img.paste(tag, (POLE_X + 2, ty), tag)
    if t >= TL.FLIP[1]:
        qq = back_out(prog(t, TL.FLIP[1], TL.FLIP[1] + 0.25))
        P.shaded_text(img, 'X2', POLE_X + 18, int(lerp(ty - 4, ty - 12, qq)), RED, scale=2)
    if t >= TL.FLIP[1] - 0.1:
        sparkles(img, t, [(POLE_X + 2 + tag.width, ty)])
    host(img, t, 'shock' if t >= TL.DOUBLE else 'think', 'stand', x=56, signs=True)


# ---------------------------------------------------------------- 9. the mattress: cash melts like ice cream
CASH_X = 66


def s_mattress(img, t):
    img.paste(room_bg())
    sunbeam(img)
    bed(img, front=False)
    q = clamp(prog(t, TL.MELTS, TL.MELTS + 1.8))
    x0, top, x1, floor = BED
    d = ImageDraw.Draw(img)
    # the cash stack peeks out from under the mattress, then droops, drips and puddles
    bl = A.bill()
    n = 4 - int(q * 3.5)                                   # the stack sinks as it melts
    for k in range(n):
        bx, by = CASH_X - 9 + (k % 2) * 2, floor - 11 - k * 4
        img.paste(bl, (bx, by), bl)
    if q > 0:
        for j in range(5):                                 # drips running off the stack
            L = int(q * (3 + hash01(j, 90) * 8))
            dx = CASH_X - 7 + j * 4
            yb = floor - 11 - (n - 1) * 4 + 6
            d.line([(dx, yb), (dx, yb + L)], fill=GREEN[3])
            d.point((dx, yb + L), fill=GREEN[4])
    if q > 0.2:
        pw = int(10 + 30 * q)
        d.ellipse([CASH_X + 6 - pw // 2, floor - 3, CASH_X + 6 + pw // 2, floor + 2], fill=GREEN[2], outline=GREEN[0])
        d.line([(CASH_X + 2 - pw // 4, floor - 2), (CASH_X + 4, floor - 2)], fill=GREEN[4])
    bed(img, front=True)
    if TL.MELTS <= t < TL.MELTS + 2.2:
        for i in range(3):                                 # heat shimmer
            ph = (t * 1.2 + i * 0.3) % 1
            sx = CASH_X - 6 + i * 6
            sy = floor - 24 - int(ph * 10)
            d.line([(sx, sy), (sx + 1, sy - 2)], fill=(255, 240, 190))
    hx = 124
    host(img, t, 'shock' if t < 50.8 else 'sad', 'clutch' if t >= TL.MELTS else 'stand', x=hx, signs=True)


# ---------------------------------------------------------------- 10. CTA: help your money grow faster than prices
CTA_X = 50
TREE_X = 112


TREE_W, TREE_H = 84, 112                                  # canvas of the full-grown tree sprite (base at the bottom)
CANOPY = [  # (dx, dy, r) leaf clusters of the full tree, back ones first; dy is up from the base
    (-26, 50, 11), (26, 50, 11), (-20, 66, 15), (20, 66, 15), (0, 74, 19), (-11, 88, 14), (12, 90, 13), (0, 58, 14),
]
LEAF_DARK = P.ramp((70, 140, 72))
TREE_COINS = [(-22, 60), (-6, 80), (14, 70), (22, 56), (-14, 50), (6, 94), (0, 62)]


@lru_cache(None)
def tree_sprite(step):
    """The money tree at growth step 0..20, drawn natively at every size (never resized): a tapered trunk that
    flares into roots and forks into two branches, under a crown of lit leaf clusters."""
    k = ease_out(step / 20)
    v = P.Volume(TREE_W, TREE_H)
    bx, by = TREE_W / 2, TREE_H - 2
    th = 6 + 52 * k                                                     # trunk height
    tr = 1.2 + 2.6 * k                                                  # trunk radius at the base
    v.capsule((bx, by), (bx, by - th * 0.5), tr, BARK)
    v.capsule((bx, by - th * 0.5), (bx + 0.5, by - th), max(1.0, tr * 0.7), BARK)
    if k > 0.3:
        v.capsule((bx, by - 1), (bx - 7 * k, by + 1), tr * 0.55, BARK)          # roots
        v.capsule((bx, by - 1), (bx + 7 * k, by + 1), tr * 0.55, BARK)
        v.capsule((bx, by - th * 0.62), (bx - 15 * k, by - th * 0.95), max(1.0, tr * 0.45), BARK)   # branches
        v.capsule((bx, by - th * 0.7), (bx + 14 * k, by - th * 1.02), max(1.0, tr * 0.45), BARK)
    for i, (dx, dy, r) in enumerate(CANOPY):
        rr = max(1.6, r * k)
        if k < 0.25 and i not in (2, 3, 4):                             # a sapling has just a few leaves
            continue
        v.ellipse(bx + dx * k, by - dy * k, rr, rr * 0.9, LEAF if i >= 4 else LEAF_DARK)
    im = v.finish(casters=(LEAF, LEAF_DARK))
    d = ImageDraw.Draw(im)
    if k > 0.4:                                                         # leaf texture: little lit tufts and bark lines
        for i in range(28):
            dx, dy, r = CANOPY[i % len(CANOPY)]
            a = hash01(i, 81) * 2 * math.pi
            x = bx + 1 + (dx + math.cos(a) * r * 0.6) * k
            y = by + 1 - (dy + math.sin(a) * r * 0.5) * k
            if 0 <= x < im.width and 0 <= y < im.height and im.getpixel((int(x), int(y)))[3]:
                d.point((x, y), fill=LEAF[4] if math.sin(a) > 0 else LEAF_DARK[1])
                d.point((x + 1, y), fill=LEAF[3] if math.sin(a) > 0 else LEAF_DARK[1])
        for y in range(int(by - th * 0.5), int(by), 4):
            d.point((bx + 1, y), fill=BARK[1])
            d.point((bx + 2, y + 2), fill=BARK[1])
    return im


def money_tree(img, q, t):
    """Grows from a planted coin (q = 0) to a full money tree (q = 1). Returns the top of the crown."""
    if q <= 0:
        return 176
    step = max(1, int(round(q * 20)))
    tr = tree_sprite(step)
    base = 184
    k = ease_out(step / 20)
    P.local_shadow(img, TREE_X + 2, base - 2, 10 + 40 * k, 3)
    blit(img, tr, TREE_X, base)
    if q > 0.6:                                                         # gold coins ripen in the crown
        ripe = clamp((q - 0.6) / 0.4)
        for i, (dx, dy) in enumerate(TREE_COINS):
            if i / len(TREE_COINS) < ripe:
                c = A.coin_s()
                sway = int(round(math.sin(t * 2 + i)))
                img.paste(c, (int(TREE_X + dx * k - 4 + sway), int(base - 3 - dy * k - 4)), c)
    return int(base - 3 - 104 * k)


def s_cta(img, t):
    hill(img, t)
    d = ImageDraw.Draw(img)
    gq = clamp(prog(t, TL.GROW[0], TL.GROW[1] + 0.4))
    top = money_tree(img, gq, t)
    # a measuring post: the PRICES tag creeps up slowly, the money tree shoots past it
    px = 168
    P.local_shadow(img, px, 182, 10, 2)
    d.rectangle([px - 2, 110, px + 2, 182], fill=P.WOOD[3], outline=P.OUTLINE)
    for y in range(116, 182, 8):
        d.line([(px - 2, y), (px, y)], fill=P.WOOD[1])
    ty = int(lerp(160, 134, clamp(prog(t, 52.6, 58.0))))
    tag = price_tag('PRICES')
    plate_x = px - 1 - tag.width                                        # hung on the post by its square end
    img.paste(tag, (plate_x, ty), tag)
    d.polygon([(plate_x + tag.width // 2 - 3, ty - 2), (plate_x + tag.width // 2, ty - 6),
               (plate_x + tag.width // 2 + 3, ty - 2)], fill=RED[3], outline=P.OUTLINE)    # little up arrow
    if gq >= 1:
        sparkles(img, t, [(TREE_X - 18, top + 4), (TREE_X + 20, top + 16)])
    if t >= TL.PLANT - 0.1:
        P.local_shadow(img, TREE_X, 182, 12, 2)
    fly(img, face_coin(), t, TL.PLANT, 0.45, (CTA_X + HAND[0], FEET - HAND[1]), (TREE_X, 180), arc=22)
    if t < TL.PLANT:
        blit(img, face_coin(), CTA_X + HAND[0], FEET - HAND[1], anchor='mm')
    if t < TL.GROW[0]:
        host(img, t, 'wink', 'point', x=CTA_X)
    elif t < TL.FOLLOW:
        host(img, t, 'happy', 'cheer', x=CTA_X)
    else:
        host(img, t, 'happy', 'wave', x=CTA_X)
        text_bubble(img, 'FOLLOW!', CTA_X + 12, FEET - 54, tail_x=CTA_X + 6)


SCENE_FN = {'hook': s_hook, 'rome': s_rome, 'mint': s_mint, 'ask': s_ask, 'bakery': s_bakery, 'today': s_today,
            'snack': s_snack, 'years': s_years, 'mattress': s_mattress, 'cta': s_cta}


# ---------------------------------------------------------------- foreground: the plane nearest the camera
# The bottom of every shot is a true foreground, not more props on the floor: objects much closer to the camera
# than Sprout, so they are drawn bigger, rise in from below the frame (cropped by its bottom edge, never standing on
# a visible floor line), sit at the corners to frame the action, and are pushed darker and cooler so they separate
# from the lit midground. The captions sit at about scene y 209-225; the foreground never rises above FG_TOP.
FG_TOP = 232                                              # highest any foreground object may reach
FG_CUT = 312                                              # foreground bottoms sit below the frame edge (scene y 301)
DEPTH_TONE = (24, 20, 54)
TERRA = P.ramp((196, 104, 70))
WICKER = P.ramp((196, 146, 86), cool=(110, 50, 44))
ROPE = P.ramp((186, 40, 72))
BRASS = P.ramp((230, 180, 80), cool=(120, 60, 40))
SHROOM = P.ramp((222, 70, 70))
BASKET_RED = P.ramp((214, 60, 70))


def near_ground(img, strength=0.32):
    """The ground darkens toward the bottom edge: the near floor is out of the light."""
    a = np.asarray(img).astype(np.float32)
    y0 = 226
    k = np.clip((np.arange(H) - y0) / (H - SHIFT - y0), 0, 1)[:, None, None] * strength
    a = a * (1 - k) + np.array(DEPTH_TONE, np.float32) * k
    img.paste(Image.fromarray(a.astype(np.uint8)))


def fg_layer():
    return Image.new('RGBA', (W, H), (0, 0, 0, 0))


def fg_composite(img, layer, amount=0.2):
    """Push the foreground layer a step darker and cooler, then lay it over the scene."""
    a = np.array(layer).astype(np.float32)
    a[..., :3] = a[..., :3] * (1 - amount) + np.array(DEPTH_TONE, np.float32) * amount
    lay = Image.fromarray(a.astype(np.uint8), 'RGBA')
    img.paste(lay, (0, 0), lay)


def put(layer, spr, x, bottom=FG_CUT, anchor='mb'):
    """Paste a foreground sprite by its bottom-middle; bottoms usually sit below the frame edge."""
    w, h = spr.size
    ox = int(x - {'l': 0, 'm': w // 2, 'r': w}[anchor[0]])
    layer.alpha_composite(spr, (ox, int(bottom - h)))


@lru_cache(None)
def big_coin(r):
    s = 2 * r + 1
    v = P.Volume(s, s)
    v.ellipse(s / 2, s / 2, r, r, GOLD)
    im = v.finish()
    d = ImageDraw.Draw(im)
    c = s // 2 + 1
    d.ellipse([c - r + 3, c - r + 3, c + r - 3, c + r - 3], outline=GOLD[1])
    d.arc([c - r + 4, c - r + 4, c + r - 4, c + r - 4], 200, 260, fill=GOLD[4])
    return im


def coin_heap(layer, x, w, h, seed=0):
    """A mound of big coins close to the camera, cut off by the bottom of the frame."""
    pts = []
    for k in range(int(w * h / 60)):
        u = hash01(k, seed) * 2 - 1
        top = FG_CUT - 6 - h * (1 - u * u)                                  # mound profile
        y = top + hash01(k, seed + 1) * (FG_CUT - top)
        pts.append((y, x + u * w / 2, (12, 10, 9, 11)[k % 4]))
    for y, cx, r in sorted(pts):                                            # far (higher) coins first
        c = big_coin(r)
        layer.alpha_composite(c, (int(cx - r), int(max(y, FG_TOP) - r)))


@lru_cache(None)
def stanchion():
    """A brass rope-barrier post seen up close (the base is below the frame)."""
    def b(v):
        v.box(5, 12, 12, 79, BRASS, roundx=0.95, roundy=0.05)
        v.ellipse(8.5, 7, 7.5, 7, BRASS)
        v.box(3, 14, 14, 18, BRASS, roundx=0.9, roundy=0.6)
    return A._vol_sprite(18, 80, b)


def velvet_rope(layer, x0, x1, y, sag):
    v = P.Volume(W, 60)
    pts = [(x0 + (x1 - x0) * k / 16, y - FG_TOP + sag * math.sin(math.pi * k / 16)) for k in range(17)]
    for p0, p1 in zip(pts, pts[1:]):
        v.capsule(p0, p1, 3.2, ROPE)
    layer.alpha_composite(v.finish(), (-1, FG_TOP - 1))


@lru_cache(None)
def amphora_big():
    def b(v):
        v.ellipse(18, 44, 16, 22, TERRA)
        v.box(12, 10, 23, 24, TERRA, roundx=0.8, roundy=0.15)
        v.box(9, 5, 26, 10, TERRA, roundx=0.7, roundy=0.6)
        v.capsule((10, 13), (4, 26), 2.2, TERRA)
        v.capsule((25, 13), (31, 26), 2.2, TERRA)
    im = A._vol_sprite(36, 66, b)
    d = ImageDraw.Draw(im)
    for y, c in ((36, TERRA[1]), (39, P.mix(TERRA[3], (40, 20, 30), 0.5)), (48, TERRA[1])):
        d.line([(5, y), (31, y)], fill=c)
    for x in range(7, 30, 6):                                               # painted wave band
        d.line([(x, 42), (x + 3, 44)], fill=P.mix(TERRA[0], (30, 20, 42), 0.4))
    return im


@lru_cache(None)
def big_loaf():
    im = A._vol_sprite(26, 14, lambda v: v.ellipse(13, 7, 12.5, 6.5, BREAD))
    return P.paint(im, [(x, 4 + (x // 4) % 2, BREAD[1]) for x in (7, 8, 12, 13, 17, 18)] +
                   [(6, 3, BREAD[4]), (7, 2, BREAD[4]), (8, 2, BREAD[4])])


@lru_cache(None)
def bread_basket():
    w, h = 72, 46
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    for k, (x, y) in enumerate(((16, 2), (34, 0), (50, 4), (24, 10), (44, 11))):
        im.alpha_composite(big_loaf(), (x - 4, y))
    v = P.Volume(w, h)
    v.ellipse(w / 2, 30, w / 2 - 1, 18, WICKER, clip=lambda x, y: y > 18)
    v.box(1, 17, w - 2, 21, WICKER, roundx=0.95, roundy=0.6)
    body = v.finish()
    d = ImageDraw.Draw(body)
    for y in range(24, h, 4):                                               # weave
        for x in range(4 + (y // 4) % 2 * 3, w - 4, 6):
            d.line([(x, y), (x + 3, y)], fill=WICKER[1])
    im.alpha_composite(body)
    return im


@lru_cache(None)
def crate_big(w=58, h=52):
    im = A._vol_sprite(w, h, lambda v: v.box(0, 0, w - 1, h - 1, P.WOOD, roundx=0.4, roundy=0.2))
    d = ImageDraw.Draw(im)
    for y in range(12, h, 12):
        d.line([(2, y), (w - 2, y)], fill=P.WOOD[1])
        d.line([(2, y + 1), (w - 2, y + 1)], fill=P.WOOD[3])
    d.line([(3, 3), (w - 4, h - 4)], fill=P.WOOD[1], width=2)
    for x, y in ((4, 4), (w - 5, 4), (4, h - 6), (w - 5, h - 6)):
        d.point((x, y), fill=STEEL[3])
    return im


@lru_cache(None)
def sack_big():
    def b(v):
        v.ellipse(20, 32, 19, 22, P.ramp((200, 170, 118)))
        v.box(13, 2, 26, 12, P.ramp((200, 170, 118)), roundx=0.8, roundy=0.4)
    sk = P.ramp((200, 170, 118))
    im = A._vol_sprite(40, 56, b)
    d = ImageDraw.Draw(im)
    d.line([(13, 12), (27, 12)], fill=sk[0], width=2)
    m = text_mask('$').repeat(2, 0).repeat(2, 1)
    for y, x in zip(*np.nonzero(m)):
        im.putpixel((18 + x, 22 + y), GOLD[2] + (255,))
    return im


@lru_cache(None)
def hydrant_big():
    def b(v):
        v.box(6, 12, 21, 50, RED, roundx=0.9, roundy=0.1)
        v.ellipse(13.5, 10, 9, 7, RED)
        v.ellipse(13.5, 3, 3, 2.5, RED)
        v.ellipse(3, 24, 3.4, 3.4, RED)
        v.ellipse(24, 24, 3.4, 3.4, RED)
        v.box(4, 16, 23, 19, RED, roundx=0.8, roundy=0.6)
    return A._vol_sprite(28, 52, b)


@lru_cache(None)
def planter():
    """A long street planter: a stone trough with a hedge and flowers, seen up close."""
    w, h = 104, 60
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    v = P.Volume(w, h)
    for k in range(9):
        v.ellipse(6 + k * 11.5, 20 + (k % 2) * 3, 10, 9, LEAF)
    hedge = v.finish()
    im.alpha_composite(hedge)
    d = ImageDraw.Draw(im)
    for k in range(10):
        fx, fy = 6 + int(hash01(k, 3) * (w - 12)), 12 + int(hash01(k, 4) * 12)
        col = (P.CAP[3], P.LEMON[3], (255, 255, 250), (200, 150, 250))[k % 4]
        d.ellipse([fx - 2, fy - 2, fx + 2, fy + 2], fill=col, outline=P.mix(col, (30, 20, 42), 0.5))
        d.point((fx, fy), fill=P.LEMON[4])
    trough = A._vol_sprite(w, 30, lambda v: v.box(0, 0, w - 1, 29, STONE, roundx=0.6, roundy=0.25))
    td = ImageDraw.Draw(trough)
    td.line([(2, 4), (w - 3, 4)], fill=STONE[4])
    im.alpha_composite(trough, (0, 30))
    return im


@lru_cache(None)
def shop_basket():
    """A red plastic shopping basket loaded with groceries."""
    w, h = 64, 48
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    im.alpha_composite(milk(), (12, 0))
    im.alpha_composite(snack_bag(1), (28, 2))
    im.alpha_composite(big_loaf(), (34, 10))
    body = A._vol_sprite(w, 30, lambda v: v.box(0, 0, w - 1, 29, BASKET_RED, roundx=0.7, roundy=0.2))
    d = ImageDraw.Draw(body)
    for y in range(6, 28, 6):
        for x in range(5, w - 5, 8):
            d.rectangle([x, y, x + 4, y + 2], fill=BASKET_RED[0])
    im.alpha_composite(body, (0, 18))
    hd = ImageDraw.Draw(im)
    hd.arc([8, 4, w - 8, 40], 180, 360, fill=BASKET_RED[1], width=3)
    return im


@lru_cache(None)
def register():
    """A chunky cash register with its price display."""
    w, h = 58, 44
    def b(v):
        v.box(0, 18, w - 1, h - 1, STEEL, roundx=0.6, roundy=0.2)
        v.box(8, 2, w - 9, 20, STEEL, roundx=0.6, roundy=0.3)
    im = A._vol_sprite(w, h, b)
    d = ImageDraw.Draw(im)
    d.rectangle([12, 5, w - 13, 16], fill=(20, 40, 30), outline=P.OUTLINE)
    P.shaded_text(im, '$4.00', w // 2 + 1, 11, P.ramp((120, 240, 140)), outline=None, shadow=None)
    for r in range(2):
        for c in range(5):
            d.rectangle([6 + c * 10, 24 + r * 8, 12 + c * 10, 29 + r * 8], fill=P.CLOTH[3 if (r + c) % 3 else 2],
                        outline=STEEL[0])
    return im


@lru_cache(None)
def mug_big():
    def b(v):
        v.box(0, 0, 25, 31, RED, roundx=0.9, roundy=0.12)
        v.capsule((25, 8), (31, 14), 2.4, RED)
        v.capsule((31, 14), (25, 22), 2.4, RED)
    im = A._vol_sprite(34, 32, b)
    d = ImageDraw.Draw(im)
    d.ellipse([2, 0, 24, 5], fill=P.WOOD[0], outline=RED[1])
    for x, y in ((7, 14), (8, 13), (12, 12), (13, 13), (16, 14)):
        d.point((x, y), fill=P.CLOTH[4])
    return im


@lru_cache(None)
def newspaper():
    w, h = 64, 30
    im = A._vol_sprite(w, h, lambda v: v.box(0, 0, w - 1, h - 1, P.CLOTH, roundx=0.4, roundy=0.3))
    d = ImageDraw.Draw(im)
    P.shaded_text(im, 'PRICES', 22, 7, INK_RED, outline=None, shadow=None)
    for y in range(13, h - 3, 3):
        d.line([(4, y), (36, y)], fill=INK[3])
    d.rectangle([40, 12, w - 5, h - 4], fill=P.CLOTH[1])
    d.line([(42, h - 7), (48, 19), (54, 21), (w - 7, 14)], fill=RED[2])    # a little rising price chart
    return im


@lru_cache(None)
def alarm_clock():
    def b(v):
        v.ellipse(16, 18, 14, 14, RED)
        v.ellipse(6, 4, 5, 4, RED)
        v.ellipse(26, 4, 5, 4, RED)
        v.capsule((8, 30), (5, 35), 1.6, RED)
        v.capsule((24, 30), (27, 35), 1.6, RED)
    im = A._vol_sprite(33, 36, b)
    d = ImageDraw.Draw(im)
    d.ellipse([7, 9, 25, 27], fill=P.CLOTH[3], outline=RED[1])
    d.line([(16, 18), (16, 12)], fill=INK[0]); d.line([(16, 18), (21, 20)], fill=INK[0])
    return im


@lru_cache(None)
def lamp():
    def b(v):
        v.box(10, 26, 13, 54, BRASS, roundx=0.9, roundy=0.05)
        v.ellipse(11.5, 56, 10, 4, BRASS)
    im = A._vol_sprite(24, 60, b)
    shade = A._vol_sprite(30, 24, lambda v: v.box(0, 0, 29, 23, P.ramp((246, 214, 150)), roundx=0.95, roundy=0.2))
    out = Image.new('RGBA', (30, 62), (0, 0, 0, 0))
    out.alpha_composite(im, (3, 2))
    out.alpha_composite(shade, (0, 0))
    return out


def grass_blades(layer, x0, x1, t, seed=0, tall=60):
    """Big grass blades right in front of the lens, swaying a little."""
    d = ImageDraw.Draw(layer)
    d.rectangle([x0, FG_CUT - 22, x1, FG_CUT], fill=LEAF[1] + (255,))     # the dense base of the clump
    for k in range(int((x1 - x0) / 6)):
        x = x0 + k * 6 + int(hash01(k, seed) * 4)
        h = int(tall * (0.55 + 0.45 * hash01(k, seed + 1)))
        top = max(FG_TOP, FG_CUT - h)
        lean = int(14 * (hash01(k, seed + 2) - 0.5) + 2 * math.sin(t * 1.6 + k * 0.7))
        col = LEAF[1 + int(hash01(k, seed + 3) * 3)]
        d.polygon([(x - 5, FG_CUT), (x + 5, FG_CUT), (x + lean + 1, top + 3), (x + lean, top)],
                  fill=col + (255,), outline=LEAF[0] + (255,))
        d.line([(x - 2, FG_CUT - 4), (x + lean, top + 3)], fill=LEAF[min(4, 2 + int(hash01(k, seed + 3) * 3))] + (255,))


@lru_cache(None)
def mushroom_big():
    def b(v):
        v.box(9, 14, 18, 36, P.CLOTH, roundx=0.85, roundy=0.1)
        v.ellipse(13.5, 13, 13, 11, SHROOM, clip=lambda x, y: y < 15)
    im = A._vol_sprite(28, 37, b)
    d = ImageDraw.Draw(im)
    for x, y, r in ((8, 7, 2), (17, 5, 2), (21, 10, 1.5)):
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 240))
    return im


def big_flower(layer, x, top, col, t, k=0):
    d = ImageDraw.Draw(layer)
    sway = int(2 * math.sin(t * 1.4 + k))
    d.line([(x, FG_CUT), (x + sway, top)], fill=LEAF[1] + (255,), width=2)
    d.ellipse([x + sway + 2, top + 14, x + sway + 10, top + 19], fill=LEAF[3] + (255,), outline=LEAF[0] + (255,))
    for a in range(6):
        px, py = x + sway + math.cos(a * math.pi / 3) * 5, top + math.sin(a * math.pi / 3) * 5
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=col + (255,), outline=P.mix(col, (30, 20, 42), 0.5) + (255,))
    d.ellipse([x + sway - 2, top - 2, x + sway + 2, top + 2], fill=P.LEMON[3] + (255,), outline=P.LEMON[0] + (255,))


# per scene: what is right in front of the camera
def fg_hook(img, t):
    near_ground(img)
    L = fg_layer()
    coin_heap(L, 26, 70, 40, 3)                                            # treasure spilling in from the left
    coin_heap(L, 168, 50, 30, 7)
    put(L, stanchion(), 66, FG_CUT + 4)                                     # a velvet-rope barrier across the vault
    put(L, stanchion(), 136, FG_CUT + 8)
    velvet_rope(L, 72, 132, 250, 14)
    fg_composite(img, L)
    sparkles(img, t, [(22, 256), (172, 268)])


def fg_rome(img, t):
    near_ground(img)
    L = fg_layer()
    put(L, amphora_big(), 16, FG_CUT)
    put(L, amphora_big(), 44, FG_CUT + 14)
    put(L, bread_basket(), 146, FG_CUT - 4)
    fg_composite(img, L)


def fg_mint(img, t):
    near_ground(img)
    L = fg_layer()
    put(L, crate_big(), 22, FG_CUT)
    put(L, sack_big(), 64, FG_CUT + 6)
    coin_heap(L, 150, 64, 36, 5)
    fg_composite(img, L)
    sparkles(img, t, [(150, 262)])


def fg_today(img, t):
    near_ground(img)
    L = fg_layer()
    put(L, hydrant_big(), 20, FG_CUT - 6)
    put(L, planter(), 128, FG_CUT)
    fg_composite(img, L)


def fg_snack(img, t):
    near_ground(img, 0.2)
    L = fg_layer()
    edge = A._vol_sprite(W + 4, 48, lambda v: v.box(0, 0, W + 3, 47, P.WOOD, roundx=0.2, roundy=0.5))
    L.alpha_composite(edge, (-3, 276))                                      # the near edge of the checkout counter
    put(L, shop_basket(), 38, 282)
    put(L, register(), 146, 282)
    fg_composite(img, L)


def fg_years(img, t):
    near_ground(img)
    L = fg_layer()
    top = A._vol_sprite(W + 4, 40, lambda v: v.box(0, 0, W + 3, 39, P.WOOD, roundx=0.2, roundy=0.6))
    L.alpha_composite(top, (-3, 270))                                       # the kitchen table, right under the lens
    put(L, mug_big(), 34, 274)
    put(L, newspaper(), 128, 276)
    fg_composite(img, L)
    if t < TL.FLIP[1] + 1:                                                  # steam off the mug
        d = ImageDraw.Draw(img)
        for i in range(3):
            ph = (t * 0.8 + i * 0.33) % 1
            d.point((30 + i * 4 + int(2 * math.sin(t * 3 + i)), 238 + int((1 - ph) * 4) + 0), fill=(236, 236, 246))


def fg_mattress(img, t):
    near_ground(img)
    L = fg_layer()
    put(L, A._vol_sprite(62, 50, lambda v: v.box(0, 0, 61, 49, P.WOOD, roundx=0.4, roundy=0.3)), 150, FG_CUT + 20)
    ring = TL.MELTS <= t < TL.MELTS + 1.5
    clk = alarm_clock()
    put(L, clk, 146 + (int(t * 30) % 2 if ring else 0), FG_CUT - 30)       # the alarm rings as the cash melts
    put(L, sack_big(), 22, FG_CUT + 10)
    fg_composite(img, L)


def fg_cta(img, t):
    near_ground(img, 0.22)
    L = fg_layer()
    grass_blades(L, -6, 58, t, 1, 72)
    grass_blades(L, 128, 188, t, 5, 64)
    put(L, mushroom_big(), 150, FG_CUT - 10)
    big_flower(L, 30, 246, P.CAP[3], t, 0)
    big_flower(L, 168, 252, (255, 255, 250), t, 2)
    fg_composite(img, L, 0.16)


FOREGROUND = {'hook': fg_hook, 'rome': fg_rome, 'bakery': fg_rome, 'mint': fg_mint, 'ask': fg_mint, 'today': fg_today,
              'snack': fg_snack, 'years': fg_years, 'mattress': fg_mattress, 'cta': fg_cta}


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
# Shots: (start, pixel size, focus x, focus y, move duration), same rules as the crash and traders Shorts:
# 6 is the full wide shot, 12 a 2x close-up; only the short snap between shots passes in-between sizes.
CAM = [
    (0.00, 6, 90, 140, 0), (TL.STACK_20, 7, 84, 156, 0.2), (3.6, 6, 90, 140, 0.3),
    (5.35, 6, 90, 140, 0), (TL.CUTAWAY, 7, 78, 128, 0.25), (TL.PAY - 0.1, 6, 90, 140, 0.3),
    (11.66, 6, 90, 140, 0), (TL.SHAVE[0], 7, 90, 150, 0.25), (TL.MELT, 7, 94, 146, 0.4), (TL.TWICE, 6, 90, 140, 0.25),
    (19.95, 12, 92, 176, 0),
    (23.15, 6, 90, 140, 0), (TL.SIGN_FLIP - 0.2, 10, 74, 150, 0.2), (TL.INFLATION, 8, 60, 160, 0.25),
    (32.40, 6, 90, 140, 0), (TL.PRICES_UP - 0.1, 7, 92, 152, 0.25),
    (39.75, 6, 90, 140, 0), (TL.SHRINK[0] - 0.15, 9, 88, 156, 0.2), (TL.SNEAKY, 8, 84, 160, 0.25),
    (44.15, 8, 88, 146, 0),
    (48.65, 6, 90, 140, 0), (TL.MELTS, 7, 86, 152, 0.4),
    (52.45, 6, 90, 140, 0), (TL.FOLLOW, 8, 100, 160, 0.25),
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
    name = scene_at(t)
    SCENE_FN[name](img, t)
    FOREGROUND[name](img, t)
    full = Image.new('RGB', (W, H))
    row = np.array(img)[0]
    cols, counts = np.unique(row, axis=0, return_counts=True)
    full.paste(tuple(int(v) for v in cols[counts.argmax()]), (0, 0, W, SHIFT))   # sky colour above the scene
    full.paste(img.crop((0, 0, W, H - SHIFT)), (0, SHIFT))
    dx, dy = shake_offset(t, fi)
    if dx or dy:
        full = ImageChops.offset(full, dx, dy)
    big = shoot(np.array(full), *camera_at(t))
    under = big[::6, ::6].copy()                                  # the wipe is drawn over what the camera sees
    over = Image.fromarray(under)
    wipe(over, t)
    over = np.array(over)
    m = (over != under).any(-1).repeat(6, 0).repeat(6, 1)
    big[m] = over.repeat(6, 0).repeat(6, 1)[m]
    return big
