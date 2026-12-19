"""The nine scenes of the video. Each scene function draws one frame for global time t."""
import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from pixel import *
from timeline import CUTS, DURATION, SCENES, SHAKES, STAMPS, MONEY, money_at, step_at

MASCOT = os.environ.get('MASCOT', 'kid')   # 'sprout': the channel mascot plays the kid's part
KID_UP = 20 if MASCOT == 'sprout' else 0    # Sprout is shorter: lift it where it peeks over a counter or window
BAG_AT = (110, 192) if MASCOT == 'sprout' else (90, 186)   # money bag in step 3: beside Sprout's hand, not its face
_FRAME = [0]                                # current video frame, for the mascot's bob / blink / lip-sync

if MASCOT == 'sprout':
    import sprout as _sprout

    _MOOD = {'grin': 'happy', 'happy': 'idle', 'o': 'shock', 'wink': 'wink', 'sad': 'sad',
             'tongue': 'happy', 'money': 'money'}
    _POSE = {'idle': 'stand', 'wave': 'wave', 'cheer': 'cheer', 'walk': 'walk', 'run': 'walk',
             'hold': 'stand', 'point': 'point'}

    @lru_cache(None)
    def _talk():
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return _sprout.mouth_track(os.path.join(root, 'vo.mp3'), FPS)

    def kid(pose='idle', face='happy', step=0, helmet=False, sweat=False):
        """Drop-in for pixel.kid: Sprout is drawn at full size where the kid is blitted at scale 2
        (through blit's .hi hook) and at half size where the kid is blitted at scale 1."""
        fi = _FRAME[0]
        a = int(fi / FPS * 7)
        talk = _talk()
        draw = _sprout.painted_sprite if PAINTED else _sprout.sprite
        mood, spose, frame = _MOOD.get(face, 'idle'), _POSE.get(pose, 'stand'), step if pose in ('walk', 'run') else a
        outfit, blink = 'space' if helmet else None, a % 22 == 0
        hi = draw(mood, spose, frame, outfit=outfit, talk=talk[fi] if fi < len(talk) else 0, blink=blink, signs=False)
        hi = hi.crop((0, 0, hi.width, 39))          # feet on the bottom row so blit's 'mb' anchor grounds them
        lo = _sprout.mini_sprite(mood, spose, frame, outfit=outfit, blink=blink, painted=PAINTED)
        lo.hi = hi
        return lo

SHIFT = 18                  # scenes are drawn 18px higher than shown, freeing the bottom for captions
HUD_POS = (98, 34 - SHIFT)  # where flying coins land: the money counter (scene coordinates)
SKY_T, SKY_B = (86, 170, 255), (196, 234, 255)
HOT_T, HOT_B = (236, 84, 48), (255, 204, 112)


# ---------------------------------------------------------------- shared backgrounds
HOUSES = [(-6, 40, 58, (232, 200, 160), 'R'), (36, 36, 76, (170, 200, 230), 'N'),
          (74, 36, 52, (240, 170, 150), 'B'), (112, 32, 84, (200, 230, 180), 'R'),
          (146, 40, 62, (250, 230, 170), 'N')]


