"""python tools/costume_sheet.py -> output/sprout_costumes.png: Sprout's masks and hero costumes, painted style."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ['PIXEL_STYLE'] = 'painted'
sys.path.insert(0, os.path.join(ROOT, 'src'))
from PIL import Image                 # noqa: E402
import pixel                          # noqa: E402,F401
import painted as P                   # noqa: E402
import sprout                         # noqa: E402

CELLS = [('CARDBOARD MASK', 'boxmask', 'angry', 'stand'), ('METAL MASK', 'vaultmask', 'idle', 'stand'),
         ('TEA-TOWEL HERO', 'teatowel', 'happy', 'stand'), ('SUPER SPROUT', 'super', 'happy', 'cheer')]
CW, CH = 100, 112
img = Image.new('RGB', (CW * 2, CH * 2), (44, 46, 92))
for i, (label, outfit, mood, pose) in enumerate(CELLS):
    x, y = CW * (i % 2), CH * (i // 2)
    img.paste((58, 62, 116), (x + 3, y + 3, x + CW - 3, y + CH - 3))
    spr = sprout.painted_sprite(mood, pose, outfit=outfit, signs=False)
    spr = spr.resize((spr.width * 2, spr.height * 2), Image.NEAREST)
    P.local_shadow(img, x + CW // 2, y + 82, 46, 3)
    img.paste(spr, (x + CW // 2 - spr.width // 2, y + 6), spr)
    P.shaded_text(img, label, x + CW // 2, y + 99, P.LEMON)
out = os.path.join(ROOT, 'output', 'sprout_costumes.png')
img.resize((img.width * 6, img.height * 6), Image.NEAREST).save(out)
print(out)
