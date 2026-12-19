"""Costume layers for Sprout. Use them through sprout.py: painted_sprite(outfit='vaultmask'), and so on.

    boxmask    cardboard box dressed up as Baron Vault: crayon eyes, bottle-cap dial, paper crown
    vaultmask  round steel safe-door mask with bolted portholes; Sprout's own eyes and mouth show through
    teatowel   homemade hero: tea-towel cape on a clothes peg, saucepan helmet, odd socks
    super      Super Sprout: leaf-green cape, cream tunic, belt with a little watering can

Each layer is drawn over or behind the finished sprite, so Sprout's body never changes.
Coordinates are sprout.py's 32x32 concept grid."""
import numpy as np
from PIL import Image, ImageDraw

NAMES = ('boxmask', 'vaultmask', 'teatowel', 'super')
INK = (34, 22, 44)
CARD = [(122, 78, 52), (170, 116, 72), (204, 150, 96), (232, 186, 130)]
STEEL = [(62, 72, 108), (98, 112, 148), (142, 158, 188), (196, 210, 228)]
BRASS = [(146, 84, 52), (204, 138, 50), (244, 190, 74), (255, 232, 150)]
GREEN = [(28, 84, 70), (44, 124, 76), (84, 172, 88), (142, 212, 112)]
CREAM = [(176, 150, 142), (222, 204, 180), (246, 236, 212), (255, 252, 238)]
CRAYON = (222, 66, 52)


