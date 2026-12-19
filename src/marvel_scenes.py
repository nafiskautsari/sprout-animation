"""Marvel Went Broke Before Doomsday: every scene of the Short, painted style, Sprout hosting.

Render with  python src/render.py --video marvel_broke --style painted --mascot sprout
Timings live in marvel_timeline.py; the story, costumes and fact check are in scripts/marvel_broke/SCRIPT.md.

No superheroes appear: real names are spoken and written as plain text only. Baron Vault (villain.py) plays the debt.
Coordinates are scene coordinates: the finished frame shows them SHIFT px lower, so captions sit at about y 208-226.
"""
import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

import painted as P
import painted_assets as A
import sprout
import villain
import inflation_scenes as IS
from pixel import W, H, FPS, hash01, prog, lerp, ease_out, ease_in, ease_io, back_out, clamp, blit, text_mask
import marvel_timeline as TL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VO = os.path.join(ROOT, 'voice-over', 'vo-marvel-broke-paced.mp3')
SHIFT, FEET, GY = 18, 198, 182                 # GY = where walls meet the pavement or floor
_FRAME = [0]
INK, INK_RED, GOLD, STEEL, RED, GREEN = IS.INK, IS.INK_RED, IS.GOLD, IS.STEEL, P.CAP, P.MONEY
INK_GREEN = A.ramp((30, 108, 60), cool=(10, 50, 40), warm=(60, 140, 80))
PAPER = P.ramp((238, 228, 200))
CARD = P.ramp((206, 152, 98), cool=(92, 48, 56))
BRICK = P.ramp((150, 84, 92), cool=(40, 24, 64))
PLUM = P.ramp((104, 72, 138), cool=(30, 20, 60))
SKIN = P.ramp((248, 206, 168))
NIGHT = [(20, 20, 58), (26, 28, 74), (34, 38, 92), (46, 50, 112), (64, 64, 132), (90, 80, 150), (122, 98, 160)]
DOOM = [(24, 12, 34), (44, 16, 44), (72, 20, 50), (106, 26, 52), (142, 36, 52), (178, 54, 54), (208, 84, 60)]
plate, sparkles = IS.plate, IS.sparkles


# ---------------------------------------------------------------- characters
@lru_cache(None)
def _talk():
    return sprout.mouth_track(VO, FPS)


def level(t):
    tr = _talk()
    return tr[_FRAME[0]] if _FRAME[0] < len(tr) else 0


def double(im):
    """Twice the size on the normal pixel grid: Scale2x rounds the corners, so no chunky 2x pixels."""
    a = np.array(im)
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)))
    up, dn, lf, rt = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    eq = lambda m, n: (m == n).all(-1)
    out = a.repeat(2, 0).repeat(2, 1)
    for i, j, m, n, o1, o2 in ((0, 0, up, lf, rt, dn), (0, 1, up, rt, lf, dn), (1, 0, dn, lf, rt, up), (1, 1, dn, rt, lf, up)):
        c = (eq(m, n) & ~eq(m, o1) & ~eq(n, o2))[..., None]
        out[i::2, j::2] = np.where(c, m, a)
    return Image.fromarray(out, 'RGBA')


def host(img, t, mood='idle', pose='stand', x=90, y=FEET, outfit=None, flip=False, ground=True, big=False):
    """Sprout, lip-synced to the VO (except while Baron Vault speaks)."""
    a = int(t * 7)
    talk = 0 if TL.BARON_SAYS[0] <= t < TL.BARON_SAYS[1] else level(t)
    spr = sprout.painted_sprite(mood, pose, a, talk=talk, blink=a % 22 == 0, outfit=outfit, signs=False)
    spr = spr.crop((0, 0, spr.width, 39))
    return blit(img, double(spr) if big else spr, x, y, flip=flip, ground=ground)


