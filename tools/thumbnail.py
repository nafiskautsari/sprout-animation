"""Thumbnail for the lemonade Short: one big line of text, Sprout, and the stand.

    python tools/thumbnail.py      -> output/lemonade_thumbnail.png (1080 x 1920)

Drawn on the video's 180 x 320 grid and scaled 6x with nearest-neighbour, so it matches the video's pixels.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ['PIXEL_STYLE'] = 'painted'
os.environ['MASCOT'] = 'sprout'
sys.path.insert(0, os.path.join(ROOT, 'src'))

from PIL import Image                 # noqa: E402

import pixel                          # noqa: E402
import painted as P                   # noqa: E402
import painted_assets as A            # noqa: E402
import sprout                         # noqa: E402

W, H, SCALE = pixel.W, pixel.H, pixel.SCALE
WHITE = P.ramp((250, 250, 250))
STAND_BOTTOM = 268


def thumbnail():
    img = A.town_bg(0, False).convert('RGB').copy()      # no sun: it would collide with the text

    def behind(im):
        spr = sprout.painted_sprite('happy', 'wave', frame=0, signs=False)
        im.paste(spr, (W // 2 - spr.width // 2, STAND_BOTTOM - 87), spr)   # feet tucked behind the counter

    A.draw_stand(img, W // 2, STAND_BOTTOM, 2, behind=behind)
    P.shaded_text(img, '$20 >', W // 2, 34, WHITE, scale=5)
    P.shaded_text(img, '$100K', W // 2, 78, P.LEMON, scale=5)
    return img.resize((W * SCALE, H * SCALE), Image.NEAREST)


if __name__ == '__main__':
    out = os.path.join(ROOT, 'output', 'lemonade_thumbnail.png')
    thumbnail().save(out, optimize=True)
    print(out, os.path.getsize(out))
