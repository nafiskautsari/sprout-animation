"""Channel mascot concepts: three 32x32 pixel characters drawn in the finance palette.

    mascot.sprite('penny', mood='happy', frame=0)  -> outlined RGBA sprite for pixel.blit

Moods: idle, happy (bull run), shock (crash), think. Frames 0-7 loop an idle bob + blink.

    python src/mascot.py   -> build/mascot_sheet.png and build/mascot_<name>.gif
"""
import os

import numpy as np
from PIL import Image

import pixel

S = 32
COL = {
    'ink': (14, 20, 38), 'cream': (238, 234, 218), 'cream2': (196, 192, 178), 'grey': (130, 126, 118),
    'g0': (36, 120, 82), 'g1': (84, 168, 102), 'g2': (120, 190, 96), 'g3': (160, 214, 142),
    'au0': (150, 104, 24), 'au1': (214, 160, 44), 'au2': (246, 206, 84), 'au3': (252, 234, 160),
    'red': (196, 62, 64), 'coral': (232, 120, 96),
    'w0': (98, 58, 44), 'w1': (160, 104, 64), 'w2': (204, 150, 100), 'skin': (240, 196, 160),
    'sky': (164, 196, 224), 'sky2': (112, 150, 196), 'navy': (28, 40, 66), 'navy2': (46, 64, 98),
}
MOODS = ('idle', 'happy', 'shock', 'think')


class Grid:
    """Colour-key grid. (ox, oy) shifts every drawing call, so art designed on the 32x32
    concept canvas can sit on a bigger canvas with room for arms and hats."""

    def __init__(self, w=S, h=S, ox=0, oy=0):
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.c = np.full((h, w), '', object)

    def ell(self, cx, cy, rx, ry, base, shade=None, light=None, ymax=None):
        """Filled ellipse, lit from the top-left: a shade band bottom-right, a small highlight top-left.
        ymax cuts it off below that row (a dome)."""
        cx, cy = cx + self.ox, cy + self.oy
        for y in range(self.h if ymax is None else min(self.h, ymax + self.oy + 1)):
            for x in range(self.w):
                nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if nx * nx + ny * ny > 1:
                    continue
                d = nx * 0.55 + ny * 0.85
                c = base
                if shade and d > 0.5:
                    c = shade
                elif light and d < -0.62:
                    c = light
                self.c[y, x] = c

    def px(self, pts, c):
        for x, y in pts:
            x, y = x + self.ox, y + self.oy
            if 0 <= x < self.w and 0 <= y < self.h:
                self.c[y, x] = c

    def rect(self, x0, y0, x1, y1, c):
        x0, x1, y0, y1 = x0 + self.ox, x1 + self.ox, max(y0 + self.oy, 0), y1 + self.oy
        self.c[y0:y1 + 1, max(x0, 0):x1 + 1] = c

    def outline(self):
        solid = self.c != ''
        ring = pixel.dilate(solid) & ~solid
        self.c[ring] = 'ink'

    def image(self, dy=0):
        a = np.zeros((self.h + 2, self.w, 4), np.uint8)
        for y, x in zip(*np.nonzero(self.c != '')):
            if 0 <= y + dy + 1 < self.h + 2:
                a[y + dy + 1, x] = COL[self.c[y, x]] + (255,)
        return Image.fromarray(a, 'RGBA')


def eyes(g, pos, mood, blink):
    for ex, ey in pos:
        if mood == 'happy':                       # ^ ^
            g.px([(ex, ey + 1), (ex + 1, ey), (ex + 2, ey + 1)], 'ink')
        elif mood == 'shock':                     # wide ring eyes
            g.rect(ex, ey, ex + 2, ey + 2, 'ink')
            g.px([(ex + 1, ey + 1)], 'cream')
        elif blink:
            g.rect(ex, ey + 2, ex + 1, ey + 2, 'ink')
        elif mood == 'think':                     # glancing up
            g.rect(ex + 1, ey - 1, ex + 2, ey + 1, 'ink')
            g.px([(ex + 1, ey - 1)], 'cream')
        else:
            g.rect(ex, ey, ex + 1, ey + 2, 'ink')
            g.px([(ex, ey)], 'cream')


def mouth(g, x, y, mood, idle=True):
    if mood == 'happy':
        g.px([(x, y), (x + 1, y)], 'ink')
        g.px([(x, y + 1), (x + 1, y + 1)], 'red')
    elif mood == 'shock':
        g.rect(x, y, x + 1, y + 1, 'ink')
    elif mood == 'think':
        g.px([(x + 1, y)], 'ink')
    elif idle:
        g.px([(x - 1, y), (x + 2, y), (x, y + 1), (x + 1, y + 1)], 'ink')