def baron(img, t, x, y, speak=False, ground=False, **kw):
    """Baron Vault, x = middle, y = boots."""
    mouth = ('shut', 'half', 'open')[level(t)] if speak else 'shut'
    if speak and level(t) == 2 and int(t * 10) % 3 == 0:
        mouth = 'wide'
    kw.setdefault('eyes', 'dim' if int(t * 8) % 29 == 0 else 'on')
    kw.setdefault('look', 'green')
    kw['arms'] = round(kw.get('arms', 0) * 10) / 10
    spr = villain.painted_sprite(mouth, sway=(0, 1, 0, -1)[int(t * 3) % 4], **kw)
    if ground:
        P.local_shadow(img, x + 3, y - 4, 92, 6)
    img.paste(spr, (int(x - spr.width // 2), int(y + 4 - spr.height)), spr)


# ---------------------------------------------------------------- shared painting helpers
def bands(w, h, stops, y1):
    """Banded, dithered sky or wall, as an array."""
    s = np.array(stops, np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    b = np.clip(yy / y1, 0, 0.999) * len(stops)
    i = b.astype(int)
    return s[np.clip(i + ((b - i > 0.86) & ((xx + yy) % 2 == 0)), 0, len(stops) - 1)].copy()


def tint(img, col, q):
    """Multiply the picture by a colour, by amount q (dims or warms a whole room)."""
    if q > 0:
        a = np.array(img).astype(np.float32)
        img.paste(Image.fromarray((a * (1 - q) + a * np.array(col, np.float32) / 255 * q).astype(np.uint8)))


def glow(img, cx, cy, rx, ry, col, strength):
    """Stepped round glow: light, never an outline."""
    if strength <= 0:
        return
    a = np.array(img).astype(np.float32)
    yy, xx = np.mgrid[0:img.height, 0:img.width] + 0.5
    r = np.hypot((xx - cx) / rx, (yy - cy) / ry)
    m = np.select([r < 0.4, r < 0.6, r < 0.8, r < 1], [0.55, 0.36, 0.2, 0.09], 0)[..., None] * strength
    img.paste(Image.fromarray((a * (1 - m) + np.array(col) * m).astype(np.uint8)))


def brick(a, x0, y0, x1, y1, r):
    """Textured brick wall painted into array a, lit from the top-left."""
    for row, y in enumerate(range(y0, y1, 5)):
        for k, x in enumerate(range(x0 - (row % 2) * 5, x1, 10)):
            xa, xb, yb = max(x, x0), min(x + 10, x1), min(y + 5, y1)
            if xa >= xb:
                continue
            a[y:yb, xa:xb] = r[2] if hash01(k + row * 37, x0) > 0.25 else P.mix(r[1], r[2], 0.4)
            a[y, xa:xb] = P.mix(r[2], r[3], 0.6)
            a[yb - 1, xa:xb] = r[1]
            a[y:yb, xb - 1] = r[1]


def text(img, s, cx, cy, r=INK, scale=1):
    """Ink text on a light surface, centred."""
    P.shaded_text(img, s, int(cx), int(cy) + 1, r, scale=scale, outline=None, shadow=None)


def label(img, s, cx, cy, scale=1, r=INK, pad=3):
    """Plain text on a cream sign plate."""
    h, w = text_mask(s).shape
    w, h = w * scale, h * scale
    x0, y0 = int(cx - w / 2) - pad - 1, int(cy - h / 2) - pad - 1
    plate(img, x0, y0, x0 + w + 2 * pad + 1, y0 + h + 2 * pad + 1)
    text(img, s, x0 + pad + 1 + w // 2, y0 + pad + 1 + h // 2, r, scale)


@lru_cache(None)
def coin(r=4):
    return IS.face_coin(r)


@lru_cache(None)
def heap(w, h, seed=0):
    """A mound of separately drawn gold coins, w x (h + 8)."""
    a = np.zeros((h + 8, w, 4), np.uint8)
    top = lambda x: h * (1 - clamp(1 - (2 * x / w - 1) ** 2) ** 0.7)
    for x in range(w):
        a[int(top(x)) + 6:, x] = GOLD[1] + (255,)
    im = Image.fromarray(a, 'RGBA')
    pts = []
    for y in range(0, h + 8, 5):
        for x in range(3, w - 2, 6):
            px, py = x + int(hash01(x, y + seed) * 4) - 2, y + int(hash01(x, y + seed + 9) * 3)
            if py >= top(clamp(px, 0, w - 1)) + 3:
                pts.append((py, px))
    for y, x in sorted(pts):
        c = coin(4 if hash01(x + seed, y) > 0.3 else 3)
        im.alpha_composite(c, (int(clamp(x - c.width // 2, 0, w - c.width)), int(clamp(y - 4, 0, h + 8 - c.height))))
    return im


# ---------------------------------------------------------------- the street (shots 1, 2 and 9)
WW = 360                                                # the street is two screens wide
SHOP = (200, 98, 340)                                   # x0, roof, x1
TOWERS = [(-6, 34, 96), (30, 26, 66), (54, 30, 112), (88, 24, 78), (116, 32, 100), (150, 26, 70), (172, 28, 108), (196, 34, 84),
          (228, 24, 116), (250, 32, 92), (284, 26, 120), (306, 30, 80), (334, 30, 104)]


@lru_cache(None)
def street_back(doom=False):
    a = bands(WW, H, DOOM if doom else NIGHT, GY)
    for k in range(60 if not doom else 0):                                      # stars
        a[int(hash01(k, 2) * 80), int(hash01(k, 1) * WW)] = (190, 200, 240) if k % 3 else (250, 244, 214)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for n, (x, w, h) in enumerate(TOWERS):
        r = P.ramp((84, 34, 62) if doom else (58, 54, 110), cool=(22, 14, 46))
        top = GY - h
        d.rectangle([x, top, x + w - 1, GY], fill=r[1])
        d.rectangle([x, top, x + 1, GY], fill=r[2])
        d.rectangle([x + w - 4, top, x + w - 1, GY], fill=r[0])
        d.line([(x, top), (x + w - 1, top)], fill=r[3])
        for gy in range(top + 5, GY - 6, 8):
            for gx in range(x + 4, x + w - 6, 6):
                q = hash01(gx * 3 + n, gy)
                d.rectangle([gx, gy, gx + 1, gy + 2], fill=(226, 178, 110) if q > 0.72 else r[0])
    return img


def comic(img, x, y, k, dim=False, w=11, h=15):
    """A comic book: abstract cover (shapes only, never a figure)."""
    r = (RED, P.SHIRT, P.LEMON, GREEN, A.PURPLE, P.ramp((240, 134, 60)), P.ramp((60, 176, 190)))[k % 7]
    r2 = (P.LEMON, P.LEMON, RED, P.CLOTH, P.LEMON, P.SHIRT, P.CLOTH)[k % 7]
    c = lambda q: P.mix(q, (30, 30, 70), 0.6) if dim else q
    d = ImageDraw.Draw(img)
    d.rectangle([x, y, x + w, y + h], fill=c(r[2]), outline=c(r[0]))
    d.rectangle([x + 1, y + 1, x + w - 1, y + 3], fill=c(r2[3]))
    d.line([(x + 1, y + 1), (x + 1, y + h - 1)], fill=c(r[3]))
    cx, cy, s = x + w // 2, y + h // 2 + 2, k % 3
    if s == 0:
        d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=c(r2[2]))
        d.point((cx - 1, cy - 1), fill=c(r2[4]))
    elif s == 1:
        d.line([(cx + 2, cy - 4), (cx - 2, cy), (cx + 2, cy), (cx - 2, cy + 4)], fill=c(r2[3]))
    else:
        d.polygon([(cx - 4, cy + 4), (cx, cy - 4), (cx + 4, cy + 4)], fill=c(r2[2]))


def doom_poster(img, x0, y0):
    """The film's poster, our own design: plain title over a green doomsday clock and a dark city.
    Deliberately nothing from the real one (no figure, pose, logo or lettering)."""
    w, h = 58, 69
    x1, y1, cx, cy = x0 + w - 1, y0 + h - 1, x0 + w // 2, y0 + 37
    yy, xx = np.mgrid[0:h - 6, 0:w - 6]
    r = np.hypot(xx - (cx - x0 - 3), yy - (cy - y0 - 3)) + ((xx + yy) % 2) * 1.2
    ramp = np.array([(120, 214, 110), (70, 168, 88), (36, 118, 74), (20, 76, 60), (14, 46, 48), (12, 28, 38)], np.uint8)
    art = Image.fromarray(ramp[np.clip((r - 13) / 4.6, 0, 5).astype(int)])
    d = ImageDraw.Draw(img)
    d.rectangle([x0, y0, x1, y1], fill=GOLD[2], outline=P.OUTLINE)                 # gilt frame
    d.line([(x0 + 1, y0 + 1), (x1 - 1, y0 + 1)], fill=GOLD[4])
    d.line([(x0 + 1, y0 + 1), (x0 + 1, y1 - 1)], fill=GOLD[4])
    d.line([(x1 - 1, y0 + 2), (x1 - 1, y1 - 1)], fill=GOLD[0])
    img.paste(art, (x0 + 3, y0 + 3))
    for k, bh in enumerate((20, 27, 16, 24, 13, 13, 22, 15, 28, 19, 23)):          # city silhouette
        bx = x0 + 3 + k * 5
        d.rectangle([bx, y1 - 2 - bh, min(bx + 4, x1 - 3), y1 - 3], fill=(10, 18, 30))
        d.line([(bx, y1 - 2 - bh), (min(bx + 4, x1 - 3), y1 - 2 - bh)], fill=(40, 104, 76))
    d.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], fill=(14, 40, 42))             # clock: rim, lit face, ticks
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(96, 190, 100))
    d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(176, 236, 140))
    d.ellipse([cx - 9, cy - 9, cx + 5, cy + 5], fill=(216, 250, 176))
    for k in range(12):
        q = k * math.pi / 6
        d.point((round(cx + 8.4 * math.sin(q)), round(cy - 8.4 * math.cos(q))), fill=(20, 60, 50))
    d.line([(cx, cy), (cx, cy - 7)], fill=(14, 30, 36), width=2)                   # almost midnight
    d.line([(cx, cy), (cx - 3, cy - 4)], fill=(14, 30, 36), width=2)
    for s, y in (('AVENGERS', y0 + 9), ('DOOMSDAY', y0 + 18)):
        P.shaded_text(img, s, cx, y, P.CLOTH if y < y0 + 12 else P.LEMON, scale=1)


def paint_cinema(img):
    """Cornice, name, marquee and glowing lobby."""
    d, r = ImageDraw.Draw(img), PLUM
    d.rectangle([4, 46, 174, 53], fill=r[2], outline=P.OUTLINE)
    d.line([(5, 47), (173, 47)], fill=r[4])
    for x in (12, 160):
        d.rectangle([x, 54, x + 6, GY], fill=r[2])
        d.line([(x, 54), (x, GY)], fill=r[4])
        d.line([(x + 6, 54), (x + 6, GY)], fill=r[0])
    P.shaded_text(img, 'CINEMA', 90, 67, P.LEMON, scale=2)
    d.rectangle([22, 80, 158, 110], fill=RED[2], outline=P.OUTLINE)
    d.rectangle([23, 81, 157, 82], fill=RED[4])
    d.rectangle([23, 108, 157, 109], fill=RED[0])
    plate(img, 30, 86, 150, 104)
    text(img, 'SOLD OUT', 90, 95, INK_RED, 2)
    d.rectangle([34, 118, 146, GY - 1], fill=GOLD[3], outline=P.OUTLINE)
    for y in range(119, GY - 1):                                                 # warm lobby light, brightest at the top
        d.line([(35, y), (145, y)], fill=P.mix((255, 226, 150), (222, 134, 86), prog(y, 119, GY)))
    for x in (62, 90, 118):
        d.rectangle([x - 1, 118, x + 1, GY - 1], fill=GOLD[1])
        d.line([(x - 1, 118), (x - 1, GY - 1)], fill=GOLD[3])
    d.rectangle([34, 148, 146, 150], fill=GOLD[1])
    d.line([(34, 148), (146, 148)], fill=GOLD[4])
    doom_poster(img, 61, 112)


def paint_shop(img, lit):
    """Roof edge, sign, striped awning, comics in the window, wooden door."""
    d, r = ImageDraw.Draw(img), BRICK
    x0, roof, x1 = SHOP
    d.rectangle([x0 - 4, roof - 5, x1 + 3, roof + 2], fill=r[2], outline=P.OUTLINE)
    d.line([(x0 - 3, roof - 4), (x1 + 2, roof - 4)], fill=r[4])
    plate(img, x0 + 24, roof + 5, x1 - 24, roof + 19)
    text(img, 'MARVEL COMICS', (x0 + x1) // 2, roof + 12)
    y = roof + 23
    for k, x in enumerate(range(x0 + 4, x1 - 5, 8)):
        s = P.SHIRT if k % 2 == 0 else P.CLOTH
        xb = min(x + 7, x1 - 5)
        d.ellipse([x, y + 6, xb, y + 11], fill=s[1])
        d.rectangle([x, y, xb, y + 8], fill=s[2])
        d.line([(x, y), (xb, y)], fill=s[4])
        d.line([(x, y + 7), (xb, y + 7)], fill=s[1])
    wx0, wy0, wx1, wy1 = x0 + 8, roof + 38, x0 + 80, GY - 10
    d.rectangle([wx0 - 2, wy0 - 2, wx1 + 2, wy1 + 2], fill=P.WOOD[2], outline=P.OUTLINE)
    for y in range(wy0, wy1 + 1):
        q = prog(y, wy0, wy1)
        d.line([(wx0, y), (wx1, y)], fill=P.mix((255, 222, 140), (236, 160, 96), q) if lit else P.mix((52, 54, 104), (34, 32, 72), q))
    for k in range(5):
        comic(img, wx0 + 4 + k * 14, wy1 - 17, k + 3, dim=not lit)
    d.line([(wx0 + 3, wy0 + 12), (wx0 + 13, wy0 + 2)], fill=(255, 250, 226) if lit else (96, 100, 150))
    dx0, dx1 = x0 + 90, x0 + 132
    d.rectangle([dx0 - 2, roof + 36, dx1 + 2, GY - 1], fill=P.WOOD[1], outline=P.OUTLINE)
    d.rectangle([dx0, roof + 38, dx1, GY - 1], fill=P.WOOD[2])
    d.line([(dx0, roof + 38), (dx0, GY - 1)], fill=P.WOOD[3])
    d.rectangle([dx0 + 4, roof + 42, dx1 - 4, roof + 64], fill=(252, 206, 124) if lit else (44, 44, 90), outline=P.WOOD[0])
    d.ellipse([dx1 - 6, roof + 69, dx1 - 3, roof + 72], fill=GOLD[3], outline=P.WOOD[0])


@lru_cache(None)
def street_front(lit=True):
    """Cinema, comic shop, lamp post and pavement on a transparent sky. lit = the shop's lights."""
    rgb = np.zeros((H, WW, 3), np.uint8)
    solid = np.zeros((H, WW), bool)
    for y in range(GY, H):                                                       # pavement, kerb, road
        rgb[y] = P.mix((112, 104, 146), (84, 78, 124), prog(y, GY, 206)) if y < 206 else P.mix((46, 42, 78), (30, 26, 56), prog(y, 208, 290))
    for x in range(0, WW, 26):
        for y in range(GY, 206):
            rgb[y, min(WW - 1, x + (y - GY) // 3)] = (78, 72, 118)
    rgb[GY] = (60, 52, 96)
    rgb[204:206] = (150, 142, 178)
    rgb[206:209] = (40, 34, 68)
    x0, roof, x1 = SHOP
    brick(rgb, 8, 52, 170, GY, PLUM)
    brick(rgb, x0, roof, x1, GY, BRICK)
    solid[GY:] = solid[52:GY, 8:170] = solid[roof:GY, x0:x1] = True
    img = Image.fromarray(np.dstack([rgb, solid.astype(np.uint8) * 255]), 'RGBA')
    paint_cinema(img)
    paint_shop(img, lit)
    if not lit:
        a = np.array(img).astype(np.float32)
        a[roof - 5:GY, x0 - 4:x1 + 4, :3] *= np.array([0.60, 0.62, 0.84])
        img = Image.fromarray(a.astype(np.uint8), 'RGBA')
    d = ImageDraw.Draw(img)                                                       # lamp post in the gap
    d.rectangle([184, 58, 187, GY + 6], fill=STEEL[1])
    d.line([(184, 58), (184, GY + 6)], fill=STEEL[3])
    d.rectangle([181, GY + 2, 190, GY + 7], fill=STEEL[1], outline=P.OUTLINE)
    d.ellipse([180, 47, 191, 58], fill=(255, 236, 170), outline=P.OUTLINE)
    d.ellipse([182, 49, 186, 53], fill=(255, 252, 226))
    return img


def door_sign(img, x, y, t, t0):
    """OPEN flips to CLOSED at t0, then swings a little."""
    q = prog(t, t0, t0 + 0.3)
    sway = round(1.6 * math.sin((t - t0) * 7) * math.exp(-(t - t0) * 1.1)) if t > t0 + 0.3 else 0
    half = max(1, round(6 * abs(math.cos(q * math.pi))))
    d = ImageDraw.Draw(img)
    for s in (-12, 12):
        d.line([(x, y - 10), (x + s + sway, y - half)], fill=(230, 222, 236))
    plate(img, x - 20 + sway, y - half, x + 20 + sway, y + half)
    if half >= 5:
        text(img, 'CLOSED' if q > 0.5 else 'OPEN', x + sway, y, INK_RED if q > 0.5 else INK_GREEN)


def bulbs(img, x0, x1, ys, t):
    d = ImageDraw.Draw(img)
    for k, x in enumerate(range(x0, x1, 8)):                                     # marquee bulbs chase
        for y in ys:
            if 0 <= x < W:
                d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=(255, 250, 214) if (k + int(t * 4)) % 3 else (250, 190, 90))


def street(t, off, lit, doom=0.0, behind=None, year=True):
    """One screen of the street at horizontal offset off; behind(img) draws between skyline and shops."""
    off = int(round(off))
    far = int(off * 0.5)                                                         # the skyline scrolls slower: depth
    img = street_back().crop((far, 0, far + W, H))
    if doom:
        img = Image.blend(img, street_back(True).crop((far, 0, far + W, H)), doom)
    if behind:
        behind(img)
    fr = street_front(lit).crop((off, 0, off + W, H))
    img.paste(fr, (0, 0), fr)
    bulbs(img, 26 - off, 158 - off, (83, 107), t)
    lx = 186 - off
    if -40 < lx < W + 24:
        glow(img, lx, 53, 24, 22, (255, 232, 160), 0.6)
        if year:
            plate(img, lx + 3, 66, lx + 33, 79)
            text(img, '1996', lx + 18, 72)
    if lit:
        glow(img, 248 - off, GY + 4, 62, 14, (255, 210, 120), 0.6)
    return img


def s_street(img, t):
    e = ease_io(prog(t, *TL.WALK))
    off = lerp(0, 180, e)
    lit = t < TL.LIGHTS_OFF or (t < TL.LIGHTS_OFF + 0.22 and int(t * 15) % 2 == 0)
    img.paste(street(t, off, lit))
    glow(img, 90 - off, GY + 6, 80, 16, (255, 214, 130), 0.7)
    for k, x in enumerate((18, 52, 128, 162)):                                    # the queue
        cheer = int(t * 2 + k) % 4 == 0 and t < 3
        blit(img, A.crowd_person((3, 5, 8, 11)[k], pose='cheer' if cheer else 'idle', face='happy').hi, x - off, 190 + k % 2, ground=True)
    door_sign(img, 311 - off, 151, t, TL.CLOSED)
    x = lerp(90, 246, e) - off
    if t < TL.WALK[0]:
        host(img, t, 'happy', 'wave' if t < 1.9 else 'stand', x)
    elif t < TL.WALK[1]:
        host(img, t, 'think', 'walk', x)
    else:
        host(img, t, 'idle' if t < TL.LIGHTS_OFF else 'shock' if t < TL.CLOSED + 0.5 else 'sad', 'stand', x)


def debt_bill(img, x0, y0, q):
    """The long paper bill: unrolls from under the shop sign to the pavement."""
    y1, x1 = int(lerp(y0 + 8, 190, q)), x0 + 74
    cx = (x0 + x1) // 2
    d = ImageDraw.Draw(img)
    d.rectangle([x0 + 2, y0 + 2, x1 + 3, y1 + 2], fill=(24, 18, 48))
    d.rectangle([x0, y0, x1, y1], fill=PAPER[3], outline=P.OUTLINE)
    d.line([(x0 + 1, y0 + 1), (x0 + 1, y1 - 1)], fill=PAPER[4])
    d.line([(x1 - 1, y0 + 1), (x1 - 1, y1 - 1)], fill=PAPER[1])
    ink = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    text(ink, 'DEBT', cx, y0 + 12, INK, 2)
    f = ImageDraw.Draw(ink)
    f.line([(x0 + 6, y0 + 24), (x1 - 6, y0 + 24)], fill=PAPER[0] + (255,))
    text(ink, '$700M', cx, y0 + 36, INK_RED, 2)
    for k in range(3):
        f.line([(x0 + 8, y0 + 51 + k * 5), (x1 - (10, 24, 16)[k], y0 + 51 + k * 5)], fill=PAPER[1] + (255,))
    cut = ink.crop((0, 0, W, max(y0 + 1, y1 - 2)))                                # only what is already unrolled
    img.paste(cut, (0, 0), cut)
    v = A._vol_sprite(78, 7, lambda v: v.box(0, 0, 77, 6, PAPER, roundx=0.1, roundy=0.95))
    img.paste(v, (x0 - 3, y1 - 4), v)


def s_debt(img, t):
    up = back_out(prog(t, *TL.RISE), 1.1)

    def behind(im):
        if up > 0:
            talk = TL.BARON_SAYS[0] <= t < TL.BARON_SAYS[1]
            arms = ease_out(prog(t, 14.1, 14.4)) * (1 - ease_io(prog(t, 15.3, 15.8)))
            baron(im, t, 98, lerp(260, 156, up), speak=talk, arms=arms, **({'eyes': 'blaze'} if talk else {}))
    img.paste(street(t, 180, False, ease_io(prog(t, *TL.RISE)), behind))
    door_sign(img, 131, 151, t, TL.CLOSED)
    if t >= TL.UNROLL[0]:
        debt_bill(img, 27, 118, ease_out(prog(t, *TL.UNROLL)))
    trem = (_FRAME[0] // 2) % 2 if TL.RISE[0] < t < TL.BARON_SAYS[1] else 0
    host(img, t, 'shock' if t >= TL.UNROLL[0] + 0.2 else 'sad', 'clutch' if t > TL.RISE[0] + 0.2 else 'stand',
         lerp(66, 130, ease_io(prog(t, 8.6, 9.6))) + trem)


# ---------------------------------------------------------------- inside the comic shop (shots 3, 6 and 8)
COUNTER = 140                                           # counter top
FLOOR_Y = 203                                           # Sprout stands in front of the counter


@lru_cache(None)
def shop_room():
    wall = [(92, 74, 130), (104, 82, 138), (118, 92, 144), (132, 102, 148), (144, 112, 150)]
    img = Image.fromarray(bands(W, H, wall, GY))
    d = ImageDraw.Draw(img)
    for x in range(0, W, 12):                                                     # faint wallpaper stripes
        for y in range(3, GY, 3):
            d.point((x, y), fill=(160, 126, 166))
    for y0 in range(GY, H, 10):                                                   # floorboards
        d.rectangle([0, y0, W, y0 + 9], fill=P.mix(P.WOOD[2], P.WOOD[1], prog(y0, GY, 260)))
        d.line([(0, y0), (W, y0)], fill=P.WOOD[1])
        for x in range(int(hash01(y0, 3) * 50), W, 56):
            d.line([(x, y0), (x, y0 + 9)], fill=P.WOOD[1])
    for x0, off in ((1, 0), (146, 3)):                                            # comic shelves left and right
        d.rectangle([x0, 30, x0 + 32, GY - 4], fill=P.WOOD[0], outline=P.OUTLINE)
        for s in range(5):
            y = 34 + s * 24
            d.rectangle([x0 + 2, y, x0 + 30, y + 18], fill=(58, 34, 58))
            for k in range(2):
                comic(img, x0 + 3 + k * 14, y + 2, s * 2 + k + off)
            d.rectangle([x0, y + 18, x0 + 32, y + 21], fill=P.WOOD[2])
            d.line([(x0, y + 18), (x0 + 32, y + 18)], fill=P.WOOD[4])
    return img


@lru_cache(None)
def cork_room():
    img = shop_room().copy()
    d = ImageDraw.Draw(img)
    d.rectangle([38, 26, 142, 96], fill=P.WOOD[2], outline=P.OUTLINE)
    d.line([(39, 27), (141, 27)], fill=P.WOOD[4])
    d.rectangle([42, 30, 138, 92], fill=(196, 142, 92))
    d.line([(42, 92), (42, 30), (138, 30)], fill=P.WOOD[1])
    for k in range(90):
        d.point((44 + int(hash01(k, 5) * 92), 32 + int(hash01(k, 6) * 58)), fill=(168, 114, 76) if k % 2 else (218, 168, 116))
    return img


@lru_cache(None)
def counter():
    im = A._vol_sprite(W + 8, 48, lambda v: (v.box(0, 6, W + 7, 47, P.WOOD, roundx=0.05, roundy=0.35),
                                             v.box(0, 0, W + 7, 6, P.WOOD, roundx=0.05, roundy=0.9)))
    d = ImageDraw.Draw(im)
    for x in range(14, W, 30):
        d.rectangle([x, 13, x + 23, 41], outline=P.WOOD[1])
        d.line([(x + 1, 41), (x + 23, 41), (x + 23, 14)], fill=P.WOOD[3])
    return im


def put_counter(img):
    P.local_shadow(img, 90, COUNTER + 48, 210, 4)
    img.paste(counter(), (-5, COUNTER - 1), counter())


@lru_cache(None)
def box(name, opened=False):
    """A sealed cardboard box with a plain name plate."""
    w = text_mask(name).shape[1] + 9

    def b(v):
        if opened:                                                                # flaps folded out
            v.box(0, 4, w // 2 - 8, 8, CARD, roundx=0.3, roundy=0.8)
            v.box(w // 2 + 8, 4, w - 1, 8, CARD, roundx=0.3, roundy=0.8)
        else:
            v.box(1, 2, w - 2, 9, CARD, roundx=0.1, roundy=0.2)
        v.box(0, 9, w - 1, 35, CARD, roundx=0.25, roundy=0.35)
    im = A._vol_sprite(w, 36, b)
    d = ImageDraw.Draw(im)
    c = w // 2 + 1
    if opened:
        d.rectangle([4, 8, w - 3, 11], fill=(255, 244, 186))
        d.line([(4, 8), (w - 3, 8)], fill=(255, 254, 236))
    else:
        d.line([(3, 3), (w - 2, 3)], fill=CARD[4])
        d.rectangle([c - 4, 3, c + 4, 15], fill=PAPER[2])
        d.line([(c - 4, 3), (c - 4, 15)], fill=PAPER[4])
        d.line([(c - 4, 10), (c + 4, 10)], fill=PAPER[1])
    plate(im, 2, 18, w - 1, 30)
    text(im, name, w // 2, 24)
    return im


def put_box(img, name, x, y, **kw):
    b = box(name, **kw)
    P.local_shadow(img, x + 2, y, b.width, 3)
    blit(img, b, x, y)


def reach(img, x, y, r):
    """A suited arm reaching in from the left edge; the glove ends at x."""
    if x < -4:
        return
    v = P.Volume(W, 24)
    v.capsule((-20, 13), (x - 8, 12), 6, r)
    v.box(x - 11, 6, x - 7, 18, P.CLOTH, roundx=0.4, roundy=0.8)
    v.ellipse(x - 3, 12, 5.5, 5, SKIN)
    v.capsule((x - 3, 8), (x + 1, 7), 1.8, SKIN)
    im = v.finish()
    img.paste(im, (0, int(y) - 12), im)


def contract(img, x, y, buyer, sign, pin=True):
    """FILM RIGHTS paper with the buyer's name; sign 0..1 draws the ink signature."""
    w, h = 43, 55
    cx = x + w // 2
    d = ImageDraw.Draw(img)
    d.rectangle([x + 2, y + 2, x + w + 2, y + h + 2], fill=(120, 76, 60))
    d.rectangle([x, y, x + w, y + h], fill=PAPER[3], outline=P.OUTLINE)
    d.line([(x + 1, y + 1), (x + w - 1, y + 1)], fill=PAPER[4])
    text(img, 'FILM', cx, y + 9)
    text(img, 'RIGHTS', cx, y + 19)
    d.line([(x + 4, y + 26), (x + w - 4, y + 26)], fill=PAPER[1])
    text(img, buyer, cx, y + 34, INK_RED)
    d.line([(x + 6, y + 50), (x + w - 6, y + 50)], fill=PAPER[0])
    for k in range(int(26 * sign)):                                               # ink on the paper
        yy = y + 46 + round(2.4 * math.sin(k * 0.9) * (1 - k / 40))
        d.rectangle([x + 9 + k, yy, x + 9 + k, yy + 1], fill=(40, 60, 150))
    if pin:
        d.ellipse([cx - 2, y - 2, cx + 2, y + 2], fill=RED[2], outline=RED[0])
        d.point((cx - 1, y - 1), fill=RED[4])


BOXES = [('X-MEN', 25, TL.FOX), ('SPIDER-MAN', 82, TL.SONY), ('IRON MAN', 147, None)]


def s_boxes(img, t):
    img.paste(cork_room())
    for tt, buyer, x in ((TL.FOX, 'FOX', 45), (TL.SONY, 'SONY', 92)):
        q = prog(t, tt[0], tt[0] + 0.3)
        y = int(lerp(-70, 33, ease_out(q)))
        if y > 0:                                                                 # never straddle row 0: the camera repeats that row upwards
            contract(img, x, y, buyer, prog(t, tt[1] - 0.25, tt[1]), pin=q >= 1)
    tint(img, (120, 130, 190), 0.30)
    put_counter(img)
    for k, (name, x, tt) in enumerate(BOXES):
        dx = -ease_in(prog(t, tt[2] + 0.1, tt[2] + 0.65)) * 190 if tt else 0
        hop = -round(3 * math.sin(math.pi * prog(t, TL.HEROES + k * 0.16, TL.HEROES + k * 0.16 + 0.25)))
        if x + dx > -60:
            put_box(img, name, x + dx, COUNTER + 3 + hop)
        if tt and tt[2] - 0.35 < t < tt[2] + 0.65:                                 # a studio's arm takes it away
            left = x - box(name).width / 2
            reach(img, lerp(-20, left, ease_out(prog(t, tt[2] - 0.35, tt[2] + 0.05))) + dx, COUNTER - 12, (P.SHIRT, A.PURPLE)[k])
    if TL.HEROES < t < 21.6:
        sparkles(img, t, [(10, 99), (84, 99), (168, 99)])
    sad = t > TL.FOX[2]
    host(img, t, 'sad' if sad else 'idle' if t < TL.HEROES else 'happy', 'clutch' if sad else 'point' if t < 21.0 else 'stand',
         94, FLOOR_Y + 2, outfit='teatowel', big=True)


def light_wall(img, t, q):
    """Golden light pouring out of the open box: soft stepped beam, no hard outline."""
    if q <= 0:
        return
    a = np.array(img).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    up = np.clip((COUNTER - 24 - yy) / 100, 0, 1)
    half = 20 + up * 70 * q
    m = np.where((yy < COUNTER - 22) & (np.abs(xx - 90) < half), 0.60 - 0.40 * up, 0) * q
    m = np.where(np.abs(xx - 90) < half * 0.55, m * 1.25, m)
    ang = np.floor(np.arctan2(xx - 90, np.maximum(COUNTER - 10 - yy, 1)) * 9 + t * 0.7)
    m = (np.floor(m * 12) / 12 * np.where(ang % 2 == 0, 1.0, 0.8))[..., None]
    img.paste(Image.fromarray((a * (1 - m) + np.array([255, 224, 128]) * m).astype(np.uint8)))


def cinema_sign(img, t, y):
    """A cinema sign on chains: first the title, then the takings."""
    d = ImageDraw.Draw(img)
    for x in (50, 130):
        d.line([(x, 0), (x, y)], fill=STEEL[1], width=2)
    d.rectangle([28, y, 152, y + 48], fill=RED[2], outline=P.OUTLINE)
    d.rectangle([29, y + 1, 151, y + 2], fill=RED[4])
    d.rectangle([29, y + 46, 151, y + 47], fill=RED[0])
    plate(img, 34, y + 6, 146, y + 42)
    bulbs(img, 34, 150, (y + 3, y + 45), t)
    if t < TL.ROLL[0]:
        text(img, 'IRON MAN', 90, y + 18, INK, 2)
        text(img, '2008', 90, y + 34, INK_RED)
    else:
        text(img, 'IRON MAN 2008', 90, y + 13)
        v = int(round(580 * ease_out(prog(t, *TL.ROLL)) / 10) * 10)
        text(img, f'${v}M' + ('+' if v >= 580 else ''), 90, y + 29, INK_GREEN, 2)


def s_ironman(img, t):
    o = t >= TL.OPEN
    q = ease_out(prog(t, TL.OPEN, TL.OPEN + 0.4))
    img.paste(shop_room())
    tint(img, (110, 116, 184), 0.45 * (1 - q) + 0.1)
    light_wall(img, t, q)
    if not o:
        glow(img, 90, COUNTER - 16, 60, 42, (255, 210, 110), 0.25 + 0.6 * prog(t, TL.GLOW, TL.OPEN))
    put_counter(img)
    shake = (_FRAME[0] // 2) % 2 if TL.GLOW + 0.1 < t < 43.65 or 44.45 < t < TL.OPEN else 0
    put_box(img, 'IRON MAN', 90 + shake, COUNTER + 3, opened=o)
    if not o:
        host(img, t, 'think', 'stand', 44, FLOOR_Y + 2, outfit='teatowel', big=True)
        return
    y = int(lerp(-60, 32, back_out(prog(t, TL.OPEN, TL.OPEN + 0.35), 1.0)))
    if y > 0:
        cinema_sign(img, t, y)
    sparkles(img, t, [(52, 96), (128, 92), (70, 88), (112, 100)])
    cheer = t < 45.6 or TL.ROLL[1] - 0.2 < t < 49.4
    bob = -round(4 * abs(math.sin((t - TL.OPEN) * 6))) if cheer else 0
    host(img, t, 'happy', 'cheer' if cheer else 'stand', 44, FLOOR_Y + 2 + bob, outfit='teatowel', big=True)


def s_lesson(img, t):
    img.paste(cork_room())
    for k in range(6):                                                              # the board is full of books again
        comic(img, 48 + k * 15, 40 + (k % 2) * 3, k)
        comic(img, 48 + k * 15, 67 - (k % 2) * 3, k + 2)
    tint(img, (255, 226, 180), 0.35)
    glow(img, 90, 120, 130, 110, (255, 214, 130), 0.28)
    put_counter(img)
    for x, n in ((34, 4), (146, 6)):
        for k in range(n):
            blit(img, A.coin_s(), x + k % 2, COUNTER + 3 - k * 3)
    glow(img, 120, 182, 36, 30, (255, 222, 130), 0.5)
    put_box(img, 'IRON MAN', 120, FLOOR_Y)
    blit(img, heap(34, 12, 3), 162, FLOOR_Y + 2)
    pose = 'clutch' if t < TL.FOLLOW else 'wave' if t < 66.1 else 'stand'
    host(img, t, 'wink' if t > 65.9 else 'happy', pose, 54, FLOOR_Y + 2, outfit='super', big=True)
    q = prog(t, TL.FOLLOW, TL.FOLLOW + 0.25)
    if q > 0:
        IS.text_bubble(img, 'FOLLOW!', 74, int(lerp(142, 134, back_out(q))), tail_x=58)


# ---------------------------------------------------------------- shot 4: someone else's truck
@lru_cache(None)
def ticket_window():
    """The cinema's ticket window, lit from inside, with a wooden sill."""
    im = Image.new('RGBA', (66, 34), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([2, 0, 63, 30], fill=P.WOOD[2], outline=P.OUTLINE)
    d.line([(3, 1), (62, 1)], fill=P.WOOD[4])
    for y in range(4, 28):
        d.line([(6, y), (59, y)], fill=P.mix((255, 226, 150), (222, 134, 86), prog(y, 4, 28)))
    d.rectangle([0, 28, 65, 32], fill=P.WOOD[3], outline=P.OUTLINE)
    return im


@lru_cache(None)
def lot_bg():
    img = P.town_bg(0).copy().convert('RGB')
    d = ImageDraw.Draw(img)
    r, rr = P.ramp((214, 190, 160)), P.ramp((96, 120, 190))
    d.rectangle([-2, 58, 108, GY], fill=r[2], outline=P.OUTLINE)                   # the other studio's big stage building
    for x in range(12, 100, 14):
        d.line([(x, 60), (x, GY)], fill=r[1])
        d.line([(x + 1, 60), (x + 1, GY)], fill=r[3])
    d.rectangle([100, 60, 107, GY], fill=r[1])
    d.rectangle([-2, 50, 112, 60], fill=rr[2], outline=P.OUTLINE)
    d.line([(0, 51), (111, 51)], fill=rr[4])
    d.rectangle([0, GY - 6, 98, GY], fill=r[1])
    a = np.array(img)
    for y in range(GY, H):                                                          # tarmac
        a[y] = P.mix((150, 146, 168), (92, 88, 124), prog(y, GY, 230))
    for k in range(150):
        x, y = int(hash01(k, 21) * W), GY + int(hash01(k, 22) * 60)
        a[y, x:x + 2] = (122, 118, 148)
    a[GY] = (96, 90, 122)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)                                                         # red cinema marquee
    d.rectangle([8, 62, 100, 88], fill=RED[2], outline=P.OUTLINE)
    d.line([(9, 63), (99, 63)], fill=RED[4])
    d.line([(9, 87), (99, 87)], fill=RED[0])
    plate(img, 14, 68, 94, 82)
    text(img, 'BOX OFFICE', 54, 75)
    return img


@lru_cache(None)
def truck(fill, roll=0):
    """Open-bed truck in side view, cab on the left; fill 1..6 = coins in the bed."""
    w, h = 112, 66
    out = Image.new('RGBA', (w + 2, h + 12), (0, 0, 0, 0))
    g = heap(68, 8 + fill * 4, 1)
    out.alpha_composite(g, (40, 46 - g.height))

    def b(v):
        v.box(38, 30, 110, 48, P.SHIRT, roundx=0.15, roundy=0.5)                     # bed
        v.box(36, 27, 111, 31, STEEL, roundx=0.1, roundy=0.9)
        v.box(8, 14, 35, 48, RED, roundx=0.5, roundy=0.4)                            # cab
        v.box(1, 30, 12, 48, RED, roundx=0.6, roundy=0.5)                            # bonnet
        v.box(12, 18, 26, 29, P.GLASS, roundx=0.4, roundy=0.4)
        v.box(0, 46, 111, 51, STEEL, roundx=0.1, roundy=0.8)
        v.ellipse(2.5, 38, 2.5, 3, P.LEMON)
        for x in (20, 60, 94):
            v.ellipse(x, 54, 9, 9, A.TOPHAT)
            v.ellipse(x, 54, 4.5, 4.5, STEEL)
    im = A._vol_sprite(w, h, b)
    d = ImageDraw.Draw(im)
    for x in (21, 61, 95):                                                            # wheel nuts show the roll
        dx, dy = 2.4 * math.cos(roll * math.pi / 4), 2.4 * math.sin(roll * math.pi / 4)
        d.point((round(x + dx), round(55 + dy)), fill=STEEL[0])
        d.point((round(x - dx), round(55 - dy)), fill=STEEL[0])
    d.line([(30, 34), (33, 34)], fill=RED[0])
    plate(im, 42, 33, 108, 46)
    text(im, 'FOX + SONY', 75, 39)
    out.alpha_composite(im, (0, 0))
    return out


def s_truck(img, t):
    img.paste(lot_bg())
    bulbs(img, 12, 100, (65, 85), t)
    img.paste(ticket_window(), (36, 92), ticket_window())
    n = 14 if t < 27.5 else int(lerp(14, 2, prog(t, 27.5, 27.95)))                       # takings piled in the window
    if n > 3:
        blit(img, heap(50, n - 4, 7), 69, 121)
    dx = -ease_in(prog(t, TL.LEAVE, TL.LEAVE + 1.0)) * 190
    if t < 27.95:                                                                     # coins pour over the sill into the bed
        for k in range(10):
            p = (t * 1.5 + k / 10) % 1
            if t - p / 1.5 < 27.5:
                blit(img, coin(3 + k % 2), 58 + 34 * hash01(k, 8) + 5 * p, 116 + 34 * p * p, anchor='mm')
    tx = dx
    if tx > -118:
        P.local_shadow(img, tx + 58, 189, 112, 4)
        tr = truck(int(clamp((t - 25.9) / 0.36, 1, 6)), int(-dx / 5) % 8)
        img.paste(tr, (int(tx), 127 + (round(math.sin(t * 22)) if -190 < dx < 0 else 0)), tr)
    if t >= TL.LEAVE + 0.3:                                                           # one coin falls off and rolls to Sprout
        p = prog(t, TL.LEAVE + 0.3, TL.COIN_STOP)
        cx = lerp(74, 104, ease_out(p))
        cy = 192 - abs(math.sin(min(p * 2.4, 1) * math.pi * 2)) * 18 * (1 - p)
        P.local_shadow(img, cx + 1, 198, 10, 2)
        blit(img, coin(5), cx, cy, anchor='mm')
        if p >= 1:
            sparkles(img, t, [(110, 184)])
    host(img, t, 'sad' if t > TL.LEAVE + 0.2 else 'think' if t > 27.5 else 'shock', 'stand', 149, FEET + 6, outfit='teatowel', flip=True, big=True)


# ---------------------------------------------------------------- shot 5: the bet
LAMP_X = 112


@lru_cache(None)
def den_bg():
    wall = [(26, 20, 48), (36, 26, 60), (50, 34, 72), (66, 42, 80), (82, 50, 84)]
    img = Image.fromarray(bands(W, H, wall, 190))
    d = ImageDraw.Draw(img)
    for x in range(0, W, 30):                                                          # dark panelling
        d.rectangle([x + 3, 92, x + 26, 188], outline=(44, 28, 62))
        d.line([(x + 4, 188), (x + 26, 188)], fill=(98, 62, 94))
    d.rectangle([0, 84, W, 88], fill=(98, 60, 84))
    d.line([(0, 84), (W, 84)], fill=(140, 88, 100))
    d.line([(0, 89), (W, 89)], fill=(34, 22, 50))
    for y in range(190, H):
        d.line([(0, y), (W, y)], fill=P.mix((58, 34, 64), (30, 20, 46), prog(y, 190, 240)))
    a = np.array(img).astype(np.float32)                                               # cone of lamp light
    yy, xx = np.mgrid[0:H, 0:W]
    off, half = np.abs(xx - LAMP_X), 16 + (yy - 26) * 0.62
    m = np.where((yy > 24) & (yy < 190), np.where(off < half * 0.6, 0.26, np.where(off < half, 0.16, 0)), 0)
    pool = np.hypot((xx - LAMP_X) / 96, (yy - 190) / 17)
    m = np.where(yy >= 190, np.where(pool < 0.65, 0.26, np.where(pool < 1, 0.16, 0)), m)[..., None]
    return Image.fromarray((a * (1 - m) + np.array([255, 214, 140]) * m).astype(np.uint8))


@lru_cache(None)
def lamp():
    return A._vol_sprite(44, 15, lambda v: v.ellipse(22, 15, 21.5, 14.5, GREEN, clip=lambda x, y: y < 14))


@lru_cache(None)
def poker_table():
    felt = P.ramp((48, 138, 96), cool=(16, 40, 60))
    im = A._vol_sprite(132, 64, lambda v: (v.box(48, 40, 84, 62, P.WOOD, roundx=0.8, roundy=0.2),
                                           v.ellipse(66, 28, 65, 25, P.WOOD, flat=0.5), v.ellipse(66, 22, 65, 22, P.WOOD, flat=0.5)))
    d = ImageDraw.Draw(im)
    d.ellipse([7, 5, 127, 41], fill=felt[1])
    d.ellipse([8, 7, 126, 41], fill=felt[2])
    d.ellipse([20, 9, 94, 29], fill=P.mix(felt[2], felt[3], 0.4))
    d.arc([16, 10, 118, 37], 0, 360, fill=felt[3])
    return im


@lru_cache(None)
def stool():
    return A._vol_sprite(42, 40, lambda v: (v.capsule((10, 6), (5, 37), 2.4, P.WOOD), v.capsule((31, 6), (36, 37), 2.4, P.WOOD),
                                            v.box(7, 22, 34, 24, P.WOOD, roundy=0.8), v.box(1, 0, 40, 6, RED, roundx=0.6, roundy=0.8)))


@lru_cache(None)
def wad():
    im = A._vol_sprite(20, 7, lambda v: v.box(0, 0, 19, 6, GREEN, roundx=0.3, roundy=0.8))
    d = ImageDraw.Draw(im)
    d.rectangle([8, 1, 13, 7], fill=PAPER[3])
    d.line([(13, 1), (13, 7)], fill=PAPER[1])
    return im


def hanging_card(img, big, small, t, t0, x0):
    """A small sign board on strings, above Sprout's side of the table."""
    s = 2 if small else 1
    w, h = max(text_mask(b).shape[1] for b in big.split('/')) * s + 12, 36 if small else 28
    y0 = int(lerp(36, 52, back_out(prog(t, t0, t0 + 0.25), 1.2)))
    d = ImageDraw.Draw(img)
    for x in (x0 + 8, x0 + w - 8):
        d.line([(x, 0), (x, y0)], fill=(150, 110, 90))
    plate(img, x0, y0, x0 + w, y0 + h)
    if small:
        text(img, small, x0 + w // 2, y0 + 9)
        text(img, big, x0 + w // 2, y0 + 24, INK_RED, s)
    else:
        a, b = big.split('/')
        text(img, a, x0 + w // 2, y0 + 8, INK_RED)
        text(img, b, x0 + w // 2, y0 + 19, INK_RED)


def s_bet(img, t):
    img.paste(den_bg())
    stare = t > 40.95
    baron(img, t, 124, 196, head=-1 if stare else 0, **({'eyes': 'blaze'} if stare or TL.BET < t < 33.1 else {}))
    d = ImageDraw.Draw(img)
    d.line([(LAMP_X, 0), (LAMP_X, 8)], fill=P.OUTLINE, width=2)
    img.paste(lamp(), (LAMP_X - 23, 8), lamp())
    d.rectangle([LAMP_X - 15, 23, LAMP_X + 15, 25], fill=(255, 242, 190))
    P.local_shadow(img, 114, 202, 100, 5)
    img.paste(poker_table(), (48, 140), poker_table())
    q = ease_out(prog(t, TL.LOAN, TL.LOAN + 0.35))                                     # the loan slides over
    if q > 0:
        x = lerp(140, 84, q)
        for k in range(3):
            for j in range((2, 4, 3)[k]):
                blit(img, wad(), x + (k - 1) * 18 + j % 2, 162 + (k == 1) * 3 - j * 5)
    if t > TL.RIGHTS[0] - 0.3:                                                         # ten film-rights papers, pushed across the felt
        x = lerp(66, 124, ease_io(prog(t, *TL.RIGHTS)))
        for k in range(10):
            px, py = int(x + (k - 5) * 2.6), int(170 + abs(k - 4.5) * 0.5)
            d.rectangle([px - 13, py - 8, px + 13, py + 6], fill=PAPER[3] if k % 2 else PAPER[2], outline=PAPER[0])
        for yy, ww in ((167, 17), (170, 20), (173, 12)):
            d.line([(x + 1, yy), (x + 1 + ww, yy)], fill=PAPER[1])
    P.local_shadow(img, 28, 203, 42, 3)
    blit(img, stool(), 28, 204)
    push = TL.RIGHTS[0] - 0.1 < t < TL.RIGHTS[1] + 0.2
    host(img, t, 'shock' if t > TL.RIGHTS[0] else 'think' if t < TL.BET else 'idle', 'point' if push else 'clutch' if stare else 'stand',
         28 + ((_FRAME[0] // 3) % 2 if stare else 0), 168, outfit='vaultmask', ground=False, big=True)
    if TL.LOAN + 0.35 <= t < TL.RIGHTS[0] - 0.15:                                      # one card at a time
        hanging_card(img, '$525M', 'LOAN', t, TL.LOAN + 0.35, 4)
    elif t >= 39.58:
        hanging_card(img, '10 FILM/RIGHTS', None, t, 39.58, 12)


# ---------------------------------------------------------------- shot 7: the vault bursts
VC = (90, 112, 46)


@lru_cache(None)
def vault_room(opened):
    img = IS.hook_bg().copy()                                                         # floor from the inflation vault
    wall = IS.wall_bg((58, 70, 124), (30, 34, 74), FEET)
    for y in range(8, FEET, 9):                                                        # riveted steel wall
        base = tuple(int(v) for v in wall[min(y + 4, H - 1), 0])
        wall[y] = P.mix(base, (16, 18, 44), 0.45)
        for x in range(0 if (y // 9) % 2 else 11, W, 22):
            wall[y:y + 9, x] = P.mix(base, (16, 18, 44), 0.35)
    img.paste(Image.fromarray(wall[:FEET]), (0, 0))
    d = ImageDraw.Draw(img)
    cx, cy, r = VC
    ring = A._vol_sprite(2 * r + 14, 2 * r + 14, lambda v: v.ellipse(r + 7, r + 7, r + 6.5, r + 6.5, STEEL, flat=0.8))
    img.paste(ring, (cx - ring.width // 2, cy - ring.height // 2), ring)
    if opened:
        d.ellipse([cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1], fill=(120, 66, 44), outline=P.OUTLINE)
        for k, c in enumerate(((176, 104, 48), (226, 152, 60), (252, 204, 92), (255, 238, 160))):
            rr = r - 6 - k * 9
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=c)
        door = A._vol_sprite(18, 2 * r, lambda v: (v.ellipse(9, r, 8.5, r - 0.5, STEEL), v.ellipse(6, r, 5, r * 0.8, STEEL)))
        img.paste(door, (cx - r - 20, cy - r - 1), door)                               # swung open on its hinge
    else:
        vd = IS.vault_door()
        img.paste(vd, (cx - vd.width // 2, cy - vd.height // 2), vd)
    return img


def deal_names(img, t):
    """DISNEY and MARVEL as plain name boards, dropped in as each is spoken (our own lettering, no logos)."""
    for s, x, t0, r in (('DISNEY', 48, TL.DISNEY, A.ramp((36, 66, 150), cool=(16, 24, 84), warm=(60, 96, 180))),
                         ('MARVEL', 132, TL.MARVEL, A.ramp((104, 44, 130), cool=(44, 16, 76), warm=(136, 72, 160)))):
        q = prog(t, t0, t0 + 0.3)
        if q > 0:
            y = int(lerp(-40, 20, back_out(q, 1.2)))
            if y > 12:
                for dx in (-26, 26):
                    ImageDraw.Draw(img).line([(x + dx, 0), (x + dx, y - 12)], fill=STEEL[2], width=2)
                label(img, s, x, y, scale=2, r=r, pad=4)


def s_billions(img, t):
    lt = t - TL.BURST
    img.paste(vault_room(lt >= 0))
    deal_names(img, t)
    if lt < 0:
        tr = (_FRAME[0] // 2) % 2 if lt > -0.5 else 0
        baron(img, t, 124 + tr, FEET + 4, ground=True, head=1 if lt > -0.5 else 0)
        host(img, t, 'happy' if t > 51.3 else 'think', 'point' if t > 51.3 else 'stand', 34, FEET + 4, outfit='super', big=True)
        return
    q = ease_out(prog(lt, 0, 0.7))
    glow(img, 90, 112, 110, 90, (255, 214, 120), 0.8 * q)
    if lt < 0.7:                                                                        # the Baron is swept off to the right
        p = lt / 0.7
        baron(img, t, lerp(124, 272, p), FEET + 4 - 40 * math.sin(p * math.pi * 0.8), eyes='dim', arms=1.0, head=-2)
    rise = round(lerp(90, 0, q))
    g = heap(176, 62, 5)
    for k in range(26):                                                                 # coins spray out, then everything settles
        x = 90 + (hash01(k, 31) - 0.5) * 190 * lt
        y = 118 - (90 + 90 * hash01(k, 32)) * lt + 170 * lt * lt
        if lt < 1.6 and 74 < y < 180 and 4 < x < W - 4:
            blit(img, coin(3 + k % 2), x, y, anchor='mm')
    P.local_shadow(img, 90, 205, 186, 4, 0.75 * q)
    if rise < 70:
        gg = g.crop((0, 0, g.width, 70 - rise))
        img.paste(gg, (2, 136 + rise), gg)
    cheer = lt < 1.9 or TL.RICH - 0.1 < t < 57.3
    bob = -round(4 * abs(math.sin(t * 6))) if cheer else 0
    host(img, t, 'money', 'cheer' if cheer else 'proud', 90, 146 + min(rise, 56) + bob, outfit='super', ground=False, big=True)
    if lt > 0.7:
        sparkles(img, t, [(36, 162), (140, 156), (116, 174), (62, 178)])
    if t >= TL.FOUR:
        y = int(lerp(40, 50, back_out(prog(t, TL.FOUR, TL.FOUR + 0.3), 1.2)))
        for x in (44, 136):
            ImageDraw.Draw(img).line([(x, 32), (x, y)], fill=STEEL[2], width=2)
        label(img, '$4 BILLION', 90, y, scale=2, r=INK_GREEN, pad=5)


# ---------------------------------------------------------------- shot 9: the joke
@lru_cache(None)
def mask_prop():
    """The cardboard mask on the ground after Sprout takes it off."""
    im = A._vol_sprite(24, 19, lambda v: (v.box(2, 0, 21, 5, GOLD, roundx=0.3, roundy=0.5), v.box(0, 4, 23, 18, CARD, roundx=0.3, roundy=0.3)))
    d = ImageDraw.Draw(im)
    for x in (7, 12, 17):
        d.rectangle([x, 0, x + 1, 2], fill=(0, 0, 0, 0))
    d.line([(5, 8), (9, 10)], fill=RED[1])
    d.line([(19, 8), (15, 10)], fill=RED[1])
    d.rectangle([6, 11, 8, 12], fill=RED[3])
    d.rectangle([16, 11, 18, 12], fill=RED[3])
    d.line([(8, 16), (16, 16)], fill=RED[1])
    return im


def s_joke(img, t):
    img.paste(street(t, 180, True, year=False))
    door_sign(img, 131, 151, 0, 99)
    look = t > TL.BUMP
    blink = TL.BUMP + 0.15 < t < TL.BUMP + 0.3 or TL.REVEAL + 0.5 < t < TL.REVEAL + 0.65
    baron(img, t, 124, FEET + 6, ground=True, eyes='dim' if blink else 'on', head=2 if look else 0)
    p = prog(t, *TL.STOMP)
    if p < 1:
        host(img, t, 'angry', 'walk', lerp(-12, 40, p), FEET + 6 - round(3 * abs(math.sin(p * math.pi * 4))), outfit='boxmask')
    elif t < TL.REVEAL:
        dx = ease_io(prog(t, TL.BUMP - 0.2, TL.BUMP)) * 16 - ease_out(prog(t, TL.BUMP, TL.BUMP + 0.25)) * 8
        host(img, t, 'angry', 'cheer' if t < TL.BUMP - 0.2 else 'stand', 40 + dx, FEET + 6, outfit='boxmask')
    else:
        blit(img, mask_prop(), 17, FEET + 7, ground=True)
        host(img, t, 'happy', 'wave', 48, FEET + 6)


SCENE_FN = {'street': s_street, 'debt': s_debt, 'boxes': s_boxes, 'truck': s_truck, 'bet': s_bet, 'ironman': s_ironman,
            'billions': s_billions, 'lesson': s_lesson, 'joke': s_joke}

# ---------------------------------------------------------------- camera: slow moves inside long shots, no extra cuts
# (start, pixel size, focus x, focus y, move duration); 6 = the full frame
CAM = [
    (0.00, 7, 90, 150, 0), (0.40, 6, 90, 140, 1.9), (6.20, 6.5, 84, 146, 1.5),
    (7.80, 6.5, 84, 146, 0), (8.40, 6, 90, 140, 1.4), (10.90, 7, 78, 150, 1.8), (12.90, 6, 90, 140, 0.6), (15.40, 6.3, 90, 126, 1.6),
    (17.00, 6, 90, 140, 0), (24.60, 6.5, 97, 146, 1.1),
    (25.70, 6, 90, 140, 0), (28.90, 7.6, 122, 160, 1.5),
    (30.70, 6, 90, 140, 0), (40.60, 6.5, 84, 134, 2.0),
    (42.70, 6.5, 90, 142, 0), (TL.OPEN, 6, 90, 140, 0.4),
    (50.50, 6, 90, 140, 0), (55.30, 6.2, 90, 138, 2.8),
    (58.90, 7, 90, 150, 0), (59.0, 7.4, 88, 158, 4.6), (63.9, 7, 88, 152, 0.4),
    (66.90, 6, 90, 140, 0), (69.1, 8, 56, 160, 0.9),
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


def shake_offset(t, fi):
    for t0, a, dur in TL.SHAKES:
        if t0 <= t < t0 + dur:
            amp = a * (1 - (t - t0) / dur)
            if amp >= 0.5:
                return round((hash01(fi, 101) * 2 - 1) * amp), round((hash01(fi, 102) * 2 - 1) * amp)
    return 0, 0


def wipe(img, t):
    for c in TL.WIPES:
        dt = abs(t - c)
        if dt < 0.2:
            p = 1 - dt / 0.2
            d = ImageDraw.Draw(img)
            for by in range(0, H, 16):
                for bx in range(0, W, 16):
                    s = 16 * clamp(p * 1.6 - (bx / W * 0.4 + by / H * 0.6) * 0.6)
                    if s >= 1:
                        d.rectangle([bx + 8 - s / 2, by + 8 - s / 2, bx + 7 + s / 2, by + 7 + s / 2], fill=P.LEMON[2])


def render_logical(t, fi=0):
    """The finished 1080x1920 frame minus captions: the scene through the camera, wipes on top at 6x."""
    _FRAME[0] = fi
    img = Image.new('RGB', (W, H), P.OUTLINE)
    name = [n for s, n in TL.SCENES if s <= t + 1e-6][-1]
    SCENE_FN[name](img, t)
    a = np.array(img)
    a = np.concatenate([a[:1].repeat(SHIFT, 0), a[:H - SHIFT]], 0)                       # extend the top row above the scene
    dx, dy = shake_offset(t, fi)
    if dx or dy:
        a = np.pad(a, ((8, 8), (8, 8), (0, 0)), mode='edge')[8 - dy:8 - dy + H, 8 - dx:8 - dx + W]
    big = IS.shoot(a, *camera_at(t))
    under = big[::6, ::6].copy()
    over = Image.fromarray(under)
    wipe(over, t)
    over = np.array(over)
    m = (over != under).any(-1).repeat(6, 0).repeat(6, 1)
    big[m] = over.repeat(6, 0).repeat(6, 1)[m]
    return big