class Layer:
    def __init__(self, size, off):
        self.im = Image.new('RGBA', size, (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.ox, self.oy = off

    def px(self, pts, c):
        for x, y in pts:
            self.d.point((x + self.ox, y + self.oy), fill=c + (255,))

    def rect(self, x0, y0, x1, y1, c):
        self.d.rectangle([x0 + self.ox, y0 + self.oy, x1 + self.ox, y1 + self.oy], fill=c + (255,))

    def shade(self, inside, colour):
        """Fill every pixel where inside(x, y) is true with colour(x, y)."""
        for y in range(self.im.height):
            for x in range(self.im.width):
                cx, cy = x - self.ox, y - self.oy
                if inside(cx, cy):
                    self.im.putpixel((x, y), colour(cx, cy) + (255,))

    def sub(self):
        return Layer(self.im.size, (self.ox, self.oy))

    def merge(self, other):
        self.im.alpha_composite(other.im)

    def outline(self):
        a = np.array(self.im)
        s = np.pad(a[..., 3] > 0, 1)
        near = s[:-2, 1:-1] | s[2:, 1:-1] | s[1:-1, :-2] | s[1:-1, 2:]
        a[near & (a[..., 3] == 0)] = INK + (255,)
        self.im = Image.fromarray(a, 'RGBA')
        self.d = ImageDraw.Draw(self.im)


def _cape(l, frame, colour):
    sway = 1 if frame % 4 < 2 else 0

    def inside(x, y):
        if not 14 <= y <= 30:
            return False
        flare = (y - 14) * 0.36
        hem = 30 - ((x + sway) // 4 % 2)
        return 5 - flare - sway * (y > 24) <= x <= 26 + flare and y <= hem
    l.shade(inside, colour)
    l.outline()


def _feet(pose, f):
    lx, ly, rx, ry = {0: (-1, 1, 0, 0), 2: (0, 0, 1, 1)}.get(f % 4, (0,) * 4) if pose == 'walk' else (0,) * 4
    return (11 + lx, -ly), (18 + rx, -ry)


def _boxmask(l):
    l.rect(6, 11, 25, 24, CARD[2])
    l.rect(6, 9, 25, 10, CARD[3])                                   # top flap catches the light
    l.rect(23, 11, 25, 24, CARD[1])
    l.rect(6, 23, 25, 24, CARD[1])
    l.rect(14, 9, 17, 10, (236, 220, 176))                          # packing tape
    l.outline()
    c = l.sub()                                                     # paper crown, taped to the front
    c.rect(9, 10, 22, 11, BRASS[2])
    for x in (9, 13, 17, 21):
        c.rect(x, 8, x + 1, 9, BRASS[3])
    c.rect(9, 11, 22, 11, BRASS[1])
    c.outline()
    l.merge(c)
    for s in (0, 1):                                                # crayon eyes, slanting in
        for i in range(5):
            x = 8 + i if s == 0 else 23 - i
            l.rect(x, 13 + i // 2, x, 16, CRAYON if i % 2 == 0 else (244, 140, 60))
    l.px([(14, 18), (17, 18), (14, 19), (17, 19), (15, 17), (16, 17), (15, 20), (16, 20)], BRASS[1])
    l.rect(15, 18, 16, 19, BRASS[3])                                # bottle-cap dial
    l.px([(11, 23), (12, 22), (13, 22), (14, 22), (15, 22), (16, 22), (17, 22), (18, 22), (19, 22), (20, 23)], CRAYON)


def _vaultmask(l):
    def r(x, y, cx, cy):
        return np.hypot(x - cx, y - cy)

    def door(x, y):
        holes = r(x, y, 11.5, 17) <= 2.6 or r(x, y, 19.5, 17) <= 2.6 or (13 <= x <= 18 and 21 <= y <= 23)
        return r(x, y, 15.5, 18.5) <= 9.2 and not holes

    def steel(x, y):
        eye = min(r(x, y, 11.5, 17), r(x, y, 19.5, 17))
        if eye <= 3.8:                                              # porthole rims
            return INK if eye <= 3.2 else STEEL[3] if y < 17 else STEEL[0]
        if r(x, y, 15.5, 18.5) > 8.2:
            return STEEL[1] if x + y < 34 else STEEL[0]
        lit = (15.5 - x) + (18.5 - y)
        return STEEL[3] if lit > 8 else STEEL[2] if lit > -3 else STEEL[1]
    l.shade(door, steel)
    l.px([(x, 20) for x in range(13, 19)] + [(12, 21), (12, 22), (19, 21), (19, 22)], STEEL[0])
    h = l.sub()                                                     # one brass hinge, above the arm
    h.rect(4, 13, 6, 16, BRASS[2])
    h.rect(4, 16, 6, 16, BRASS[1])
    h.px([(4, 13), (5, 13)], BRASS[3])
    h.outline()
    l.merge(h)
    l.rect(14, 11, 17, 14, BRASS[1])                                # combination dial on the forehead
    l.rect(15, 12, 16, 13, BRASS[3])
    l.px([(15, 11)], INK)
    l.px([(9, 23), (22, 23), (12, 26), (19, 26)], STEEL[3])         # rivets


def _towel(x, y):
    if x % 7 == 2 or y % 6 == 2:
        return (92, 168, 190) if x < 22 else (66, 130, 162)
    return CREAM[2] if x < 22 else CREAM[1]


def _teatowel(l, pose, frame):
    for i, (x, dy) in enumerate(_feet(pose, frame)):                # odd socks
        a, b = [((224, 84, 72), CREAM[2]), ((112, 92, 176), (244, 190, 74))][i]
        for y in range(28, 31):
            l.rect(x, y + dy, x + 2, y + dy, a if y % 2 == 0 else b)
    for x in range(8, 24):                                          # towel corners meeting under the chin
        y = 25 - abs(x - 15.5) * 0.28
        l.rect(x, int(y), x, int(y) + 1, _towel(x, int(y)))
    l.rect(14, 24, 17, 27, CARD[2])                                 # clothes peg
    l.rect(14, 24, 14, 27, CARD[3])
    l.px([(15, 27), (16, 27), (15, 26)], INK)
    l.rect(14, 25, 17, 25, STEEL[2])

    def pan(x, y):
        return (((x - 15.5) / 8.6) ** 2 + ((y - 13) / 5.4) ** 2 <= 1 and y <= 12) or (6 <= x <= 25 and 12 <= y <= 13)
    q = l.sub()
    q.shade(pan, lambda x, y: STEEL[0] if y == 13 else STEEL[3] if x < 11 else STEEL[2] if x < 19 else STEEL[1])
    q.rect(26, 11, 31, 12, (112, 76, 84))                           # handle sticking out sideways
    q.rect(26, 11, 31, 11, (156, 108, 104))
    q.px([(19, 10), (20, 11), (20, 10)], STEEL[0])                  # dent
    q.outline()
    l.merge(q)


def _super(l):
    def tunic(x, y):
        return np.hypot(x - 15.5, y - 19) <= 9.4 and y >= 25 - max(0, abs(x - 15.5) - 3) * 0.35
    l.shade(tunic, lambda x, y: CREAM[3] if x < 11 else CREAM[2] if x < 20 else CREAM[1])
    for x in range(8, 24):
        if np.hypot(x - 15.5, 27 - 19) <= 9.4:
            l.px([(x, 27)], CARD[0])
    l.rect(15, 26, 16, 27, BRASS[2])                                # buckle
    l.px([(7, 23), (8, 24), (9, 24), (22, 24), (23, 24), (24, 23)], GREEN[2])   # cape collar
    w = l.sub()                                                     # watering can
    w.rect(22, 25, 26, 29, (72, 150, 176))
    w.rect(22, 25, 22, 29, (150, 214, 226))
    w.px([(27, 27), (28, 26), (29, 25), (30, 25), (29, 24)], (112, 188, 206))
    w.px([(23, 23), (24, 23), (25, 23), (22, 24), (26, 24)], (150, 214, 226))
    w.outline()
    l.merge(w)


class _Arms:
    """Stands in for sprout.py's grid and records where it puts the arms."""

    def __init__(self):
        self.at = []

    def ell(self, cx, cy, rx, ry, *_):
        self.at.append((cx, cy, rx, ry))


def _arms_in_front(l, mood, pose, frame):
    """The box is wider than Sprout, so its arms are drawn again on top, nudged out to the edge."""
    import sprout
    rec = _Arms()
    sprout._arms(rec, mood, pose, frame)
    for cx, cy, rx, ry in rec.at:
        cx += -1.5 if cx < 15.5 else 1.5
        a = l.sub()
        a.shade(lambda x, y: ((x + 0.5 - cx) / (rx + 0.4)) ** 2 + ((y + 0.5 - cy) / (ry + 0.4)) ** 2 <= 1,
                lambda x, y: BRASS[3] if y + 0.5 < cy - 0.4 else BRASS[2] if y + 0.5 < cy + 0.9 else BRASS[1])
        a.outline()
        l.merge(a)


def dress(im, outfit, mood, pose, frame, off):
    """Return the sprite (before its idle bob) wearing the costume. off = where concept (0, 0) sits in im."""
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    if outfit in ('teatowel', 'super'):
        back = Layer(im.size, off)
        _cape(back, frame, _towel if outfit == 'teatowel' else
              lambda x, y: GREEN[0] if x % 6 == 0 else GREEN[2] if x < 20 else GREEN[1])
        out.alpha_composite(back.im)
    out.alpha_composite(im)
    front = Layer(im.size, off)
    if outfit == 'teatowel':
        _teatowel(front, pose, frame)
    else:
        {'boxmask': _boxmask, 'vaultmask': _vaultmask, 'super': _super}[outfit](front)
    if outfit == 'boxmask':
        _arms_in_front(front, mood, pose, frame)
    out.alpha_composite(front.im)
    if outfit != 'super':                                           # the leaves always poke out of the headwear
        a, b = np.array(im), np.array(out)
        rgb = a[..., :3].astype(int)
        leaf = (a[..., 3] > 0) & (rgb[..., 1] > rgb[..., 0] + 8) & (rgb[..., 1] > rgb[..., 2] + 8)
        leaf[off[1] + 9:] = False
        b[leaf] = a[leaf]
        out = Image.fromarray(b, 'RGBA')
    return out
