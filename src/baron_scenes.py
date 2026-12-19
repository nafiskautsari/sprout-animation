"""Baron Vault announces financial doom: a 4.4 s character clip in the painted style.

Render with  python src/render.py --video baron_vault --style painted --mascot sprout
Timings live in baron_timeline.py, the Baron in villain.py. Everything is drawn at native pixel size."""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw

import painted as P
import sprout
import villain
from pixel import W, H, hash01, prog, lerp, ease_out, ease_io, back_out
import baron_timeline as TL

FLOOR, FEET = 178, 200                   # horizon of the rooftop, and where the Baron's boots stand
BX = W // 2 + 11
DUSK = [(30, 24, 66), (46, 34, 88), (72, 46, 108), (108, 60, 122), (152, 80, 126), (200, 110, 120), (238, 154, 116)]
DOOMSKY = [(24, 12, 34), (44, 16, 44), (72, 20, 50), (106, 26, 52), (142, 36, 52), (178, 54, 54), (208, 84, 60)]
STONE = P.ramp((104, 108, 140))
UP = [(26, 64, 60), (40, 140, 84), (96, 214, 110), (190, 250, 150)]
DOWN = [(82, 14, 40), (176, 30, 50), (246, 72, 62), (255, 178, 140)]


@lru_cache(None)
def sky(doom):
    """Banded, dithered sky + textured stone roof."""
    stops = np.array(DOOMSKY if doom else DUSK, np.uint8)
    a = np.zeros((H, W, 3), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    band = yy / FLOOR * len(stops)
    i = np.clip(band.astype(int), 0, len(stops) - 1)
    a[:] = stops[np.clip(i + ((band - i > 0.86) & ((xx + yy) % 2 == 0)), 0, len(stops) - 1)]
    tint = (70, 20, 40) if doom else STONE[1]
    y, row = FLOOR, 0
    while y < H:
        h = 7 + row * 4
        for x0 in range(-(row % 2) * (h + 6), W, 2 * h + 12):
            x1, y1 = x0 + 2 * h + 12, y + h
            s = (xx >= x0) & (xx < x1) & (yy >= y) & (yy < y1)
            a[s] = P.mix(STONE[2 if hash01(x0 + 99, row) > 0.35 else 1], tint, 0.5)
            a[s & ((yy == y) | (xx == x0))] = P.mix(STONE[2], tint, 0.15)
            a[s & ((yy == y1 - 1) | (xx == x1 - 1))] = P.mix(STONE[0], tint, 0.15)
            for k in range(h // 3):                                       # chips in the stone
                px, py = x0 + 3 + int(hash01(x0 + k, row + 5) * (2 * h + 4)), y + 2 + int(hash01(x0 + k, row + 9) * (h - 4))
                if 0 <= px < W and py < H:
                    a[py, px] = P.mix(STONE[0], tint, 0.4)
        y += h; row += 1
    return a


TOWERS = [(-4, 26, 74), (20, 20, 52), (38, 24, 88), (60, 22, 60), (80, 26, 98), (104, 22, 64), (124, 20, 84), (142, 24, 58), (162, 24, 78)]


def city(img, t, doom):
    """Bank towers with lit windows; on DOOM the lights die from left to right."""
    d = ImageDraw.Draw(img)
    for n, (x, w, h) in enumerate(TOWERS):
        base = (70, 24, 58) if doom else (74, 56, 116)
        r = P.ramp(P.mix(base, (40, 24, 60), 0.5 * hash01(n, 2)), cool=(26, 14, 50))
        top = FLOOR - h
        d.rectangle([x, top, x + w - 1, FLOOR - 1], fill=r[2])
        d.rectangle([x, top, x + 1, FLOOR - 1], fill=r[3])
        d.rectangle([x + w - 5, top, x + w - 1, FLOOR - 1], fill=r[1])
        d.line([(x, top), (x + w - 1, top)], fill=r[4])
        if n % 3 == 1:
            d.line([(x + w // 2, top - 8), (x + w // 2, top - 1)], fill=r[1])
        for gy in range(top + 5, FLOOR - 6, 7):
            for gx in range(x + 4, x + w - 7, 5):
                q = hash01(gx * 3 + n, gy)
                out = doom and t > lerp(*TL.LIGHTS, np.clip(gx / W * 0.8 + q * 0.2, 0, 1))
                lit = q > 0.3 and not out
                d.rectangle([gx, gy, gx + 1, gy + 2], fill=((255, 214, 120) if q > 0.6 else (240, 160, 96)) if lit else r[0])


CLIMB = [(-4, 120), (8, 104), (16, 110), (27, 86), (35, 92), (46, 66), (56, 74), (70, 50), (84, 58), (104, 38), (118, 46), (136, 30)]
FALL = [(136, 30), (143, 62), (149, 52), (157, 104), (162, 94), (168, FLOOR + 5)]


def polyline(img, pts, p, r):
    """Draw the first fraction p of a chart line (3 px, lit on top, dark edge); returns the tip."""
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    left = sum(seg) * p
    out = [pts[0]]
    for (a, b), s in zip(zip(pts, pts[1:]), seg):
        if left <= 0:
            break
        q = min(1, left / s)
        out.append((lerp(a[0], b[0], q), lerp(a[1], b[1], q)))
        left -= s
    q = [(int(round(x)), int(round(y))) for x, y in out]
    d = ImageDraw.Draw(img)
    if len(q) > 1:
        d.line([(x + 1, y + 2) for x, y in q], fill=r[0], width=5)
        d.line(q, fill=r[0], width=5)
        d.line(q, fill=r[2], width=3)
        d.line([(x, y - 1) for x, y in q], fill=r[3], width=1)
    return q[-1]


def arrow(img, x, y, down):
    r = DOWN if down else UP
    v = P.Volume(15, 15)
    m = villain_tri(down)
    v.put(m, [r[0], r[1], r[2], r[2], r[3]], np.where(v.xx + v.yy < 13, 4, np.where(v.xx + v.yy < 17, 2, 1)))
    im = v.finish()
    img.paste(im, (x - 8, y - 8), im)


@lru_cache(None)
def villain_tri(down):
    im = Image.new('1', (15, 15), 0)
    ImageDraw.Draw(im).polygon([(1, 3), (13, 3), (7, 13)] if down else [(3, 1), (13, 1), (13, 11)], fill=1)
    return np.array(im)


def mouth_at(t):
    return [m for s, m in TL.MOUTH if s <= t][-1]


def glow_eyes(img, x, y, k, strength, fi):
    """Stepped halo of light around the eyes. x, y = top-left of the sprite."""
    if strength <= 0:
        return
    a = np.array(img).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    rad = (20 + (fi // 3) % 2) * k
    for ex in (44, 67):
        r = np.hypot((xx - x - ex * k) / rad, (yy - y - 33 * k) / (rad * 0.7))
        m = np.where(r < 0.5, 0.30, np.where(r < 0.75, 0.18, np.where(r < 1, 0.09, 0)))[..., None] * strength
        a = a * (1 - m) + np.array([255, 176, 70]) * m
    img.paste(Image.fromarray(a.astype(np.uint8)))


def s_ignite(img, t, fi):
    """Close-up, drawn natively at double size. Dark until the eyes catch on "I"."""
    lit = prog(t, TL.IGNITE, TL.IGNITE + 0.14)
    a = sky(False).astype(np.float32) * lerp(0.30, 0.55, lit)
    img.paste(Image.fromarray(a.astype(np.uint8)))
    eyes = 'off' if t < TL.IGNITE else 'dim' if t < TL.IGNITE + 0.05 else 'blaze' if t < TL.IGNITE + 0.2 else 'on'
    spr = villain.painted_sprite(mouth_at(t), eyes, sway=0, k=2)
    x, y = (W - spr.width) // 2, 44 - round(3 * prog(t, 0.1, 0.7))              # slow push upwards
    px = np.array(spr).astype(np.float32)
    shade = lerp(0.30, 1.0, lit)
    if shade < 1:
        bright = np.zeros(px.shape[:2], bool)
        for c in villain.EYES[eyes]:
            bright |= (np.abs(px[..., :3] - np.array(c)).sum(-1) < 2)
        keep = bright & (eyes != 'off')
        px[..., :3] = np.where(keep[..., None], px[..., :3], px[..., :3] * shade + np.array([14, 10, 34]) * (1 - shade))
    spr = Image.fromarray(px.astype(np.uint8), 'RGBA')
    img.paste(spr, (x, y), spr)
    glow_eyes(img, x, y, 2, lit, fi)


def baron(img, t, fi, **kw):
    spr = villain.painted_sprite(mouth_at(t), **kw)
    P.local_shadow(img, BX + 3, FEET - 8, 96, 7)
    x, y = BX - spr.width // 2, FEET + 5 - spr.height
    img.paste(spr, (x, y), spr)
    return x, y


def s_rise(img, t, fi):
    lt = t - TL.AM
    img.paste(Image.fromarray(sky(False)))
    city(img, t, False)
    x, y = polyline(img, CLIMB, lerp(0.35, 1, ease_io(prog(lt, 0, 0.95))), UP)
    arrow(img, x, y, False)
    nod = 1 if lt < 0.12 else -1 if 0.12 <= lt < 0.3 else 0                     # lands, then draws himself up
    eyes = 'dim' if 1.60 < t < 1.68 else 'on'                                  # a slow blink in the silence
    flare = round(5 * ease_out(prog(lt, 0, 0.18)) * (1 - prog(lt, 0.3, 0.7)))
    windup = -0.0 if t < 1.62 else 0.12 * prog(t, 1.62, 1.78)
    bx, by = baron(img, t, fi, eyes=eyes, sway=(0, 1, 0, -1)[int(t * 6) % 4], flare=flare, head=nod, arms=round(windup * 10) / 10)
    glow_eyes(img, bx, by, 1, 0.6, fi)
    host(img, t, 'happy', fi)


def s_doom(img, t, fi):
    lt = t - TL.DOOM
    img.paste(Image.fromarray(sky(True)))
    city(img, t, True)
    polyline(img, CLIMB, 1, DOWN)
    p = prog(t, TL.DOOM, TL.CRASH) ** 1.6
    x, y = polyline(img, FALL, p, DOWN)
    if t < TL.CRASH:
        arrow(img, x, y, True)
    else:
        crater(img, t, x)
    raise_ = back_out(prog(lt, 0, 0.2)) if t < TL.FISTS_DOWN else 1 - ease_io(prog(t, TL.FISTS_DOWN, TL.FISTS_DOWN + 0.25))
    arms = round(min(max(raise_, 0), 1.1) * 10) / 10
    if TL.CRASH < t < TL.FISTS_DOWN:
        arms = 1.0 if (fi // 4) % 2 else 0.9                                    # fists shaking with glee
    flare = round(8 * ease_out(prog(lt, 0, 0.2)) * (1 - prog(t, 2.9, 3.4)))
    if flare == 8 and (fi // 3) % 2:
        flare = 6
    eyes = 'blaze' if t < 2.9 else 'on'
    head = -2 if lt < 0.4 else -1 if lt < 0.5 else (0, 0, 1, 1)[int(t * 7) % 4] if 2.6 < t < TL.FISTS_DOWN else 0
    bx, by = baron(img, t, fi, eyes=eyes, sway=(0, 1, 0, -1)[int(t * 9) % 4], flare=flare, head=head, arms=arms)
    glow_eyes(img, bx, by, 1, 1.0 if eyes == 'blaze' else 0.6, fi)
    host(img, t, 'shock', fi)
    if lt < 0.07:                                                              # two-frame flash on the D
        img.paste(Image.blend(img, Image.new('RGB', (W, H), (255, 226, 170)), 0.55 if lt < 0.034 else 0.25))


def crater(img, t, x):
    """Cracked slab, debris and dust where the chart hit the roof."""
    lt, y = t - TL.CRASH, FLOOR + 5
    d = ImageDraw.Draw(img)
    g = ease_out(prog(lt, 0, 0.15))
    for k, (dx, dy) in enumerate(((-17, 4), (-9, 11), (3, 13), (11, 6), (-13, -2))):
        mid = (x + dx * 0.5 * g + (k % 2) * 2 - 1, y + dy * 0.5 * g)
        d.line([(x, y), mid, (x + dx * g, y + dy * g)], fill=(34, 14, 36), width=1)
    d.ellipse([x - 8, y - 2, x + 8, y + 3], fill=(44, 18, 40))
    d.arc([x - 8, y - 2, x + 8, y + 3], 20, 160, fill=DOWN[2])
    for k in range(12):                                                        # stone chips and red chart shards
        vx, vy = (hash01(k, 1) - 0.65) * 62, -38 - 46 * hash01(k, 2)
        px, py = x + vx * lt, y + vy * lt + 150 * lt * lt
        if py < y + 4 and lt < 1.2:
            c = DOWN if k % 3 == 0 else STONE
            d.rectangle([px, py, px + 2, py + 2], fill=c[1]); d.rectangle([px, py, px + 1, py + 1], fill=c[2]); d.point((px, py), fill=c[3])
    if lt < 0.55:
        v = P.Volume(W, H)
        dust = P.ramp((176, 120, 124), cool=(70, 24, 54))
        for k in range(7):
            q = ease_out(prog(lt, 0, 0.5))
            rr = 6.5 * (1 - lt / 0.55) * (0.6 + 0.6 * hash01(k, 7))
            if rr > 0.8:
                v.ellipse(x + (k - 3) * 6.5 * q, y - 2 - 7 * q * hash01(k, 8), rr, rr * 0.85, dust)
        im = v.finish(outline=False)
        img.paste(im, (-1, -1), im)


def host(img, t, mood, fi):
    """Sprout beside the boots: cheers the rally, then trembles. Last beat: a blink and a gulp."""
    f = int(t * 7)
    blink = TL.GULP <= t < TL.GULP + 0.12 or TL.GULP + 0.24 <= t < TL.GULP + 0.36
    pose = 'cheer' if mood == 'happy' else 'clutch'
    spr = sprout.painted_sprite(mood, pose, f, blink=blink, signs=False)
    x, y = 20, FEET + 11
    if mood == 'shock':
        x += (fi // 2) % 2
        y -= round(7 * math.sin(math.pi * prog(t, TL.CRASH, TL.CRASH + 0.22)))  # the crash bounces it off the floor
    P.local_shadow(img, 20, FEET + 6, 26, 3)
    img.paste(spr, (x - spr.width // 2, y - spr.height), spr)


SCENE_FN = {'ignite': s_ignite, 'rise': s_rise, 'doom': s_doom}


def render_logical(t, fi=0):
    img = Image.new('RGB', (W, H), P.OUTLINE)
    name = [n for s, n in TL.SCENES if s <= t + 1e-6][-1]
    SCENE_FN[name](img, t, fi)
    for s, amp, dur in TL.SHAKES:
        if s <= t < s + dur:
            a = amp * (1 - (t - s) / dur)
            dx, dy = round(a * (1, -1, 0, 1)[fi % 4]), round(a * (-1, 1, 1, -1)[fi % 4])
            src = np.pad(np.array(img), ((8, 8), (8, 8), (0, 0)), mode='edge')   # edge pixels fill the gap, no wrap-around
            img = Image.fromarray(src[8 - dy:8 - dy + H, 8 - dx:8 - dx + W])
    return img
