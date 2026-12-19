"""YouTube channel profile picture: the upper half of Sprout on a white pixel background.

    python tools/profile_picture.py      -> output/sprout_profile.png, 840 x 840 (+ a circle-crop preview in build/)

Sprout is drawn from src/sprout.py (painted style), never redrawn; it is scaled by a whole number
with nearest-neighbour so every art pixel stays a crisp square.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ['PIXEL_STYLE'] = 'painted'
sys.path.insert(0, os.path.join(ROOT, 'src'))

import numpy as np                    # noqa: E402
from PIL import Image, ImageDraw      # noqa: E402

import pixel                          # noqa: E402,F401  (sets up the painted style before sprout is used)
import sprout                         # noqa: E402

GRID, SCALE = 28, 30                  # 28 x 28 art pixels, 30x -> 840 x 840
TOP, CUT = 9, 33                      # sprite rows kept: the leaves down to just below the mouth
SHIFT_X = -6                          # sprite columns 7..32 (coin + waving arm) -> canvas 1..26


def background():
    """White, with a faint diagonal scatter of pale pixels so it still reads as pixel art."""
    a = np.full((GRID, GRID, 3), 255, np.uint8)
    for y in range(GRID):
        for x in range(GRID):
            if (x + 2 * y) % 7 == 0 and (x * 3 + y) % 5 == 0:
                a[y, x] = (238, 242, 250)
    return Image.fromarray(a)


def profile():
    spr = sprout.painted_sprite('happy', 'wave', frame=0, signs=False)
    bust = spr.crop((0, TOP, spr.width, CUT))
    img = background().convert('RGBA')
    img.alpha_composite(bust, (SHIFT_X, GRID - bust.height))           # cut off by the bottom edge, like a portrait bust
    return img.convert('RGB').resize((GRID * SCALE, GRID * SCALE), Image.NEAREST)


if __name__ == '__main__':
    out = os.path.join(ROOT, 'output', 'sprout_profile.png')
    im = profile()
    im.save(out)
    prev = Image.new('RGB', im.size, (24, 24, 32))                # how YouTube shows it: a circle
    m = Image.new('L', im.size, 0)
    ImageDraw.Draw(m).ellipse([0, 0, im.width - 1, im.height - 1], fill=255)
    prev.paste(im, (0, 0), m)
    os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
    prev.save(os.path.join(ROOT, 'build', 'sprout_profile_circle.png'))
    print(out)
