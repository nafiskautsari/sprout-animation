# Visual Style Guide: the channel look

Every new animation in this project, whatever the script, must look like the approved reference video:
**`output/lemonade_short_painted_sprout.mp4`**, rendered with `--style painted --mascot sprout`.

![Approved style reference](docs/style_reference.png)

Read this file and [SPROUT_GUIDE.md](SPROUT_GUIDE.md) before planning a video. You don't need to ask the user which style to use: it is always this one.

---

## 1. The look in one paragraph

**Hand-shaded ("painted") pixel art.** Chunky pixels, rendered on a 180×320 logical canvas and scaled up 6× with nearest-neighbour to 1080×1920 at 30 fps. Every object is a lit 3D form: spheres, boxes and capsules lit from the **top-left**. Each object has its own **5-step colour ramp** whose shadows drift cool and purple and whose highlights drift warm and yellow. Objects get coloured "sel-out" outlines, cast shadows and soft contact shadows on the ground. Skies are smooth banded gradients with a glowing sun and puffy white cumulus clouds. The mood is bright, cheerful and readable at phone size. Sprout, the gold-coin seedling, is the star.

## 2. Format

| | |
|---|---|
| Output | 1080×1920 vertical Short, 30 fps, H.264 + AAC |
| Canvas | `pixel.W, pixel.H = 180, 320` logical pixels, `SCALE = 6` |
| Render | `python src/render.py --style painted --mascot sprout` |
| Top | money counter HUD and step badge (keep the top ~40 logical px clear) |
| Bottom | karaoke captions in the 5×7 pixel font (keep the caption band clear: about display y 205–250 logical) |
| Audio | VO + synthesized chiptune bed + SFX (`src/audio.py`) |

## 3. How to draw things (DO)

**Use the painted engine. Never draw flat, unshaded sprites in a painted video.**

- **Sprites:** build them with `painted.Volume` (`ellipse`, `box`, `capsule`) and then `.finish(casters=...)`. This gives form shading, cast shadows, seam lines and sel-out outlines. Faces and tiny details go on top with `painted.paint(...)`. See `painted_assets.py` for many examples (truck, rocket, money bag, phone, briefcase…).
- **Colours:** use `painted.ramp(base)` for any new material. Reuse the existing ramps (`SKIN`, `WOOD`, `LEMON`, `MONEY`, `GLASS`, `CLOTH`, `CAP`, `SHIRT`…) before inventing new ones. Pure black, pure white and raw saturated RGB are never fills; only highlights may approach white.
- **Light:** always from the top-left (`painted.LIGHT`). Shadows fall to the bottom-right.
- **Pixel size:** one art pixel is one logical pixel everywhere. A sprite shown at "scale 2" must come with a natively drawn `.hi` version (see `painted_assets.person`), not a 2× blow-up. Never smooth-scale, blur or freely rotate sprites.
- **Grounding:** anything standing on the ground gets a contact shadow (`blit(..., ground=True)` / `painted.local_shadow`).
- **Skies:** `painted.pixel_sky` bands plus `sun_glow`, or `painted_assets.banded` for other colours. Use `painted_assets.space_bg` for space and `world_sky` for tall camera pans.
- **Ground:** use the textured grass (`painted_assets.grass` / `grass_strip`), not a flat green fill.
- **Clouds:** always `painted.cloud(w, seed, far)`. For a storm cloud use `painted_assets.cloud(w, dark=True)`. Never hand-draw clouds. The approved cloud look is:
  - **no outline**: white against blue sky
  - puffy, uneven tops, with the tallest puff left of centre
  - lit top-left, with each puff's lower curve shaded pale blue
  - thin pale-blue curl lines where puffs overlap
  - a thin 1-pixel base line trailing right
  - far clouds fade into the sky