def props(g, mood, frame, top=3):
    """Mood signs above the head: green up-arrow, red down-arrow + sweat drop, thought dots."""
    arrow = [(28, 28), (27, 29), (26, 30), (28, 28), (28, 28)]       # x-span per row, head first
    if mood == 'happy':
        for i, (x0, x1) in enumerate(arrow):
            g.rect(x0, top + i, x1, top + i, 'g1')
        if frame % 4 < 2:
            g.px([(3, top + 1), (2, top + 2), (4, top + 2), (3, top + 3), (3, top + 2)], 'au3')
    elif mood == 'shock':
        for i, (x0, x1) in enumerate(arrow[::-1]):
            g.rect(x0, top + i, x1, top + i, 'red')
        g.px([(5, top + 4), (4, top + 5), (5, top + 5), (5, top + 6), (4, top + 6)], 'sky')
    elif mood == 'think':
        dots = [(26, top + 4, 0), (28, top + 2, 1), (30, top - 1, 1)]
        for i, (x, y, r) in enumerate(dots):
            if frame % 8 >= i * 2:
                g.rect(x, max(y, 0), x + r, max(y, 0) + r, 'cream')


# ---------------------------------------------------------------- the three concepts
def penny(mood, frame, blink):
    """Piggy-bank robot: round and soft like Baymax, coin always ready in its head slot."""
    g = Grid()
    coin_up = 1 if (mood == 'happy' and frame % 4 < 2) else 0
    g.ell(15.5, 6 - coin_up, 3, 3.2, 'au2', 'au1', 'au3')
    g.px([(7, 8), (8, 8), (7, 9), (8, 9), (9, 9), (7, 10), (8, 10), (9, 10), (10, 10)], 'cream')
    g.px([(23, 8), (24, 8), (22, 9), (23, 9), (24, 9), (21, 10), (22, 10), (23, 10), (24, 10)], 'cream')
    g.rect(9, 26, 11, 29, 'cream2')
    g.rect(20, 26, 22, 29, 'cream2')
    g.ell(15.5, 18.5, 11, 9.5, 'cream', 'cream2')
    g.outline()
    g.px([(8, 9), (23, 9)], 'coral')
    g.rect(13, 10, 18, 10, 'ink')                                   # coin slot
    g.px([(15, 5 - coin_up), (15, 6 - coin_up), (15, 7 - coin_up)], 'au1')
    g.ell(15.5, 21.5, 3.5, 2.3, 'coral')
    g.px([(14, 21), (17, 21)], 'ink')
    g.px([(7, 20), (8, 20), (23, 20), (24, 20)], 'coral')
    eyes(g, [(10, 15), (20, 15)], mood, blink)
    if mood in ('happy', 'shock', 'think'):
        mouth(g, 15, 24, mood)
    props(g, mood, frame)
    return g


def moolah(mood, frame, blink):
    """Baby bull calf with golden horns; the 'bull market' in person (a bear cousin can cover crashes)."""
    g = Grid()
    g.rect(10, 26, 12, 29, 'w1')
    g.rect(19, 26, 21, 29, 'w1')
    g.ell(15.5, 25, 7, 4.5, 'w1', 'w0', 'w2')
    ear = 1 if (mood == 'shock') else 0
    g.ell(4, 12 + ear, 3.2, 1.7, 'w1', 'w0')
    g.ell(27, 12 + ear, 3.2, 1.7, 'w1', 'w0')
    g.ell(8.5, 5, 1.6, 2.4, 'au2', 'au1', 'au3')
    g.ell(22.5, 5, 1.6, 2.4, 'au2', 'au1', 'au3')
    g.ell(15.5, 14, 10, 8, 'w1', 'w0', 'w2')
    g.outline()
    g.px([(3, 12 + ear), (4, 12 + ear), (26, 12 + ear), (27, 12 + ear)], 'coral')
    g.px([(14, 6), (15, 5), (16, 6), (17, 5), (15, 6), (16, 7)], 'w0')   # forehead tuft
    g.ell(15.5, 18.5, 6, 3.4, 'skin', 'w2')
    g.px([(13, 18), (18, 18)], 'ink')
    rows = [(15, 16), (14, 17), (13, 18), (15, 16)]               # belly badge: up-arrow, flips red on a crash
    if mood == 'shock':
        rows = rows[::-1]
    for i, (x0, x1) in enumerate(rows):
        g.rect(x0, 24 + i, x1, 24 + i, 'red' if mood == 'shock' else 'g1')
    eyes(g, [(9, 11), (20, 11)], mood, blink)
    g.px([(7, 15), (8, 15), (23, 15), (24, 15)], 'coral')
    if mood in ('happy', 'shock', 'think'):
        mouth(g, 15, 20, mood)
    props(g, mood, frame, top=1)
    return g


