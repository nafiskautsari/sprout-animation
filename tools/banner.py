"""YouTube channel banner for Sprout the Coin: painted sky and meadow, Sprout, one short line.

    python tools/banner.py      -> output/sprout_banner.png (2560 x 1440)
                                   build/sprout_banner_safe.png (safe area marked) and build/sprout_banner_desktop.png

The art is drawn on a 320 x 180 grid and scaled 8x with nearest-neighbour, so one art pixel is one 8x8 block.
YouTube's always-visible safe area is the centre 1546 x 423 (about x 64..256, y 64..116 on the grid): Sprout and
the sentence stay inside it; the rest is sky and meadow that only TVs and wide desktops show.
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ['PIXEL_STYLE'] = 'painted'
sys.path.insert(0, os.path.join(ROOT, 'src'))

import numpy as np                    # noqa: E402
from PIL import Image, ImageDraw      # noqa: E402

import pixel                          # noqa: E402,F401  (sets up the painted style before sprout is used)
import painted as P                   # noqa: E402
import sprout                         # noqa: E402
from pixel import hash01, text_mask   # noqa: E402

GW, GH, SCALE = 320, 180, 8
SAFE = (1546, 423)
HORIZON = 112                         # where the meadow starts (Sprout's feet stay inside the safe area)
SENTENCE = ('MONEY STUFF,', 'MADE SIMPLE.')
SUN = (42, 34)


def bands(h, w, cols):
    """Flat sky bands with two rows of ordered dither at each seam (the channel's sky look)."""
    a = np.zeros((h, w, 3), np.uint8)
    edges = np.linspace(0, h, len(cols) + 1).astype(int)
    xs = np.arange(w)
    for i, c in enumerate(cols):
        a[edges[i]:edges[i + 1]] = c
        if i:
            y = edges[i]
            a[y, xs % 2 == 0] = cols[i - 1]
            a[y + 1, xs % 4 == 1] = cols[i - 1]
    return a


def meadow(a, y0, seed=50):
    """Grass from y0 down: soft gradient, dark blades with light tips, a few flowers."""
    h = a.shape[0] - y0
    t = np.linspace(0, 1, h)[:, None]
    a[y0:] = ((1 - t) * np.array((132, 204, 96)) + t * np.array((62, 140, 86)))[:, None, :].astype(np.uint8)
    a[y0:y0 + 2] = (a[y0:y0 + 2] * 0.75).astype(np.uint8)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for i in range(1400):
        x = int(hash01(i, seed) * GW)
        y = y0 + 3 + int(hash01(i, seed + 1) ** 1.3 * (h - 4))
        dep = (y - y0) / h
        d.line([(x, y), (x, y - 2)], fill=P.mix((56, 128, 72), (34, 92, 66), dep))
        d.point((x + (1 if i % 2 else -1), y - 2), fill=P.mix((176, 226, 120), (120, 190, 98), dep))
    cols = ((250, 120, 150), (255, 226, 98), (255, 255, 250), (190, 140, 250))
    for i in range(110):
        x = int(hash01(i, seed + 7) * GW)
        y = y0 + 4 + int(hash01(i, seed + 8) * (h - 6))
        d.point([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], fill=cols[i % len(cols)])
        d.point((x, y), fill=(255, 220, 90))
    return np.array(img)


def background():
    a = bands(HORIZON, GW, P.SKY_BANDS)
    a = P.sun_glow(a, *SUN)
    full = np.zeros((GH, GW, 3), np.uint8)
    full[:HORIZON] = a
    img = Image.fromarray(full)
    for k, (x, y, w, far) in enumerate(((92, 26, 34, True), (250, 18, 30, True), (300, 50, 22, True),
                                        (156, 38, 52, False), (20, 66, 34, False), (288, 82, 36, False))):
        c = P.cloud(w, 30 + k, far)                                       # the approved painted cumulus
        img.paste(c, (x - c.width // 2, y - c.height // 2), c)
    d = ImageDraw.Draw(img)
    for cx, cy, rx, col in ((36, HORIZON + 18, 86, (150, 196, 150)), (186, HORIZON + 22, 124, (150, 196, 150)),
                            (300, HORIZON + 16, 76, (150, 196, 150)), (110, HORIZON + 26, 110, (118, 182, 104)),
                            (262, HORIZON + 28, 100, (118, 182, 104))):
        box = [cx - rx, cy - 28, cx + rx, cy + 28]                       # rolling hills on the horizon
        d.ellipse(box, fill=col)
        d.arc(box, 200, 300, fill=P.mix(col, (255, 250, 220), 0.35))
    a = np.array(img)
    a = meadow(a, HORIZON + 4)
    return Image.fromarray(a)


def banner():
    img = background()
    feet = HORIZON + 3                                                   # Sprout stands on the meadow's edge
    tw = max(text_mask(s).shape[1] for s in SENTENCE) * 2
    gap = 10
    spr = sprout.painted_sprite('happy', 'wave', frame=0, signs=False)
    spr = spr.crop((0, 0, spr.width, 39))
    group = 28 + gap + tw                                                 # Sprout's visible body is about 28 wide
    x0 = GW // 2 - group // 2
    sx = x0 + 14
    P.local_shadow(img, sx, feet, 26, 2)
    img.paste(spr, (sx - spr.width // 2 + 1, feet - spr.height), spr)
    tx = x0 + 28 + gap
    for j, s in enumerate(SENTENCE):
        P.shaded_text(img, s, tx, 82 + j * 18, P.LEMON, scale=2, anchor='lm')
    return img.resize((GW * SCALE, GH * SCALE), Image.NEAREST)


if __name__ == '__main__':
    out = os.path.join(ROOT, 'output', 'sprout_banner.png')
    im = banner()
    im.save(out)
    W2, H2 = im.size
    x0, y0 = (W2 - SAFE[0]) // 2, (H2 - SAFE[1]) // 2
    safe = im.copy()
    d = ImageDraw.Draw(safe)
    for k in range(6):
        d.rectangle([x0 - k, y0 - k, x0 + SAFE[0] + k, y0 + SAFE[1] + k], outline=(255, 0, 200))
    os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
    safe.save(os.path.join(ROOT, 'build', 'sprout_banner_safe.png'))
    im.crop((0, y0, W2, y0 + SAFE[1])).save(os.path.join(ROOT, 'build', 'sprout_banner_desktop.png'))
    print(out)
