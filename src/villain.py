"""Baron Vault, an original villain for the channel: a grumpy walking bank safe in a crimson cape.

    villain.painted_sprite(mouth=, eyes=, arms=, sway=, flare=, head=, k=) -> RGBA sprite, 112 x 142 logical pixels
    (k=2 redraws it natively at twice the size). The animated clip is in baron_scenes.py.

    python src/villain.py    -> output/villain_frame.png (1080x1920), output/villain_sprite.png (transparent, 6x)
"""
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

import painted as P
import pixel

SW, SH, CX = 110, 140, 55
IRON = P.ramp((92, 104, 136))
DOOR = P.ramp((116, 130, 162))
BRASS = P.ramp((236, 176, 62), cool=(120, 50, 56))
CAPE = P.ramp((196, 46, 62), cool=(56, 18, 72))
LINING = P.ramp((92, 28, 62), cool=(36, 16, 56))
SUIT = P.ramp((96, 62, 132), cool=(34, 22, 72))
GLOVE = P.CLOTH
BOOT = P.ramp((66, 54, 84))
INK = P.EYE
SILVER = P.ramp((186, 198, 212), cool=(62, 66, 104))
LOOKS = {  # IRON, DOOR, BRASS, CAPE, LINING, SUIT, BOOT
    'crimson': (IRON, DOOR, BRASS, CAPE, LINING, SUIT, BOOT),
    'green': (P.ramp((136, 150, 170), cool=(44, 48, 84)), P.ramp((164, 178, 196), cool=(58, 64, 100)), SILVER,
              P.ramp((44, 150, 84), cool=(10, 44, 62)), P.ramp((20, 78, 62), cool=(10, 28, 50)),
              P.ramp((74, 86, 104), cool=(26, 28, 58)), P.ramp((52, 60, 78))),
}
GLOW = [(204, 70, 40), (255, 150, 48), (255, 226, 120)]


def mirror(pts):
    return [(2 * CX - x, y) for x, y in pts]


def mask(pts, k=1):
    q = 8
    im = Image.new('L', (SW * k * q, SH * k * q), 0)
    ImageDraw.Draw(im).polygon([(x * k * q, y * k * q) for x, y in pts], fill=255)
    return np.array(im).reshape(SH * k, q, SW * k, q).mean((1, 3)) > 127


def line(*pts, k=1):
    im = Image.new('1', (SW * k, SH * k), 0)
    d = ImageDraw.Draw(im)
    if k > 1 and len(set(pts)) == 1:                           # a single dot becomes a k x k dot
        x, y = pts[0]
        d.rectangle([x * k, y * k, x * k + k - 1, y * k + k - 1], fill=1)
    else:
        d.line([(x * k, y * k) for x, y in pts], fill=1, width=k)
    return np.array(im)


@lru_cache(1024)
def _puff(pts, k, bulge):
    """Mask + light levels 1..4 of a polygon inflated into a rounded form that follows its silhouette."""
    m = mask(pts, k)
    h = np.zeros(m.shape)
    for _ in range(400 * k):
        g = np.pad(h, 1)
        h = np.where(m, (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]) / 4 + 0.25, 0)
    gy, gx = np.gradient(np.pad(np.sqrt(h * 2), 1))
    nx, ny = -gx[1:-1, 1:-1] * bulge, -gy[1:-1, 1:-1] * bulge
    n = np.sqrt(nx * nx + ny * ny + 1)
    return m, P.Volume.level(nx / n, ny / n, 1 / n)


MOUTHS = ('shut', 'half', 'open', 'wide', 'oo')
JAW = {'shut': 0, 'half': 1, 'open': 3, 'wide': 5, 'oo': 5}    # how far the bottom of the safe drops
EYES = {  # (rim of the glow, body, hot centre)
    'off': [(44, 38, 66), (54, 48, 78), (62, 56, 88)],
    'dim': [(110, 44, 50), (166, 78, 48), (206, 120, 60)],
    'on': GLOW,
    'blaze': [(255, 150, 48), (255, 222, 110), (255, 252, 222)],
}


