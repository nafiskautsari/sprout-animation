# Sprout: Character Guide

Sprout is the mascot of this finance / crypto / stocks / economics channel. **Every video includes Sprout.** It is the channel's visual stamp, so it must look exactly the same every time.

![Sprout character kit](build/sprout_sheet.png)

## Who Sprout is

- **What:** a small gold coin with a seedling growing out of its head. It's the "Baby Groot of compound interest".
- **Personality:** curious, optimistic and a little naive. Sprout gets very excited when things go up, panics in a cute way during crashes, and always learns the lesson by the end. Sprout is a beginner, like the viewer, not an expert.
- **Role in videos:** host and reaction face. Sprout introduces the topic, reacts to the numbers (happy at gains, shocked at crashes), points at charts, and signs off at the end.
- **Speaks?** Sprout lip-syncs the narrator's voiceover. When someone else is narrating, Sprout just reacts.

## The rules (consistency)

1. **Never redraw Sprout by hand, and never invent a new version.** Always draw it from [src/sprout.py](src/sprout.py). The channel style is painted (see [STYLE_GUIDE.md](STYLE_GUIDE.md)), so use `sprout.painted_sprite(...)` for close shots and `sprout.mini_sprite(..., painted=True)` for long shots. `sprout.sprite(...)` is the flat version.
2. **Don't change Sprout's base design:** gold coin body with a rim, two green leaves, ink outline, two eyes, pink blush, stubby feet and arms. If a scene needs something new (a new outfit, mood or pose), **add it as an option in `src/sprout.py`** and show it on the sheet. Don't make a one-off copy.
3. **Use only the colours in `mascot.COL`:** the finance palette of navy, money green and gold. Sprout's body is always gold.
4. **Pixel art only.** Scale up by whole numbers (`scale=1, 2, 3…`) with nearest-neighbour resizing. No rotation of Sprout except small playful tilts, and no smooth or blurry scaling.
5. Sprout should appear **in the hook (first 3 s)** and **in the CTA / sign-off**, and react at least once in between.

## API

```python
import sprout, pixel

spr = sprout.sprite(mood='happy', pose='wave', frame=f, outfit=None, stage=2, talk=0, blink=False)
pixel.blit(img, spr, x, y, scale=2, anchor='mb')   # x, y = bottom-middle (feet)
```

The sprite is a 38×42 RGBA image. On the 180×320 Shorts canvas, `scale=1` is a small corner host and `scale=2` is a hero shot.

| Parameter | Values | Use it for |
|---|---|---|
| `mood` | `idle` `happy` `shock` `think` `sad` `wink` `money` `angry` | happy = gains / bull run, shock = crash / scary number, think = "but wait…", sad = losses, wink = tip or secret, money = $ eyes / greed / FOMO, angry = fees / scams / inflation |
| `pose` | `stand` `walk` `wave` `point` `cheer` | wave in the hook and sign-off, point at charts and numbers (Sprout points to its right, so `flip=True` points left), cheer for big wins, walk for transitions |
| `frame` | int, increasing | drives the idle bob, leaf sway, walk cycle and wave. In a 30 fps video use `frame = int(t * 7)` |
| `outfit` | `None` `hardhat` `tie` `shades` `gradcap` `space` | hardhat = crypto mining / building, tie = Wall Street / stocks / business, shades = "to the moon" / hype, gradcap = economics lessons / explainers, space = bubble helmet for moon / space scenes |
| `outfit` (costumes) | `boxmask` `vaultmask` `teatowel` `super` | boxmask = cardboard Baron Vault mask, for a short gag only because it hides the face; vaultmask = steel safe-door mask, eyes and mouth stay visible; teatowel = broke homemade hero; super = Super Sprout, for big wins. Drawn in `src/costumes.py`, preview with `python tools/costume_sheet.py` |
| `stage` | `1` `2` `3` | leaves grow across a series (episode 1 → 1 leaf, … finale → gold bud). The default is `2` |
| `talk` | `0` `1` `2` | mouth openness, for lip-sync |
| `signs` | bool | `False` hides the mood signs above the head when the scene has its own effects |
| `blink` | bool | blink about every 3 s: `blink = int(t * 7) % 22 == 0` |

**Lip-sync to a VO:**

```python
levels = sprout.mouth_track('vo.mp3', fps=30)          # one 0/1/2 per video frame
spr = sprout.sprite(mood, pose, int(t * 7), talk=levels[frame_index], blink=...)
```

See `sprout.talk_demo()` for a complete working example (it writes `output/sprout_talk_demo.mp4`).

## Staging tips

- Never put props (bags, bills, signs) over Sprout's face. Hold them beside its hand, at about +20 px on x and level with its mouth.

- Put Sprout on a **solid or simple background** so its ink outline reads clearly. Navy works best.
- Leave room above Sprout's head: the mood signs (arrows, sweat drop, thought dots) are drawn there.
- Match the mood to the money counter or chart: number up → `happy` / `cheer`, number down → `shock` / `sad`.
- Keep Sprout in a **consistent corner** (for example bottom-left) when it's only reacting, so viewers learn where to look.

## Painted (shaded) style

`sprout.painted_sprite(...)` takes the same arguments as `sprite()` and draws Sprout with the painted style's form shading: a lit 3D coin, warm gold shadows, and a sel-out outline. Use it in any video rendered with `--style painted`. The face and details are copied from the flat version, so both styles look the same apart from the shading. The output is 2 px wider and 1 px taller than `sprite()`.

## Long shots (small Sprout)

For a distant or small Sprout, use `sprout.mini_sprite(mood, pose, frame, outfit=..., blink=..., painted=...)`, which is about 20×19. **Never shrink the full sprite with a resize**, because the face smears away. The mini version is re-outlined and has its eyes and blush placed by hand, so it stays readable.

## Reusing existing scenes

The lemonade Short shows how to cast Sprout in an animation that was built for another character. `scenes.py` swaps `kid()` for a Sprout adapter when the video is rendered with `--mascot sprout`. Sprout is shorter than a human, so it is lifted (`KID_UP`) wherever it peeks over a counter or window.

## Preview

Run `python src/sprout.py` to regenerate the sheet, the GIFs and the talking demo. Do this after adding any new option, and check `build/sprout_sheet.png`.