- **Text in the scene:** `painted.shaded_text(...)` with a ramp, never plain single-colour text. Use dark ink on light surfaces (cheques, signs) and light text with a dark outline on busy backgrounds.
- **Motion:** pop-ins use `back_out`, moves use `ease_out`/`ease_io`, coins use `coin_flight`, scene cuts use the block-wipe transitions, and screen shake is used sparingly, only on real impacts. Keep idle life everywhere: Sprout bobbing and blinking, clouds drifting, steam, sparkles.
- **Sprout:** `sprout.painted_sprite(...)` for close shots and `sprout.mini_sprite(..., painted=True)` for long shots. Sprout lip-syncs the VO and reacts with moods. See SPROUT_GUIDE.md.

## 3b. Pacing: let the audience breathe (required)

The user found every early video too fast. New videos follow these rules:

- **One idea per shot.** Hold most shots for about 6-10 s. Move the camera slowly inside a shot instead of cutting.
- **Pause after every important fact:** about 1 s after a number or name, 1.5-2 s after a twist. If the recorded VO runs its ideas together, stretch the gaps with `tools/pace_vo.py` before timing any scene. Don't slow the voice itself.
- **Hold the picture during a pause.** No new text, props, jokes or facts. Idle life only.
- **One number on screen at a time,** kept up for at least 2 s after it is spoken.
- **Music drops back in the pauses** instead of filling them, and sound effects stay sparse.
- The hook still starts straight away: no long pause in the first 3 s.

## 4. Don'ts (things the user rejected)

- ❌ **No stamp or tag overlays.** No "SIMPLE ✓", "SOLD!" or rotated rubber-stamp boxes slapped over the art. Tell the gag with the scene, Sprout's reaction and the captions.
- ❌ **No dark outlines on clouds**, and no "loaf" clouds: a box with small bumps on top.
- ❌ **No rectangular block bottoms on clouds**, or on anything soft. Undersides follow each shape's curve.
- ❌ **Nothing covering Sprout's face.** Bags, bills and props go beside its hand, about +20 px on x and level with its mouth, or above its leaves.
- ❌ **Never shrink a sprite with a plain resize.** Faces smear away. Use the mini sprite or draw a small version.
- ❌ **No flying objects across text.** Coins, bills and particles must not pass over signs, cheques, the HUD or captions. Spawn them from behind objects or route them around.
- ❌ **No banners or labels colliding with the HUD or the caption band**, even for a few frames while the camera scrolls.
- ❌ **No low-contrast text.** Avoid grey on cream and tiny text on busy backgrounds. If you have to squint at the 1080p frame, it's too weak.
- ❌ **No flat or unshaded sprites in a painted video.** No mixing styles, and no leftover kid character: Sprout plays the lead.
- ❌ **Don't leave props floating.** People, stands and Sprout stand on the ground or behind counters, never hovering in front of them.

## 5. Making a new video from a new script

1. **Script:** write `SCRIPT.md` in the same format: hook, steps, CTA, a scene table, and running gags that don't rely on stamp overlays.
2. **VO:** record `vo.mp3`, then run `python tools/transcribe.py` and `python tools/clean_words.py` to get `src/words.json`.
3. **Timeline:** put every timing (scene starts, money counter, SFX, shakes) in a timeline module, taken from the word timestamps. Leave `STAMPS` empty.
4. **Scenes:** write one scene function per beat using the painted engine and the assets in `painted_assets.py`. Add new props there in the same Volume style. Keep the lemonade files (`scenes.py`, `timeline.py`, `painted.py`'s hook) intact as the reference implementation: copy patterns from them rather than rewriting them.
5. **Sprout** hosts: waves in the hook, reacts to every number change, and signs off in the CTA.
6. **Render** with `--style painted --mascot sprout`.

## 6. QA before delivering (always do this)

1. Extract frames at 2 fps and tile them into contact sheets (12 per sheet). Look through every sheet.
2. Check each frame against section 4. Pay special attention to:
   - Sprout's face is visible
   - nothing flies across text
   - nothing overlaps the HUD or captions
   - clouds look right
   - small text is readable
   - nothing floats
3. Zoom to full resolution on anything suspicious and fix it in code.
4. Re-check the fixed moments with `python src/render.py --style painted --mascot sprout --stills <t> ...`.
5. Only then render the full video and report what you checked and fixed.