@lru_cache(256)
def painted_sprite(mouth='shut', eyes='on', arms=0.0, sway=0, flare=0, head=0, k=1, look='crimson'):
    """The Baron, (110k + 2) x (140k + 2) RGBA.

    mouth  shut half open wide oo      the jaw of the safe really drops
    eyes   off dim on blaze
    arms   0 = fists on hips .. 1 = both fists thrown up
    sway   -1 0 1   cape hem swing;  flare 0..8  cape blown outwards
    head   vertical head offset in px (nod, recoil)
    k      1 = normal, 2 = natively redrawn at twice the size for close-ups
    look   crimson (original) or green (green cape, silver metal)
    """
    IRON, DOOR, BRASS, CAPE, LINING, SUIT, BOOT = LOOKS[look]
    v = P.Volume(SW * k, SH * k)

    def part(pts, r, bulge=0.8):
        m, lv = _puff(tuple(pts), k, bulge)
        v.put(m, r, lv)

    def shade(m, d, r=None):
        if r is not None:
            m = m & (v.mat == v._m(r))
        v.lvl[m] = np.clip(v.lvl[m] + d, 0, 4)

    def ell(cx, cy, rx, ry, r, **kw):
        v.ellipse(cx * k, cy * k, rx * k, ry * k, r, **kw)

    def box(x0, y0, x1, y1, r, **kw):
        v.box(x0 * k, y0 * k, (x1 + 1) * k - 1, (y1 + 1) * k - 1, r, **kw)

    def cap(a, b, rad, r):
        v.capsule((a[0] * k, a[1] * k), (b[0] * k, b[1] * k), rad * k, r)

    sides = ((lambda p: p), mirror)
    up = lambda pts: [(x, y + head) for x, y in pts]
    # cape: dark lining behind, a crimson sweep on each side with a jagged hem
    part([(34, 66), (76, 66), (90 + flare // 2, 126), (78 + sway, 122), (66 + sway, 127), (55 + sway, 122),
          (44 + sway, 127), (32 + sway, 122), (20 - flare // 2, 126)], LINING, 0.4)
    for i, s in enumerate(sides):
        w = sway if i == 0 else -sway                          # the whole hem swings the same way
        f = min(flare, 6)
        side = [(38, 66), (24, 74), (14 - f // 2, 100), (6 - f + w, 130 - f), (14 - f + w, 127 - f // 2),
                (20 - f // 2 + w, 134 - f // 2), (27 + w, 127), (30, 104), (36, 82)]
        part(s(side), CAPE)
        shade(line(*s([(24, 84), (17 - f // 2 + w, 124)]), k=k), -1, CAPE)
    # tall flared collar, behind the head
    for s in sides:
        part(s([(44, 76), (24, 70), (8, 34), (20, 44), (30, 60)]), CAPE, 0.6)
    # legs and boots
    for x, d in ((45, -1), (65, 1)):
        box(x - 5, 110, x + 4, 128, SUIT)
        box(x - 6, 122, x + 5, 130, BOOT)
        ell(x + d * 2, 132, 9.5, 5, BOOT, clip=lambda a, b: b < 135 * k)
    # barrel chest, waistcoat front
    ell(CX, 92, 20, 24, SUIT)
    part([(48, 72), (62, 72), (59, 84), (55, 90), (51, 84)], GLOVE, 0.5)
    part([(50, 70), (60, 70), (57, 76), (59, 84), (55, 88), (51, 84), (53, 76)], CAPE)
    # brass chain belt with a padlock
    for i in range(9):
        x = 37 + i * 4.5
        ell(x, 104 + 2.4 * (1 - ((x - CX) / 18) ** 2), 2.5, 2, BRASS)
    box(49, 106, 60, 115, BRASS)

    def arm(s):
        a = arms
        el = (lerp2(23, 17, a), lerp2(92, 72, a))
        ha = (lerp2(35, 11, a) - 12 * np.sin(np.pi * a), lerp2(101, 52, a))      # the fist swings out and up
        ha = (max(ha[0], 7), ha[1])
        sh, el, ha = s([(36, 78), el, ha])
        cap(sh, el, 5, SUIT); cap(el, ha, 4.4, SUIT)
        ell(*sh, 7, 6, BRASS)
        ell(*ha, 5.2, 4.8, GLOVE)
        return ha

    hands = [arm(s) for s in sides]
    # head: a steel safe with a raised door, hinges and a bent little crown
    j = JAW[mouth]
    part(up([(38, 11), (35, 2), (46, 7), (55, 0), (64, 7), (75, 2), (72, 11)]), BRASS, 0.7)
    box(22, 10 + head, 87, 66 + j + head, IRON, roundx=0.8, roundy=0.6)
    for x, y in ((22, 10), (87, 10), (22, 66 + j), (87, 66 + j)):
        y += head
        v.mat[y * k:(y + 1) * k, x * k:(x + 1) * k] = -1
    box(28, 16 + head, 81, 60 + j + head, DOOR, roundx=0.5, roundy=0.6)
    for y in (22, 47):
        box(19, y + head, 25, y + 7 + head, BRASS)
    ell(CX, 46.5 + head, 6, 6, BRASS)
    ell(CX, 46.5 + head, 3.2, 3.2, IRON)
    if arms > 0.3:                                             # raised fists pass in front of the head's edge
        for s in sides:
            arm(s)

    a = np.array(v.finish(casters=(BRASS,)))
    b = a[1:-1, 1:-1]

    def ink(m, c=INK):
        b[m & (b[..., 3] > 0), :3] = c

    glow = EYES[eyes]
    for s in sides:                                            # furious glowing slits under heavy brows
        eye = mask(s(up([(34, 25), (51, 33), (51, 38), (46, 40), (36, 37)])), k)
        ink(P.dilate(eye, 2 * k) & ~eye, IRON[0])
        ink(eye, glow[1])
        ink(eye & ~np.roll(eye, 2 * k, 0), glow[0])
        ink(mask(s(up([(40, 31), (47, 34), (47, 37), (41, 36)])), k), glow[2])
        brow = mask(s(up([(31, 20), (35, 20), (52, 28), (52, 33), (48, 33), (31, 25)])), k)
        ink(brow, IRON[1]); ink(brow & ~np.roll(brow, k, 0), IRON[3])
        ink(line(*s(up([(84, 14), (84, 62 + j)])), k=k), IRON[1])
        for y in (13, 63 + j):
            ink(line(*s(up([(25, y), (25, y)])), k=k), IRON[4])  # bolts
        ink(line(*s([(62, 124), (72, 124)]), k=k), BOOT[3])
    for i in range(8):                                         # dial ticks and pointer
        an = i * np.pi / 4
        ink(line(*[(int(CX + 4.8 * np.cos(an)), int(46.5 + 4.8 * np.sin(an)) + head)] * 2, k=k), BRASS[0])
    ink(line((55, 46 + head), (56, 45 + head), k=k), P.CLOTH[4])
    if mouth == 'shut':                                        # coin-slot scowl
        ink(mask(up([(43, 54), (67, 54), (71, 59), (66, 59), (64, 57), (46, 57), (44, 59), (39, 59)]), k))
        ink(line((47, 57 + head), (62, 57 + head), k=k), DOOR[4])
    else:                                                      # the slot opens: dark inside, brass teeth, red tongue
        w, d = {'half': (13, 4), 'open': (14, 7), 'wide': (15, 9), 'oo': (7, 9)}[mouth]
        hole = mask(up([(CX - w + 3, 54), (CX + w - 3, 54), (CX + w, 57), (CX + w, 54 + d - 1), (CX + w - 2, 54 + d),
                        (CX - w + 2, 54 + d), (CX - w, 54 + d - 1), (CX - w, 57)]), k)
        ink(P.dilate(hole, k) & ~hole, IRON[0])
        ink(hole)
        rows = np.arange(SH * k)[:, None] / k
        cols = np.arange(SW * k)[None, :] / k
        if mouth != 'half':
            ink(hole & (rows >= 54 + d - 3 + head) & (np.abs(cols - CX) < w - 4), P.MOUTH)
            ink(hole & (rows >= 54 + d - 2 + head) & (np.abs(cols - CX) < w - 5), P.TONGUE)
        if mouth != 'oo':
            teeth = hole & (rows < 56 + head)
            ink(teeth, BRASS[3]); ink(teeth & ((cols.astype(int) - CX) % 4 == 0), BRASS[1])
    ink(line((54, 109), (55, 109), k=k)); ink(line((54, 110), (55, 110), k=k)); ink(line((54, 112), (54, 111), k=k))
    for hx, hy in hands:                                       # knuckles
        for dx in (-3, 0, 3):
            x, y = int(hx + dx), int(hy)
            ink(line((x, y), (x, y + 2), k=k), P.CLOTH[0])
    return Image.fromarray(a, 'RGBA')


def lerp2(a, b, p):
    return a + (b - a) * p


def frame():
    """A 180 x 320 still: the Baron on a stone floor under a banded dusk sky."""
    W, H, floor = pixel.W, pixel.H, 222
    stops = [(30, 24, 66), (46, 34, 88), (72, 46, 108), (108, 60, 122), (152, 80, 126), (200, 110, 120), (238, 154, 116)]
    a = np.zeros((H, W, 3), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    band = yy / floor * len(stops)
    i = np.clip(band.astype(int), 0, len(stops) - 1)
    up = (band - i > 0.88) & ((xx + yy) % 2 == 0)
    a[:] = np.array(stops, np.uint8)[np.clip(i + up, 0, len(stops) - 1)]
    stone = P.ramp((104, 108, 140))
    y, row = floor, 0
    while y < H:                                               # slabs grow towards the camera
        h = 7 + row * 4
        for x0 in range(-(row % 2) * (h + 6), W, 2 * h + 12):
            x1, y1 = x0 + 2 * h + 12, y + h
            s = (xx >= x0) & (xx < x1) & (yy >= y) & (yy < y1)
            a[s] = P.mix(stone[2 if pixel.hash01(x0 + 99, row) > 0.35 else 1], stone[1], 0.5)
            a[s & ((yy == y) | (xx == x0))] = stone[2]
            a[s & ((yy == y1 - 1) | (xx == x1 - 1))] = stone[0]
        y += h; row += 1
    img = Image.fromarray(a, 'RGB')
    spr, foot = painted_sprite(), 246
    P.local_shadow(img, W // 2 + 3, foot - 9, 92, 8)
    img.paste(spr, ((W - spr.width) // 2, foot - spr.height), spr)
    return img


if __name__ == '__main__':
    out = os.path.join(os.path.dirname(__file__), '..', 'output')
    for im, name in ((frame(), 'villain_frame.png'), (painted_sprite(), 'villain_sprite.png')):
        im.resize((im.width * 6, im.height * 6), Image.NEAREST).save(os.path.join(out, name))
    print('wrote output/villain_frame.png, output/villain_sprite.png')