def sprout(mood, frame, blink):
    """Gold-coin seedling, the Baby Groot of compound interest: its leaves grow as your money does."""
    g = Grid()
    sway = 1 if frame % 4 < 2 else 0
    g.rect(15, 6, 16, 11, 'g0')
    g.ell(11.5, 6 + sway, 3.6, 2, 'g2', 'g1', 'g3')
    g.ell(20, 5 - sway + 1, 3.6, 2, 'g2', 'g1', 'g3')
    g.rect(11, 27, 13, 29, 'au1')
    g.rect(18, 27, 20, 29, 'au1')
    g.ell(5.5, 21, 1.6, 1.4, 'au2', 'au1')
    g.ell(25.5, 21 - (2 if mood == 'happy' else 0), 1.6, 1.4, 'au2', 'au1')
    g.ell(15.5, 19, 9.5, 9.5, 'au2', 'au1', 'au3')
    g.outline()
    for y in range(S):                                              # coin rim
        for x in range(S):
            r = np.hypot(x + 0.5 - 15.5, y + 0.5 - 19) / 9.5
            if 0.8 < r < 0.9 and g.c[y, x] != 'ink':
                g.c[y, x] = 'au1' if g.c[y, x] != 'au1' else 'au0'
    g.px([(15, 11), (16, 11)], 'g0')
    eyes(g, [(11, 16), (19, 16)], mood, blink)
    g.px([(9, 20), (10, 20), (21, 20), (22, 20)], 'coral')
    mouth(g, 15, 21, mood)
    props(g, mood, frame)
    return g


CHARACTERS = {
    'penny': (penny, 'PENNY', 'PIGGY-BANK ROBOT'),
    'moolah': (moolah, 'MOOLAH', 'BABY BULL'),
    'sprout': (sprout, 'SPROUT', 'COIN SEEDLING'),
}
BOB = (0, 0, 0, 1, 1, 1, 0, 0)


def sprite(name, mood='idle', frame=0):
    g = CHARACTERS[name][0](mood, frame, blink=frame % 8 == 6)
    return g.image(dy=BOB[frame % 8])


# ---------------------------------------------------------------- previews
def sheet(path, scale=8):
    cell, pad, head = S * scale, 24, 64
    w = pad + len(MOODS) * (cell + pad)
    h = 70 + len(CHARACTERS) * (head + cell + 40)
    img = Image.new('RGB', (w, h), COL['navy'])
    pixel.draw_text(img, 'CHANNEL MASCOT CONCEPTS', w // 2, 36, col=COL['au2'], scale=4, outline=COL['ink'])
    y = 70
    for name, (_, title, kind) in CHARACTERS.items():
        pixel.draw_text(img, f'{title}  -  {kind}', pad, y + 30, col=COL['cream'], scale=3,
                        outline=COL['ink'], anchor='lm')
        y += head
        for i, mood in enumerate(MOODS):
            x = pad + i * (cell + pad)
            img.paste(COL['navy2'], (x, y, x + cell, y + cell))
            spr = sprite(name, mood, 4).resize((S * scale, (S + 2) * scale), Image.NEAREST)
            img.paste(spr, (x, y - scale), spr)
            pixel.draw_text(img, mood.upper(), x + cell // 2, y + cell + 18, col=COL['sky'], scale=2,
                            outline=COL['ink'])
        y += cell + 40
    img.save(path)


def gif(name, path, scale=10):
    frames = []
    for mood in MOODS:
        for f in range(16):
            bg = Image.new('RGB', (S * scale, (S + 2) * scale), COL['navy2'])
            spr = sprite(name, mood, f).resize(bg.size, Image.NEAREST)
            bg.paste(spr, (0, 0), spr)
            frames.append(bg)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=140, loop=0)


if __name__ == '__main__':
    out = os.path.join(os.path.dirname(__file__), '..', 'build')
    sheet(os.path.join(out, 'mascot_sheet.png'))
    for n in CHARACTERS:
        gif(n, os.path.join(out, f'mascot_{n}.gif'))
    print('wrote build/mascot_sheet.png + mascot_*.gif')