@lru_cache(None)
def town_bg(heat_q=0, sun=True):
    heat = heat_q / 10
    img = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(img)
    vgrad(img, 0, 182, lerpc(SKY_T, HOT_T, heat), lerpc(SKY_B, HOT_B, heat))
    for cx, r in [(20, 70), (110, 80), (185, 60)]:
        d.ellipse([cx - r, 140, cx + r, 220], fill=lerpc((130, 196, 130), (204, 150, 92), heat))
    for x, w, h, col, roof in HOUSES:
        top = 182 - h
        d.rectangle([x, top, x + w, 182], fill=col, outline=C('K'))
        if SHADED:
            d.rectangle([x + w - 6, top + 1, x + w - 1, 181], fill=dk(col))
            d.rectangle([x + 1, top + 1, x + w - 7, top + 2], fill=dk(col))
        d.polygon([(x - 3, top), (x + w + 3, top), (x + w // 2, top - 14)], fill=C(roof), outline=C('K'))
        if SHADED:
            d.polygon([(x + w // 2, top - 13), (x + w + 2, top - 1), (x + w // 2, top - 1)], fill=dk(roof))
        for wy in range(top + 6, 164, 14):
            for wx in range(x + 5, x + w - 8, 12):
                d.rectangle([wx, wy, wx + 6, wy + 7], fill=C('c'), outline=C('K'))
                d.point((wx + 2, wy + 2), fill=C('w'))
                if SHADED:
                    d.line([(wx + 1, wy + 1), (wx + 5, wy + 1)], fill=dk('c'))
                    d.line([(wx - 1, wy + 8), (wx + 7, wy + 8)], fill=lt(col))
        d.rectangle([x + w // 2 - 4, 170, x + w // 2 + 4, 182], fill=C('N'), outline=C('K'))
    d.rectangle([0, 182, W, GROUND], fill=C('l'))
    for x in range(0, W, 14):
        d.line([(x, 182), (x, GROUND)], fill=C('e'))
    d.line([(0, 182), (W, 182)], fill=C('e'))
    d.rectangle([0, GROUND + 1, W, H], fill=C('g'))
    d.line([(0, GROUND + 1), (W, GROUND + 1)], fill=C('G'))
    speckle(img, GROUND + 4, H, 'G', 160, 11)
    return img


def clouds(img, t, y0=72):
    for i, (bx, y, w) in enumerate([(10, y0, 34), (90, y0 + 22, 26), (150, y0 + 6, 30)]):
        x = (bx + t * (3 + i)) % (W + 60) - 30
        blit(img, cloud(w), x, y, anchor='mm')


@lru_cache(None)
def store_bg():
    img = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, GROUND], fill=(238, 226, 196))
    d.rectangle([0, 0, W, 64], fill=(214, 236, 220))
    d.line([(0, 64), (W, 64)], fill=C('e'))
    d.rectangle([44, 68, 136, 84], fill=C('r'), outline=C('k'))
    draw_text(img, 'GROCERY', 90, 76, 'w', outline=None)
    for sy in SHELVES:
        d.rectangle([0, sy - 26, W, sy], fill=(222, 204, 170))
        d.rectangle([0, sy, W, sy + 3], fill=C('n'), outline=C('N'))
    for y in range(GROUND, H, 10):
        for x in range(0, W, 10):
            d.rectangle([x, y, x + 9, y + 9], fill=TILES[(x + y) // 10 % 2])
    d.line([(0, GROUND), (W, GROUND)], fill=C('e'))
    return img


SHELVES = (110, 138, 166)
TILES = ((232, 176, 136), (146, 88, 52)) if SHADED else ((214, 190, 148), (196, 168, 128))


@lru_cache(None)
def marathon_bg():
    img = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(img)
    vgrad(img, 0, 118, SKY_T, SKY_B, bands=8)
    for i in range(12):
        x = i * 16 - 4
        h = 10 + int(hash01(i, 40) * 22)
        d.rectangle([x, 118 - h, x + 13, 118], fill=(150, 176, 210))
    d.rectangle([0, 118, W, H], fill=C('g'))
    speckle(img, 122, H, 'G', 120, 41)
    left = lambda y: lerp(80, -50, (y - 118) / (H - 118))
    right = lambda y: lerp(100, 230, (y - 118) / (H - 118))
    d.polygon([(80, 118), (100, 118), (230, H), (-50, H)], fill=C('E'))
    d.line([(80, 118), (-50, H)], fill=C('l')); d.line([(100, 118), (230, H)], fill=C('l'))
    for k in range(9):
        y = 118 + (k / 9) ** 1.7 * 200
        h = 1 + k
        d.rectangle([89 - k // 3, y, 90 + k // 3, y + h], fill=C('w'))
    for row, y in enumerate(range(168, 176, 4)):
        for i, x in enumerate(range(int(left(y)), int(right(y)), 4)):
            d.rectangle([x, y, x + 3, y + 3], fill=C('w' if (i + row) % 2 else 'k'))
    for px in (20, 152):
        d.rectangle([px, 66, px + 8, 180], fill=C('r'), outline=C('k'))
        if SHADED:
            d.rectangle([px + 5, 85, px + 7, 179], fill=dk('r')); d.line([(px + 1, 85), (px + 1, 179)], fill=lt('r'))
    d.rectangle([14, 62, 166, 84], fill=C('r'), outline=C('k'))
    if SHADED:
        d.rectangle([15, 80, 165, 83], fill=dk('r')); d.line([(15, 63), (165, 63)], fill=lt('r'))
    draw_text(img, 'FINISH', 90, 73, 'w', scale=2)
    return img


@lru_cache(None)
def yard_bg():
    img = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(img)
    vgrad(img, 0, 190, SKY_T, SKY_B)
    d.rectangle([4, 120, 12, 190], fill=C('N'), outline=C('k'))
    for cx, cy, r in [(8, 104, 22), (26, 118, 16), (-6, 120, 14)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=C('G'), outline=C('k'))
        if SHADED:
            d.chord([cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1], 20, 160, fill=dk('G'))
            d.ellipse([cx - r // 2 - 3, cy - r // 2 - 3, cx - r // 2 + 3, cy - r // 2 + 2], fill=lt('G'))
    d.rectangle([0, 166, W, 170], fill=C('l')); d.rectangle([0, 182, W, 186], fill=C('l'))
    for x in range(30, W, 9):
        d.polygon([(x, 160), (x + 3, 156), (x + 6, 160), (x + 6, 194), (x, 194)], fill=C('w'), outline=C('e'))
    d.rectangle([0, GROUND + 1, W, H], fill=C('g'))
    d.line([(0, GROUND + 1), (W, GROUND + 1)], fill=C('G'))
    speckle(img, GROUND + 4, H, 'G', 160, 51)
    return img


MOON_C, MOON_R = (90, 430), 265


def moon_y(x):
    return MOON_C[1] - math.sqrt(MOON_R ** 2 - (x - MOON_C[0]) ** 2)


@lru_cache(None)
def space_bg(earth=True):
    img = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(img)
    vgrad(img, 0, H, (8, 6, 26), (44, 30, 86), bands=12)
    for i in range(110):
        x, y = int(hash01(i, 60) * W), int(hash01(i, 61) * 200)
        d.point((x, y), fill=C('w' if i % 3 else 'l'))
    if earth:
        d.ellipse([18, 72, 54, 108], fill=C('b'), outline=C('k'))
        for cx, cy, rx, ry in [(30, 84, 7, 5), (42, 96, 6, 7), (26, 99, 4, 3)]:
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=C('g'))
        d.arc([18, 72, 54, 108], 200, 290, fill=C('w'))
    cx, cy = MOON_C
    d.ellipse([cx - MOON_R, cy - MOON_R, cx + MOON_R, cy + MOON_R], fill=C('e'), outline=C('l'))
    for i in range(16):
        x = int(hash01(i, 62) * W)
        y = int(moon_y(x) + 8 + hash01(i, 63) * 120)
        r = 3 + int(hash01(i, 64) * 9)
        d.ellipse([x - r, y - r // 2, x + r, y + r // 2], fill=C('E'), outline=C('l'))
        if SHADED:
            d.arc([x - r, y - r // 2, x + r, y + r // 2], 180, 300, fill=dk('E'))
    speckle(img, 180, H, 'l', 90, 65)
    return img


def twinkle(img, t):
    d = ImageDraw.Draw(img)
    for i in range(8):
        if int(t * 4 + i * 1.7) % 3 == 0:
            x, y = int(hash01(i, 70) * W), int(60 + hash01(i, 71) * 110)
            d.line([(x - 1, y), (x + 1, y)], fill=C('w')); d.line([(x, y - 1), (x, y + 1)], fill=C('w'))


def flame(img, x, y, t, size=1):
    d = ImageDraw.Draw(img)
    f = 1 if int(t * 20) % 2 else 0
    L = (14 + f * 5) * size
    w = 5 * size
    d.polygon([(x - w, y), (x + w, y), (x, y + L)], fill=C('o'))
    d.polygon([(x - w // 2, y), (x + w // 2, y), (x, y + L * 0.6)], fill=C('y'))


def lemon_tower(img, cx, h):
    """Pyramid of lemons behind the stand, h pixels tall."""
    rows = int(h // 6)
    for r in range(rows):
        n = max(1, (7 if PAINTED else 9) - r // 2)
        for j in range(n):
            sp = 9 if PAINTED else 8
            blit(img, LEMON, cx - (n - 1) * sp // 2 + j * sp, GROUND - r * 6, anchor='mb')


def flash(img, t, t0, dur=0.07, col='w'):
    if t0 <= t < t0 + dur:
        img.paste(C(col), (0, 0, W, H))


# ---------------------------------------------------------------- 0. hook
def s_hook(img, t):
    img.paste(town_bg(0))
    clouds(img, t)
    big = 2.42 <= t < 3.6
    hop = -int(5 * math.sin(math.pi * prog(t, 5.1, 5.35)))
    bob = int(t * 3) % 2
    face = 'wink' if 6.3 <= t < 7.6 else 'grin'

    def behind(im):
        blit(im, kid('cheer' if big else 'wave', face), 90, 158 + bob + hop - KID_UP, scale=2)
        bx, by = (90, 114) if big else (106, 118)
        blit(im, bill(), bx + round(math.sin(t * 6)), by + bob + hop)
    draw_stand(img, 90, GROUND + 2 + hop, 2, behind=behind)

    draw_text(img, 'HOW TO:', 90, 57, 'w')
    full = '$20 > $100K'
    x0 = 90 - text_size(full, 2)[0] // 2
    if t >= 0.9:
        dy = round(10 * (1 - back_out(prog(t, 0.9, 1.1))))
        draw_text(img, '$20', x0, 74 + dy, 'w', scale=2, anchor='lm', shadow='K')
    if t >= 2.42:
        dy = round(10 * (1 - back_out(prog(t, 2.42, 2.62))))
        draw_text(img, '> $100K', x0 + text_size(full, 2)[0], 74 + dy, 'y', scale=2, anchor='rm', shadow='K')
    if 2.42 <= t < 4.5:
        for i in range(6):
            sparkle(img, 20 + hash01(i, 1) * 140, 64 + hash01(i, 2) * 24, t + i * 0.13, 'y')


# ---------------------------------------------------------------- 1. buy every lemon
def s_step1(img, t):
    if t < 12.30:
        img.paste(store_bg())
        kx = lerp(-70, 240, prog(t, 9.4, 12.25))
        cart_x = kx + 46
        total = removed = 0
        for si, sy in enumerate(SHELVES):
            for x in range(8, 176, 8):
                total += 1
                if x < cart_x:
                    removed += 1
                else:
                    blit(img, LEMON, x, sy + 1, anchor='mb')
        if t >= 9.4:
            step = int(t * 8)
            blit(img, kid('walk', 'grin', step), kx, GROUND + 10 + (step % 2), scale=2, ground=True)
            blit(img, cart(round(8 * removed / total)), cart_x, GROUND + 12, scale=2, ground=True)
        if 8.48 <= t < 9.4:                                    # "STEP 1" slam
            y = 132 - 200 * ease_in(prog(t, 9.2, 9.4))
            draw_text(img, 'STEP 1', 90, y, 'y', scale=6 if t < 8.54 else 5, shadow='K')
    else:
        img.paste(town_bg(0))
        clouds(img, t)
        h = 0
        for tk, hk in [(12.48, 76), (12.86, 104), (13.58, 124)]:
            if t >= tk:
                h = lerp(h, hk, back_out(prog(t, tk, tk + 0.15)))
        lemon_tower(img, 64, h)
        draw_stand(img, 64, GROUND + 2, 1,
                   behind=lambda im: blit(im, kid('cheer', 'grin'), 64, 178 + int(t * 4) % 2 - KID_UP // 2))
        blit(img, person('S', 'H', 'p', 'K', face='sad' if t > 13.0 else 'o'), 150, GROUND + 8, scale=2, ground=True)
        if t > 13.0:
            bubble(img, '?!', 162, 112)
        flash(img, t, 12.30)


# ---------------------------------------------------------------- 2. heatwave
def s_step2(img, t):
    heat = prog(t, 18.3, 19.0)
    img.paste(town_bg(round(heat * 10), sun=False))
    if heat < 0.5:
        clouds(img, t)
    d = ImageDraw.Draw(img)
    r = lerp(9, 20, heat) + (math.sin(t * 8) * 1.5 if heat else 0)
    sx, sy = 148, 92
    for i in range(10):
        a = i / 10 * math.tau + t * 0.8
        d.line([(sx + math.cos(a) * (r + 3), sy + math.sin(a) * (r + 3)),
                (sx + math.cos(a) * (r + 7 + heat * 6), sy + math.sin(a) * (r + 7 + heat * 6))], fill=C('y'), width=2)
    if PAINTED:
        blit(img, painted_assets.sun_sprite(int(r)), sx, sy, anchor='mm')
    else:
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=C('y'), outline=C('o'))
    if DETAIL and not PAINTED:
        d.chord([sx - r + 1, sy - r + 1, sx + r - 1, sy + r - 1], 0, 120, fill=dk('y'))
        d.ellipse([sx - r // 2 - 2, sy - r // 2 - 2, sx - r // 2 + 2, sy - r // 2 + 1], fill=lt('y'))
    if heat:                                               # angry sun face
        d.rectangle([sx - 6, sy - 3, sx - 4, sy - 1], fill=C('k')); d.rectangle([sx + 4, sy - 3, sx + 6, sy - 1], fill=C('k'))
        d.rectangle([sx - 4, sy + 4, sx + 4, sy + 5], fill=C('k'))
    # the rival stand sits further back, so it is drawn smaller
    draw_stand(img, 150, GROUND - 12, 1, sign='NO LEMONS', signc='r',
               behind=lambda im: blit(im, person('s', 'k', 'g', 'G', hat='cap', hatc='g', face='sad'), 150, GROUND - 28))
    lemon_tower(img, 54, 124)
    customers_up = t >= 21.78
    draw_stand(img, 54, GROUND + 2, 2,
               behind=lambda im: blit(im, kid('cheer' if t > 20 else 'idle', 'grin'), 54, 158 + int(t * 4) % 2 - KID_UP, scale=2))
    d.rectangle([34, 70, 74, 88], fill=C('w'), outline=C('k'))
    price = '$10' if t >= 20.44 else '$1'
    draw_text(img, price, 54 + (int(t * 30) % 2 if 20.44 <= t < 20.8 else 0), 79, 'r', scale=2, outline=None)

    # thermometer
    tx, top, bot = 12, 48, 72
    d.rectangle([tx - 4, top, tx + 4, bot], fill=C('w'), outline=C('k'))
    d.ellipse([tx - 8, bot - 4, tx + 8, bot + 12], fill=C('r'), outline=C('k'))
    level = lerp(bot - 10, top - (6 if t >= 19.0 else 0), heat)
    d.rectangle([tx - 2, level, tx + 2, bot], fill=C('r'))
    dust(img, tx, top, t, 19.0, n=12, col='r', spread=26)
    if t >= 19.0:
        draw_text(img, '!', tx, top - 10 - int(t * 6) % 2, 'r')

    for i in reversed(range(6)):
        ti = 19.3 + 0.2 * i
        if t < ti:
            continue
        p = prog(t, ti, ti + 0.9)
        x = lerp(230 + 20 * i, 128 + 24 * i, ease_out(p))
        walking = p < 1
        pose = 'walk' if walking else ('cheer' if customers_up and i % 2 == 0 else 'idle')
        blit(img, crowd_person(i, pose=pose, face='tongue', sweat=True, step=int(t * 8) + i), x, GROUND + 10, scale=2, ground=True)
        if customers_up and not walking and i % 2 == 0:
            blit(img, bill(), x, GROUND + 10 - 58, anchor='mb')
    for k in range(8):
        tk = 20.0 + 0.33 * k
        popup(img, t, tk, '+$10', 90 + (k % 2) * 16, 120, dur=0.45)
    if 21.8 <= t < 22.9:
        bubble(img, 'PLEASE!', 152, 126)
    coin_flight(img, t, 23.2, 24.3, (54, 140), HUD_POS, n=12)


# ---------------------------------------------------------------- 3. truck + marathon
def s_step3(img, t):
    if t < 27.75:
        img.paste(town_bg(0))
        clouds(img, t)
        tx = lerp(-90, 80, ease_out(prog(t, 26.2, 26.85)))
        win = TRUCK_WINDOW
        ox, oy = tx - 38 * 2, 200 - 48 * 2
        d = ImageDraw.Draw(img)
        if tx + 76 < 72:                                   # hidden once the truck pulls up in front
            blit(img, kid('hold' if t < 26.16 else 'cheer', 'grin' if t < 26.16 else 'o'), 90, 202, scale=2, ground=True)
            if t < 26.16:
                blit(img, money_bag(), *BAG_AT, anchor='mm')
        if t >= 26.2:
            d.rectangle([ox + win[0] * 2, oy + win[1] * 2, ox + win[2] * 2, oy + win[3] * 2], fill=C('K'))
            if t >= 27.0:
                blit(img, kid('wave', 'grin'), ox + 34, oy + 96 - KID_UP, scale=2)
            blit(img, truck(), tx, 200, scale=2, ground=True)
            dust(img, tx - 50, 198, t, 26.85, n=12, spread=40)
        bp = prog(t, 26.16, 26.5)
        if 0 < bp < 1:
            blit(img, money_bag(), lerp(BAG_AT[0], 30, bp), BAG_AT[1] - 40 * math.sin(bp * math.pi), anchor='mm')
    else:
        img.paste(marathon_bg())
        tx, tb = 150, 192
        ox, oy = tx - 38, tb - 48
        d = ImageDraw.Draw(img)
        win = TRUCK_WINDOW
        d.rectangle([ox + win[0], oy + win[1], ox + win[2], oy + win[3]], fill=C('K'))
        blit(img, kid('wave' if int(t * 3) % 2 else 'cheer', 'grin'), ox + 17, oy + 47 - KID_UP // 2)
        blit(img, truck(), tx, tb, ground=True)
        runners = []
        for i in range(34):
            ts = 29.9 + 0.05 * i
            p = (t - ts) / 1.2
            if p < 0:
                continue
            u = hash01(i, 21) * 2 - 1
            fx, fy = 90 + hash01(i, 22) * 46, 200 - hash01(i, 23) * 12
            if p < 1:
                y = lerp(120, fy, p ** 1.3)
                x = lerp(90 + u * lerp(6, 70, p), fx, ease_io(prog(p, 0.55, 1)))
            else:
                x, y = fx, fy - (int(t * 6 + i) % 2)
            runners.append((y, x, i, p))
        for y, x, i, p in sorted(runners):
            if y < 140:
                shirt = C(SHIRTS[int(hash01(i, 3) * len(SHIRTS))])
                d.rectangle([x - 1, y - 4, x + 1, y], fill=shirt)
                d.rectangle([x - 1, y - 6, x, y - 5], fill=C('s'))
            else:
                blit(img, crowd_person(i, pose='run' if p < 1 else 'cheer', face='tongue', sweat=True,
                                       step=int(t * 10) + i), x, y, ground=True)
        coin_flight(img, t, 31.9, 33.5, (128, 164), HUD_POS, n=14)


# ---------------------------------------------------------------- 4. biggest cup
CUP_BASE, CUP_TOP = 620, 200


def s_step4(img, t):
    cam = lerp(CUP_BASE - GROUND, 50, ease_io(prog(t, 35.7, 37.6)))
    d = ImageDraw.Draw(img)
    if PAINTED:
        painted_assets.world_sky(img, cam)
    elif SHADED:
        dither_rows(img, 0, [lerpc((48, 100, 220), SKY_B, clamp((sy + cam) / CUP_BASE)) for sy in range(H)], phase=cam)
    else:
        for sy in range(0, H, 2):
            wy = (sy + cam) // 12 * 12
            d.rectangle([0, sy, W, sy + 1], fill=lerpc((48, 100, 220), SKY_B, clamp(wy / CUP_BASE)))
    for i, (bx, wy, w) in enumerate([(30, 470, 34), (140, 400, 40), (70, 330, 30), (16, 270, 34)]):
        blit(img, cloud(w), (bx + t * 3) % (W + 60) - 30, wy - cam, anchor='mm')
    ccam = cam - 440 * (1 - ease_out(prog(t, 35.35, 35.85)))   # the cup shoots up out of the ground

    def X(wy, side):
        f = (CUP_BASE - wy) / (CUP_BASE - CUP_TOP)
        return lerp(45, 35, f) if side < 0 else lerp(135, 145, f)
    top, base = CUP_TOP - ccam, CUP_BASE - ccam
    # straw behind the rim
    for k, y in enumerate(range(int(140 - ccam), int(236 - ccam), 6) if t >= 35.35 else []):
        d.rectangle([60, y, 66, y + 5], fill=C('r' if k % 2 else 'w'))
    if t >= 35.35:
        d.rectangle([60, 140 - ccam, 66, 236 - ccam], outline=C('k'))
    d.polygon([(X(CUP_TOP, -1), top), (X(CUP_TOP, 1), top), (X(CUP_BASE, 1), base), (X(CUP_BASE, -1), base)],
              fill=C('l'), outline=C('k'))
    ly = CUP_TOP + 12
    d.polygon([(X(ly, -1) + 3, ly - ccam), (X(ly, 1) - 3, ly - ccam), (X(CUP_BASE, 1) - 3, base - 3), (X(CUP_BASE, -1) + 3, base - 3)],
              fill=C('y'))
    if PAINTED:      # lemonade as a lit cylinder: highlight, body, core shadow, reflected edge
        x0t, x1t, x0b, x1b = X(ly, -1) + 3, X(ly, 1) - 3, X(CUP_BASE, -1) + 3, X(CUP_BASE, 1) - 3
        for f0, f1, col in ((0, 0.07, painted.LEMON[4]), (0.07, 0.3, painted.LEMON[3]), (0.3, 0.7, painted.LEMON[2]),
                            (0.7, 0.93, painted.LEMON[1]), (0.93, 1.0, painted.LEMON[2])):
            d.polygon([(lerp(x0t, x1t, f0), ly - ccam), (lerp(x0t, x1t, f1), ly - ccam),
                       (lerp(x0b, x1b, f1), base - 3), (lerp(x0b, x1b, f0), base - 3)], fill=col)
        d.line([(X(CUP_TOP, -1) + 1, top + 1), (X(CUP_BASE, -1) + 1, base - 1)], fill=(255, 255, 255))
        d.line([(X(CUP_TOP, 1) - 1, top + 1), (X(CUP_BASE, 1) - 1, base - 1)], fill=painted.GLASS[0])
    elif DETAIL:
        d.polygon([(X(ly, 1) - 16, ly - ccam), (X(ly, 1) - 3, ly - ccam), (X(CUP_BASE, 1) - 3, base - 3), (X(CUP_BASE, 1) - 16, base - 3)],
                  fill=dk('y'))
        d.line([(X(ly, -1) + 3, ly - ccam + 1), (X(ly, 1) - 3, ly - ccam + 1)], fill=lt('y'))
    d.line([(X(ly, -1) + 7, ly - ccam), (X(CUP_BASE, -1) + 7, base - 6)], fill=C('w'), width=2)
    for i in range(14):
        wy = CUP_BASE - 10 - ((t * 40 + hash01(i, 30) * 380) % 380)
        bx = 56 + hash01(i, 31) * 66
        d.rectangle([bx, wy - ccam, bx + 1, wy - ccam + 1], fill=C('w'))
    for i, bx in enumerate((70, 92, 112)):
        by = ly + 6 + math.sin(t * 2 + i) * 2 - ccam
        d.rectangle([bx, by, bx + 8, by + 8], fill=C('c'), outline=C('w'))
        d.point((bx + 2, by + 2), fill=C('w'))
    slice_cols = (painted.LEMON[3], painted.LEMON[1]) if PAINTED else (C('y'), C('k'))
    d.pieslice([128, CUP_TOP - 14 - ccam, 156, CUP_TOP + 14 - ccam], 180, 360, fill=slice_cols[0], outline=slice_cols[1])
    for a in (210, 250, 290, 330):
        r = math.radians(a)
        d.line([(142, CUP_TOP - ccam), (142 + math.cos(r) * 12, CUP_TOP - ccam + math.sin(r) * 12)], fill=C('Y'))
    if 40 < 412 - ccam < 180:                              # keep clear of the money counter and the captions
        d.rectangle([22, 412 - ccam, 158, 428 - ccam], fill=C('r'), outline=C('k'))
        draw_text(img, "WORLD'S BIGGEST", 90, 420 - ccam, 'w', outline=None)
    gy = CUP_BASE - cam
    if gy < H:
        d.rectangle([0, gy, W, H], fill=C('g'))
        if PAINTED:
            img.paste(painted_assets.grass_strip(), (0, int(gy)))
        d.line([(0, gy), (W, gy)], fill=C('G'))
    blit(img, kid('cheer' if t > 36 else 'idle', 'o'), 22, gy + 2, ground=True)
    coin_flight(img, t, 35.2, 35.7, HUD_POS, (90, gy - 30), n=10)

    if t >= 37.74:                                         # its own weather
        cy = 70 - round(20 * (1 - back_out(prog(t, 37.74, 37.95))))
        for i in range(18):
            rx = 66 + hash01(i, 33) * 48
            ry = cy + 12 + (t * 120 + hash01(i, 34) * 66) % (CUP_TOP - cam - cy - 8)
            d.line([(rx, ry), (rx - 1, ry + 4)], fill=C('c'))
        blit(img, cloud(60, True), 90, cy, anchor='mm')
        if 39.6 <= t < 39.8:
            d.line([(88, cy + 10), (80, cy + 34), (94, cy + 40), (86, CUP_TOP - cam)], fill=C('y'), width=3)
        flash(img, t, 39.6, 0.06)
    for x, y, label, ti in [(36, 150, '1M', 40.45), (144, 138, '25M', 40.65), (90, 176, '99M', 40.85)]:
        if t >= ti:
            dy = round(30 * (1 - back_out(prog(t, ti, ti + 0.2)))) + 320 * ease_in(prog(t, 41.42, 41.75))
            blit(img, phone(label), x, y + dy, anchor='mm')
            for k in range(3):
                hp = ((t - ti) * 0.9 + k / 3) % 1
                blit(img, HEART, x + (k - 1) * 10 + math.sin(t * 5 + k) * 3, y + dy - 30 - hp * 30, anchor='mm')
    if t >= 41.45:
        cx = lerp(250, 90, ease_out(prog(t, 41.45, 41.8)))
        coin_flight(img, t, 42.3, 43.5, (90, 118), HUD_POS, n=14)
        blit(img, check(), cx, 140, anchor='mm')


# ---------------------------------------------------------------- 5. rocket + moon stand
BUILD = [45.42, 45.57, 45.72, 45.87, 46.00, 46.12]


def s_step5(img, t):
    if t < 47.95:
        img.paste(yard_bg())
        clouds(img, t, 60)
        parts = sum(t >= b for b in BUILD)
        rise = -((t - 47.35) ** 2) * 600 if t > 47.35 else 0
        shake = (int(t * 30) % 2) if 47.2 <= t < 47.35 else 0
        if parts == 0:
            d = ImageDraw.Draw(img)
            for i, (cx, cy) in enumerate([(110, 0), (122, 0), (134, 0), (116, 10), (128, 10)]):
                if PAINTED:
                    blit(img, painted_assets.can_sprite(i % 2), cx, GROUND - cy, ground=cy == 0)
                else:
                    d.rectangle([cx - 5, GROUND - cy - 10, cx + 5, GROUND - cy], fill=C('y' if i % 2 else 'g'), outline=C('k'))
            coin_flight(img, t, 44.4, 45.3, HUD_POS, (122, 180), n=10)
        else:
            if t >= 47.2:
                flame(img, 122 + shake, GROUND + 2 + rise, t, 2)
            blit(img, rocket(parts), 122 + shake, GROUND + 2 + rise, scale=2, ground=rise == 0)
            for b in BUILD:
                dust(img, 122, GROUND - 40 - BUILD.index(b) * 10, t, b, n=8, col='y', spread=24, life=0.3)
        dust(img, 122, GROUND, t, 47.2, n=16, col='l', spread=70, life=1.2)
        dust(img, 122, GROUND - 4, t, 47.3, n=12, col='w', spread=50, life=1.0)
        if t < 46.85:
            hammer = 45.3 <= t < 46.2 and int(t * 12) % 2
            face = 'wink' if t >= 46.46 else 'grin'
            blit(img, kid('cheer' if hammer else 'idle', face), 52, GROUND + 4, scale=2, ground=True)
        elif t < 47.1:
            p = prog(t, 46.85, 47.1)
            blit(img, kid('cheer', 'grin'), lerp(52, 118, p), GROUND + 4 - 70 * math.sin(p * math.pi * 0.9), scale=2)
    else:
        img.paste(space_bg())
        twinkle(img, t)
        rb = lerp(-20, moon_y(20) + 3, ease_out(prog(t, 47.95, 48.35)))
        if t < 48.35:
            flame(img, 20, rb, t)
        blit(img, rocket(6), 20, rb, ground=t >= 48.35)
        dust(img, 20, moon_y(20) + 3, t, 48.35, n=10, spread=30)
        sb = lerp(-60, moon_y(70) + 4, ease_in(prog(t, 48.4, 48.7)))
        draw_stand(img, 70, sb, 1, sign='MOONADE', ground=t >= 48.7,
                   behind=(lambda im: blit(im, kid('cheer', 'grin', helmet=True), 70, sb - 18 - KID_UP // 2)) if t >= 48.85 else None)
        dust(img, 70, moon_y(70) + 4, t, 48.7, n=14, spread=50)
        for i in reversed(range(4)):
            ti = 49.9 + 0.18 * i
            if t < ti:
                continue
            x = lerp(200 + 20 * i, 116 + 20 * i, ease_out(prog(t, ti, ti + 0.6)))
            y = moon_y(x) - 6 - 3 * math.sin(t * 3 + i)
            blit(img, person('s', 'h', 'w', 'l', pose='wave', face='tongue', sweat=True, helmet=True), x, y)
            if i == 0 and t >= 51.0:
                blit(img, cup(), x - 8, y - 12, anchor='mm')
            elif i % 2 == 0:
                blit(img, bill(), x, y - 34, anchor='mm')


# ---------------------------------------------------------------- 6. billionaire
def s_step6(img, t):
    img.paste(space_bg(earth=False))
    twinkle(img, t)
    blit(img, rocket(6), 20, moon_y(20) + 3, ground=True)
    gb = lerp(-10, moon_y(150) + 3, ease_out(prog(t, 51.95, 52.7)))
    if t < 52.7:
        flame(img, 150, gb, t, 2)
    blit(img, rocket(gold=True), 150, gb, scale=2, ground=t >= 52.7)
    dust(img, 150, gb, t, 52.7, n=14, spread=50)
    sb = moon_y(66) + 4
    sold = t >= 55.4
    draw_stand(img, 66, sb, 2, sign='MOONADE',
               behind=lambda im: blit(im, kid('cheer' if sold else 'idle', 'grin' if sold else 'o', helmet=True), 66, sb - 36 - KID_UP, scale=2))
    if t >= 53.0:
        x = lerp(152, 140, ease_out(prog(t, 53.0, 53.4)))
        pose = 'hold' if t >= 55.3 else 'point' if t >= 54.28 else 'idle'
        boss = person('s', 'H', 'u', 'K', hat='tophat', face='money', suit=True, mustache=True, pose=pose, helmet=True)
        blit(img, boss, x, gb + 8, scale=2, flip=pose == 'point', ground=True)
        if t >= 55.3:
            blit(img, briefcase(), x, gb + 2 if PAINTED else gb - 14, anchor='mm')
    if 54.28 <= t < 55.6:
        bubble(img, 'I WANT IT!', 142, 112)
    if t >= 56.3:
        for i in range(18):
            ti = 56.3 + hash01(i, 80) * 1.6
            y = -20 + (t - ti) * 120
            if 0 < y + 20 < H:
                x = hash01(i, 81) * W + math.sin(t * 4 + i) * 6
                blit(img, bill(), x, y, anchor='mm', flip=int(t * 6 + i) % 2 == 0)
    coin_flight(img, t, 56.3, 57.9, (140, 166), HUD_POS, n=16)


# ---------------------------------------------------------------- 7. result
def s_result(img, t):
    vgrad(img, 0, H, (26, 16, 58), (112, 52, 140), bands=12)
    d = ImageDraw.Draw(img)
    for i in range(40):
        d.point((hash01(i, 90) * W, hash01(i, 91) * 160), fill=C('l'))
    for t0, x, y, col in [(59.8, 40, 96, 'r'), (60.25, 140, 86, 'y'), (60.7, 90, 72, 'c'),
                          (61.3, 48, 120, 'g'), (61.7, 138, 118, 'p'), (62.2, 90, 90, 'o')]:
        fireworks(img, t, t0, x, y, col)
    rich = t >= 59.74
    d.rectangle([0, GROUND + 1, W, H], fill=(60, 34, 90))
    pile = 0
    if rich:
        p = back_out(prog(t, 59.74, 59.95))
        pile = 30 * p
        for r in range(4):
            n = 7 - r
            for j in range(n):
                blit(img, bill(), 90 - (n - 1) * 9 + j * 18, GROUND + 4 - r * 8 - 30 + pile, anchor='mb')
    bounce = int(t * 4) % 2 if rich else 0
    face = 'wink' if t >= 61.24 else 'grin'
    blit(img, kid('cheer' if rich else 'hold', face), 90, GROUND + 4 - pile - bounce, scale=2)
    if not rich:
        blit(img, bill(), *((112, GROUND - 12) if MASCOT == 'sprout' else (90, GROUND - 20)), anchor='mm')
        if t >= 58.58:
            dy = round(12 * (1 - back_out(prog(t, 58.58, 58.78))))
            draw_text(img, '$20', 90, 100 + dy, 'w', scale=5, shadow='k')
    else:
        dy = round(12 * (1 - back_out(prog(t, 59.74, 59.94))))
        draw_text(img, '$100,000', 90, 100 + dy, 'y', scale=3, shadow='k')
        for i in range(5):
            sparkle(img, 14 + hash01(i, 92) * 152, 84 + hash01(i, 93) * 34, t + i * 0.17, 'w')
    confetti(img, t, 59.74, n=70)
    flash(img, t, 59.74, 0.05)


# ---------------------------------------------------------------- 8. call to action
def s_cta(img, t):
    img.paste(town_bg(0))
    clouds(img, t)
    blink = t >= 64.64 and int(t * 4) % 2
    draw_stand(img, 78, GROUND + 2, 2, sign='YOUR TURN', signc='R' if blink else 'r')
    thrown = t >= 63.08
    blit(img, kid('wave' if thrown else 'hold', 'grin' if t < 64.64 else 'wink'), 156, GROUND + 10, scale=2, ground=True)
    p = ease_out(prog(t, 63.08, 64.2))
    bx, by = lerp(156, 84, p), lerp(182, 120, p) + (math.sin(t * 3) * 2 if p >= 1 else 0)
    blit(img, bill(), bx, by, scale=1 + round(3 * p), anchor='mm')
    if p >= 1:
        for i in range(4):
            sparkle(img, 50 + hash01(i, 95) * 80, 104 + hash01(i, 96) * 44, t + i * 0.2, 'y')


SCENE_FN = {'hook': s_hook, 'step1': s_step1, 'step2': s_step2, 'step3': s_step3, 'step4': s_step4,
            'step5': s_step5, 'step6': s_step6, 'result': s_result, 'cta': s_cta}


# ---------------------------------------------------------------- overlays
def draw_stamps(img, t):
    for t0, x, y, rot, sc in STAMPS:
        nxt = min([c for c in CUTS if c > t0] + [t0 + 0.75])
        if t0 <= t < nxt:
            draw_stamp(img, t, t0, x, y, rot, sc)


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
                        d.rectangle([cx - s / 2, cy - s / 2, cx + s / 2 - 1, cy + s / 2 - 1], fill=C('y'))


def hud(img, t):
    if STYLE == 'painted':
        v, trend = money_at(t)
        painted.hud(img, t, v, trend, *step_at(t))
        return
    d = ImageDraw.Draw(img)
    n, lt = step_at(t)
    if n:
        y = lerp(40, 52, back_out(prog(lt, 0.05, 0.3)))
        d.rectangle([66, y, 114, y + 11], fill=C('y'), outline=C('k'))
        draw_text(img, f'STEP {n}', 90, y + 6, 'k', outline=None)
    v, trend = money_at(t)
    bump = 0
    for a, b, f, to in MONEY:
        if 0 <= t - b < 0.2:
            bump = -round(3 * math.sin(math.pi * (t - b) / 0.2))
    x0, y0, x1, y1 = 18, 20, 162, 46
    d.rectangle([x0, y0 + 2, x1, y1 + 2], fill=C('k'))
    d.rectangle([x0, y0, x1, y1], fill=C('K'), outline=C('k'))
    d.line([(x0 + 2, y0 + 2), (x1 - 2, y0 + 2)], fill=C('E'))
    blit(img, COIN, x0 + 14, (y0 + y1) // 2 + 1, scale=2, anchor='mm')
    col = 'g' if trend > 0 else 'r' if trend < 0 else ('y' if v >= 100000 else 'w')
    draw_text(img, f'${v:,}', HUD_POS[0], (y0 + y1) // 2 + 1 + bump, col, scale=2)
    if v >= 100000 and trend == 0:
        sparkle(img, x1 - 4, y0 + 2, t, 'y'); sparkle(img, x0 + 30, y1 - 2, t + 0.3, 'y')


if STYLE == 'painted':      # hand-shaded style: painted hook + painted backgrounds for every other scene
    import painted
    import painted_assets
    SCENE_FN['hook'] = painted.s_hook
    town_bg, store_bg, marathon_bg = painted_assets.town_bg, painted_assets.store_bg, painted_assets.marathon_bg
    yard_bg, space_bg, clouds, flame = painted_assets.yard_bg, painted_assets.space_bg, painted_assets.clouds, painted_assets.flame


def scene_at(t):
    name = SCENES[0][1]
    for s, n in SCENES:
        if t >= s:
            name = n
    return name


def render_logical(t, fi=0):
    _FRAME[0] = fi
    img = Image.new('RGB', (W, H), C('k'))
    SCENE_FN[scene_at(t)](img, t)
    draw_stamps(img, t)
    full = Image.new('RGB', (W, H))
    row = np.array(img)[0]
    cols, counts = np.unique(row, axis=0, return_counts=True)
    full.paste(tuple(int(v) for v in cols[counts.argmax()]), (0, 0, W, SHIFT))   # sky colour above the scene
    full.paste(img.crop((0, 0, W, H - SHIFT)), (0, SHIFT))
    img = full
    dx, dy = shake_offset(t, fi)
    if dx or dy:
        img = ImageChops.offset(img, dx, dy)
    wipe(img, t)
    hud(img, t)
    return img
