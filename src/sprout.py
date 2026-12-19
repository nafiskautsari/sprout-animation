"""Sprout, the channel mascot: a gold-coin seedling (the Baby Groot of compound interest).

Always draw Sprout from here, never by hand, so it is identical in every video.

    sprout.sprite(mood='happy', pose='wave', frame=3, outfit='hardhat', stage=2, talk=0, blink=False)
        -> outlined RGBA sprite (W x H+2), ready for pixel.blit

    mood    idle happy shock think sad wink money angry sleep
    pose    stand walk wave point cheer clutch  (frame drives walk / wave / leaf sway / bob; clutch = hugging its own rim)
    outfit  None hardhat tie shades gradcap space   (crypto mining, Wall Street, to-the-moon, economics lesson, space)
            boxmask vaultmask teatowel super        (villain gag masks, homemade hero, Super Sprout; see costumes.py)
    stage   1 2 3   leaves grow over a series, like the money does
    talk    0 1 2   mouth openness; mouth_track() turns a VO file into one level per video frame
    signs   False hides the mood signs above the head (arrows, sweat drop, thought dots)

    python src/sprout.py   -> build/sprout_sheet.png, build/sprout_*.gif, output/sprout_talk_demo.mp4
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

import costumes
import pixel
from mascot import COL, Grid, props

W, H, OX, OY = 38, 40, 3, 6          # canvas; art below is in the 32x32 concept coordinates
CX, CY, R = 15.5, 19, 9.5            # coin body
EYES = [(11, 16), (19, 16)]
MOODS = ('idle', 'happy', 'shock', 'think', 'sad', 'wink', 'money', 'angry', 'sleep')
POSES = ('stand', 'walk', 'wave', 'point', 'cheer', 'clutch', 'proud')
OUTFITS = (None, 'hardhat', 'tie', 'shades', 'gradcap', 'space') + costumes.NAMES
GOLD = ('au1', 'au2', 'au3')
WALK_BOB = (0, 1, 0, 1)
DOLLAR = ['.##', '##.', '.#.', '.##', '##.']


def _arms(g, mood, pose, f):
    rest = [(5.5, 21), (25.5, 21)]
    if pose == 'walk':
        s = 1 if f % 4 < 2 else -1
        rest = [(5.5, 21 + s), (25.5, 21 - s)]
    elif pose == 'wave':
        rest[1] = (26.5, 14 if f % 4 < 2 else 15.5)
    elif pose == 'cheer':
        up = 13 if f % 4 < 2 else 14
        rest = [(4.5, up), (26.5, up)]
    elif pose == 'clutch':                                   # hugging its own rim, protective (inflation Short)
        sh = 0.5 if f % 2 else 0
        rest = [(7 + sh, 24), (24 - sh, 24)]
    elif pose == 'proud':                                    # hand on hip, the other taps its own gold rim (paper money Short)
        rest = [(4.5, 22.5), (24.5, 23 if f % 4 < 2 else 24.5)]
    elif mood == 'happy':
        rest[1] = (25.5, 19)
    for x, y in rest:
        g.ell(x, y, 1.6, 1.5, 'au2', 'au1')
    if pose == 'point':
        g.ell(27.5, 19, 2.8, 1.2, 'au2', 'au1')


def _feet(g, pose, f):
    lift = {0: (-1, 1, 0, 0), 2: (0, 0, 1, 1)}.get(f % 4, (0, 0, 0, 0)) if pose == 'walk' else (0, 0, 0, 0)
    lx, ly, rx, ry = lift
    g.rect(11 + lx, 27 - ly, 13 + lx, 30 - ly, 'au1')
    g.rect(18 + rx, 27 - ry, 20 + rx, 30 - ry, 'au1')


def _leaves(g, stage, f):
    sway = 1 if f % 4 < 2 else 0
    if stage == 1:
        g.rect(15, 8, 16, 11, 'g0')
        g.ell(19, 7.5 - sway, 3, 1.7, 'g2', 'g1', 'g3')
        return
    g.rect(15, 6 if stage == 2 else 3, 16, 11, 'g0')
    g.ell(11.5, 6 + sway, 3.6, 2, 'g2', 'g1', 'g3')
    g.ell(20, 6 - sway, 3.6, 2, 'g2', 'g1', 'g3')
    if stage >= 3:
        g.ell(15.5, 2.5, 2.2, 2.2, 'au2', 'au1', 'au3')     # a gold bud: the coin flower


def _hat(g, outfit):
    if outfit == 'hardhat':
        g.ell(15.5, 12, 7.5, 7, 'coral', 'red', 'skin', ymax=11)
        g.rect(7, 11, 24, 12, 'coral')
    elif outfit == 'gradcap':
        g.ell(15.5, 11, 6, 2.5, 'navy', ymax=11)
        g.rect(10, 7, 21, 7, 'sky2')
        g.rect(7, 8, 24, 8, 'navy2')
        g.rect(10, 9, 21, 9, 'navy')


def _eyes(g, mood, blink):
    for i, (ex, ey) in enumerate(EYES):
        m = 'happy' if (mood == 'wink' and i == 1) else mood
        if m == 'sleep':                                  # closed, relaxed lids
            g.px([(ex, ey + 1), (ex + 1, ey + 2), (ex + 2, ey + 1)], 'ink')
        elif blink and m not in ('happy', 'money'):
            g.rect(ex, ey + 2, ex + 1, ey + 2, 'ink')
        elif m == 'happy':
            g.px([(ex, ey + 1), (ex + 1, ey), (ex + 2, ey + 1)], 'ink')
        elif m == 'shock':
            g.rect(ex, ey, ex + 2, ey + 2, 'ink')
            g.px([(ex + 1, ey + 1)], 'cream')
        elif m == 'think':
            g.rect(ex + 1, ey - 1, ex + 2, ey + 1, 'ink')
            g.px([(ex + 1, ey - 1)], 'cream')
        elif m == 'money':
            g.px([(ex + x, ey - 1 + y) for y, row in enumerate(DOLLAR) for x, ch in enumerate(row) if ch == '#'], 'g0')
        elif m in ('sad', 'angry'):
            g.rect(ex, ey + 1, ex + 1, ey + 2, 'ink')
            g.px([(ex, ey + 1)], 'cream')
            inner_up = (m == 'sad') == (i == 0)          # sad: inner ends up; angry: inner ends down
            g.px([(ex, ey - 1 if inner_up else ey - 2), (ex + 1, ey - 2 if inner_up else ey - 1)], 'au0')
        else:
            g.rect(ex, ey, ex + 1, ey + 2, 'ink')
            g.px([(ex, ey)], 'cream')


def _mouth(g, mood, talk):
    if talk == 2:
        g.px([(15, 21), (16, 21), (14, 22), (17, 22), (15, 23), (16, 23)], 'ink')
        g.px([(15, 22), (16, 22)], 'red')
    elif talk == 1 or mood in ('happy', 'money'):
        g.rect(14 if mood == 'money' else 15, 21, 17 if mood == 'money' else 16, 21, 'ink')
        g.px([(15, 22), (16, 22)], 'red')
    elif mood == 'shock':
        g.rect(15, 21, 16, 22, 'ink')
    elif mood == 'think':
        g.px([(16, 21)], 'ink')
    elif mood == 'sad':
        g.px([(15, 21), (16, 21), (14, 22), (17, 22)], 'ink')
    elif mood == 'angry':
        g.rect(14, 22, 17, 22, 'ink')
    elif mood == 'sleep':
        g.px([(15, 22), (16, 22)], 'ink')
    else:
        g.px([(14, 21), (17, 21), (15, 22), (16, 22)], 'ink')


def _outfit_details(g, outfit):
    if outfit == 'hardhat':
        g.rect(8, 13, 23, 13, 'au0')                        # brim shadow on the face
        g.px([(11, 9), (12, 9), (11, 10), (12, 10)], 'au3')  # mining lamp
        g.px([(12, 9)], 'cream')
    elif outfit == 'tie':
        g.px([(13, 23), (14, 24), (18, 23), (17, 24)], 'cream')
        g.px([(15, 24), (16, 24), (15, 25), (16, 25), (14, 26), (15, 26), (16, 26), (17, 26), (15, 27), (16, 27)], 'red')
        g.px([(15, 25)], 'coral')
    elif outfit == 'shades':
        g.rect(10, 16, 13, 18, 'ink')
        g.rect(18, 16, 21, 18, 'ink')
        g.rect(14, 16, 17, 16, 'ink')
        g.px([(11, 16), (19, 16)], 'sky')
    elif outfit == 'gradcap':
        g.px([(23, 9), (23, 10), (23, 11)], 'au2')
        g.px([(23, 12)], 'au1')
    elif outfit == 'space':                                 # glass bubble helmet over head and leaves
        for y in range(H):
            for x in range(W):
                r = np.hypot(x - OX + 0.5 - 15.5, y - OY + 0.5 - 15.5)
                if 13.4 < r < 14.4:
                    g.c[y, x] = 'cream' if (x - OX < 11 and y - OY < 9) else 'sky'
                elif 14.4 <= r < 15.3 and g.c[y, x] == '':
                    g.c[y, x] = 'ink'
        g.px([(8, 8), (8, 9), (9, 7)], 'cream')


def _shapes(g, mood, pose, f, outfit, stage):
    """The volumes (arms, feet, coin body, hat, leaves); g is a flat Grid or a painted _VolGrid."""
    _arms(g, mood, pose, f)
    _feet(g, pose, f)
    g.ell(CX, CY, R, R, 'au2', 'au1', 'au3')
    _hat(g, outfit)
    _leaves(g, stage, f)


def sprite(mood='idle', pose='stand', frame=0, outfit=None, stage=2, talk=0, blink=False, signs=True):
    g, bob = _flat(mood, pose, frame, outfit, stage, talk, blink, signs)
    if outfit in costumes.NAMES:
        im = g.image(dy=0)
        out = Image.new('RGBA', im.size, (0, 0, 0, 0))
        out.paste(costumes.dress(im, outfit, mood, pose, frame, (OX, OY)), (0, bob))
        return out
    return g.image(dy=bob)


def _flat(mood, pose, frame, outfit, stage, talk, blink, signs):
    g = Grid(W, H, OX, OY)
    f = frame
    _shapes(g, mood, pose, f, outfit, stage)
    g.outline()
    g.base = g.c.copy()                                      # everything drawn after this is a detail
    for y in range(H):                                       # coin rim, only on the gold body
        for x in range(W):
            r = np.hypot(x - OX + 0.5 - CX, y - OY + 0.5 - CY) / R
            if 0.8 < r < 0.9 and g.c[y, x] in GOLD:
                g.c[y, x] = 'au0' if g.c[y, x] == 'au1' else 'au1'
    if outfit != 'shades':
        _eyes(g, mood, blink)
    g.px([(9, 20), (10, 20), (21, 20), (22, 20)], 'coral')
    if mood == 'sad':
        g.px([(11, 19), (11, 20)], 'sky')
    _mouth(g, mood, talk)
    _outfit_details(g, outfit)
    if signs and pose != 'cheer':
        props(g, 'happy' if mood == 'money' else mood, f, top=3 if stage < 3 else 0)
    if signs and mood == 'sleep':                            # a Z drifting up beside the leaves
        zy = (2, 1, 0, 0, 1, 2, 3, 3)[f % 8]
        g.px([(x, zy) for x in range(25, 29)] + [(27, zy + 1), (26, zy + 2)] + [(x, zy + 3) for x in range(25, 29)], 'cream')
    bob = WALK_BOB[f % 4] if pose == 'walk' else (0, 0, 0, 1, 1, 1, 0, 0)[f % 8]
    return g, bob


# ---------------------------------------------------------------- painted style
class _VolGrid:
    """Grid-compatible front end for painted.Volume: the same shape calls become lit 3D volumes."""

    def __init__(self, ramps):
        import painted
        self.v = painted.Volume(W, H)
        self.ramps = ramps

    def ell(self, cx, cy, rx, ry, base, shade=None, light=None, ymax=None):
        clip = None if ymax is None else (lambda x, y, m=ymax + OY + 1: y < m)
        self.v.ellipse(cx + OX, cy + OY, rx, ry, self.ramps[base], clip=clip)

    def rect(self, x0, y0, x1, y1, c):
        self.v.box(x0 + OX, y0 + OY, x1 + OX, y1 + OY, self.ramps[c])


def painted_sprite(mood='idle', pose='stand', frame=0, outfit=None, stage=2, talk=0, blink=False, signs=True):
    """Sprout in the 'painted' style (form shading, hue-shifted ramps, sel-out outline).
    Same design and pixel grid as sprite(): volumes are re-lit, the face and details are copied over.
    Returns (W + 2) x (H + 3) RGBA."""
    import painted as P
    gold = P.ramp((252, 206, 66), cool=(150, 70, 52))      # warm shadows keep the coin golden, not olive
    leaf, stem = P.ramp((112, 190, 84)), P.ramp((44, 122, 70))
    navy = P.ramp((52, 70, 120))
    ramps = {'au1': gold, 'au2': gold, 'au3': gold, 'g0': stem, 'g1': leaf, 'g2': leaf,
             'coral': P.CAP, 'navy': navy, 'navy2': navy, 'sky2': navy}
    space = outfit == 'space'
    g, bob = _flat(mood, pose, frame, None if space else outfit, stage, talk, blink, signs)
    vg = _VolGrid(ramps)
    _shapes(vg, mood, pose, frame, None if space else outfit, stage)
    casters = tuple(ramps[k] for k in ('coral', 'navy')) + (leaf,)
    body = np.array(vg.v.finish(casters=casters))
    colours = {'ink': P.EYE, 'cream': (255, 255, 255), 'red': P.TONGUE, 'coral': P.BLUSH, 'sky': (150, 214, 255),
               'g0': P.MONEY[1], 'g1': P.MONEY[2], 'au3': P.LEMON[4]}
    for y, x in zip(*np.nonzero(g.c != g.base)):
        k = g.c[y, x]
        if k in ('au0', 'au1'):                              # rim and brows: one shade darker than the lit coin
            body[y + 1, x + 1, :3] = P.mix(tuple(int(v) for v in body[y + 1, x + 1, :3]), (46, 34, 92), 0.3)
        elif k in colours:
            body[y + 1, x + 1] = colours[k] + (255,)
    im = Image.fromarray(body, 'RGBA')
    if space:                                                # glass bubble, like the painted astronauts
        from PIL import ImageDraw
        hl = Image.new('RGBA', im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(hl)
        cx, cy, r = 15.5 + OX + 1, 15.5 + OY + 1, 14.4
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(170, 220, 255, 60), outline=(214, 236, 255, 235))
        d.arc([cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2], 200, 250, fill=(255, 255, 255, 230), width=2)
        im.alpha_composite(hl)
    if outfit in costumes.NAMES:
        im = costumes.dress(im, outfit, mood, pose, frame, (OX + 1, OY + 1))
    out = Image.new('RGBA', (W + 2, H + 3), (0, 0, 0, 0))
    out.paste(im, (0, bob))
    return out


def mini_sprite(mood='idle', pose='stand', frame=0, outfit=None, blink=False, painted=False):
    """Half-size Sprout (about 20 x 19) for long shots. Plain 2x shrinking smears the face away,
    so the body is box-filtered, re-outlined and the eyes and blush are placed by hand."""
    space = outfit == 'space'
    kw = dict(mood=mood, pose=pose, frame=frame, outfit=None if space else outfit, signs=False)
    hi = painted_sprite(**kw) if painted else sprite(**kw)
    a = np.array(hi.crop((0, 0, hi.width // 2 * 2, 38))).astype(np.float32)
    al = a[..., 3:4] / 255
    h, w = a.shape[0] // 2, a.shape[1] // 2
    pm = np.concatenate([a[..., :3] * al, al], -1).reshape(h, 2, w, 2, 4).mean((1, 3))
    solid = pm[..., 3] >= 0.4
    rgb = pm[..., :3] / np.maximum(pm[..., 3:4], 1e-3)
    out = np.zeros((h, w, 4), np.uint8)
    out[solid, :3] = np.clip(rgb[solid] * 1.08, 0, 255)          # box filtering dulls it a little
    out[solid, 3] = 255
    edge = solid & ~(np.roll(solid, 1, 0) & np.roll(solid, -1, 0) & np.roll(solid, 1, 1) & np.roll(solid, -1, 1))
    ink, blush = (COL['ink'], COL['coral']) if not painted else ((34, 22, 44), (240, 120, 122))
    out[edge, :3] = ink
    cx = 10 if painted else 9                                     # painted sprites carry a 1 px border
    for ex in (cx - 3 if painted else cx - 2, cx + 2):
        out[12 if blink or mood == 'sleep' else 11:13, ex, :3] = ink
    out[13, [cx - 5, cx + 4], :3] = blush
    if mood in ('happy', 'shock', 'money'):
        out[14, cx - 1:cx + 1, :3] = ink
    im = Image.fromarray(out, 'RGBA')
    if space:
        from PIL import ImageDraw
        hl = Image.new('RGBA', im.size, (0, 0, 0, 0))
        r = 8.6
        ImageDraw.Draw(hl).ellipse([cx - r, 9.5 - r, cx + r, 9.5 + r], fill=(170, 220, 255, 60),
                                   outline=(214, 236, 255, 235))
        im.alpha_composite(hl)
    return im


# ---------------------------------------------------------------- lip sync
def mouth_track(audio, fps=30, start=0.0, dur=None):
    """One mouth level (0 closed, 1 half, 2 open) per video frame, from the VO loudness."""
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(start)] + (['-t', str(dur)] if dur else []) + \
          ['-i', audio, '-f', 's16le', '-ac', '1', '-ar', '16000', '-']
    pcm = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.int16) / 32768.0
    hop = 16000 // fps
    n = len(pcm) // hop
    rms = np.sqrt((pcm[:n * hop].reshape(n, hop) ** 2).mean(1))
    rms /= max(np.percentile(rms, 95), 1e-6)
    levels = np.digitize(rms, [0.18, 0.5])
    for i in range(1, n - 1):                                # drop 1-frame flickers
        if levels[i - 1] == levels[i + 1] != levels[i]:
            levels[i] = levels[i - 1]
    return levels.tolist()


# ---------------------------------------------------------------- previews
def _cell(img, spr, x, y, scale, label):
    w, h = W * scale, (H + 2) * scale
    img.paste(COL['navy2'], (x, y, x + w, y + h))
    big = spr.resize((w, h), Image.NEAREST)
    img.paste(big, (x, y), big)
    pixel.draw_text(img, label.upper(), x + w // 2, y + h + 16, col=COL['sky'], scale=2, outline=COL['ink'])


def sheet(path, scale=5):
    rows = [
        ('EXPRESSIONS', [(m, sprite(m, frame=4)) for m in MOODS]),
        ('POSES', [(p, sprite('happy' if p == 'cheer' else 'idle', p, frame=1 if p == 'walk' else 0)) for p in POSES]),
        ('OUTFITS', [(o or 'none', sprite('idle', frame=0, outfit=o)) for o in OUTFITS]),
        ('GROWS WITH THE SERIES', [(f'stage {s}', sprite('happy', frame=0, stage=s)) for s in (1, 2, 3)]
         + [('talk 1', sprite(talk=1)), ('talk 2', sprite(talk=2))]),
    ]
    cw, ch, pad = W * scale, (H + 2) * scale, 16
    img = Image.new('RGB', (pad + max(len(c) for _, c in rows) * (cw + pad), 80 + len(rows) * (ch + 90)), COL['navy'])
    pixel.draw_text(img, 'SPROUT - CHARACTER KIT', img.width // 2, 40, col=COL['au2'], scale=4, outline=COL['ink'])
    y = 80
    for title, cells in rows:
        pixel.draw_text(img, title, pad, y + 14, col=COL['cream'], scale=2, outline=COL['ink'], anchor='lm')
        y += 32
        for i, (label, spr) in enumerate(cells):
            _cell(img, spr, pad + i * (cw + pad), y, scale, label)
        y += ch + 58
    img.save(path)


def gif(path, frames, scale=8, ms=140):
    out = []
    for spr in frames:
        bg = Image.new('RGB', (W * scale, (H + 2) * scale), COL['navy2'])
        big = spr.resize(bg.size, Image.NEAREST)
        bg.paste(big, (0, 0), big)
        out.append(bg)
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0)


def talk_demo(audio, out, seconds=12, fps=30, size=1080):
    """Square clip of Sprout lip-syncing to the start of the VO: waves hello, then talks."""
    levels = mouth_track(audio, fps, dur=seconds)
    scale = size // (H + 2)
    cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{size}x{size}',
           '-r', str(fps), '-i', '-', '-t', str(seconds), '-i', audio, '-map', '0:v', '-map', '1:a',
           '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-c:a', 'aac', '-shortest', out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, lv in enumerate(levels):
        t = i / fps
        f = int(t * 7)
        pose = 'wave' if t < 2.0 else 'stand'
        spr = sprite('happy' if t < 2.0 else 'idle', pose, f, talk=lv, blink=f % 22 == 0)
        bg = Image.new('RGB', (size, size), COL['navy'])
        big = spr.resize((W * scale, (H + 2) * scale), Image.NEAREST)
        bg.paste(big, ((size - big.width) // 2, (size - big.height) // 2), big)
        ff.stdin.write(bg.tobytes())
    ff.stdin.close()
    ff.wait()


if __name__ == '__main__':
    root = os.path.join(os.path.dirname(__file__), '..')
    build = os.path.join(root, 'build')
    sheet(os.path.join(build, 'sprout_sheet.png'))
    gif(os.path.join(build, 'sprout_walk.gif'), [sprite(pose='walk', frame=f) for f in range(8)], ms=150)
    gif(os.path.join(build, 'sprout_wave.gif'), [sprite('happy', 'wave', f, blink=f == 6) for f in range(8)])
    gif(os.path.join(build, 'sprout_outfits.gif'),
        [sprite('happy' if o else 'idle', frame=f, outfit=o, blink=f == 6) for o in OUTFITS for f in range(8)])
    if '--no-video' not in sys.argv:
        talk_demo(os.path.join(root, 'vo.mp3'), os.path.join(root, 'output', 'sprout_talk_demo.mp4'))
    print('wrote build/sprout_sheet.png, build/sprout_*.gif, output/sprout_talk_demo.mp4')
