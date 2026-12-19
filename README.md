# $20 → $100K Lemonade Stand: pixel-art Short

Every frame, sprite, subtitle and sound effect is generated from code. The only inputs are `vo.mp3` and the script.

## Render

```bash
python src/render.py
```

This writes `output/lemonade_short.mp4` (1080×1920, 30 fps, about 67 s). Rendering runs on all CPU cores.

Finance colour grade (every pixel snapped to one navy, money-green and gold palette; defined in `src/grade.py`):

```bash
python src/render.py --grade finance --out output/lemonade_short_finance.mp4
```

Previews (`--grade finance` works here too):

```bash
python src/render.py --sheet 0 67 24
```

That renders a contact sheet of 24 frames to `build/sheet.png`. To render single frames instead, run `python src/render.py --stills 3.1 46.5`; they go to `build/stills/`.

## Live preview (review before the final render)

```bash
python tools/preview.py
```

Open http://localhost:8765. Frames render on demand from the same code as `render.py`, with captions, HUD and the VO for playback. When anything in `src/` changes, the preview reloads by itself. Click a frame to pin a comment. Comments are saved to `review/<video>_notes.json` with the time, frame, scene, caption and pin position. Only run the full MP4 render once the video is approved.

## The 2008 crash Short (cookie analogy)

```bash
python src/render.py --video crash2008 --style painted --mascot sprout
```

This writes `output/crash_2008_short_painted_sprout.mp4` (69 s) from `vo-crash-2008.mp3`. The script is in `scripts/crash_2008/`, the scenes are in `src/crash_scenes.py`, the timings are in `src/crash_timeline.py` and the captions come from `src/crash2008_words.json`. `--sheet` and `--stills` work with `--video crash2008` too. To redo the word timings: `python tools/transcribe.py vo-crash-2008.mp3 scripts/crash_2008/VO_PLAIN.txt build/crash2008_words.json`, then copy that file to `src/`.

## The "most traders quit" Short (buy the haystack)

```bash
python src/render.py --video traders --style painted --mascot sprout
```

This writes `output/traders_quit_short_painted_sprout.mp4` (44.7 s: the 42.7 s VO plus a 2 s silent sign-off) from `voice-over/vo-most-traders-quit.mp3`. The plan is in `scripts/traders_quit/SCRIPT.md`, the scenes are in `src/traders_scenes.py`, the timings are in `src/traders_timeline.py` and the captions come from `src/traders_words.json`. Preview it with `python tools/preview.py --video traders`.

## If you re-record the VO

1. `python tools/transcribe.py`: Whisper word timestamps go to `build/words.json`.
2. `python tools/clean_words.py`: fixes Whisper glitches and writes `src/words.json`, which drives the subtitles.
3. Adjust the times in `src/timeline.py` (scene starts, money counter, stamps, sound effects) to match the new read.

## Channel mascot: Sprout

Sprout is a gold-coin seedling. Always draw it with `sprout.sprite(...)` so it looks identical in every video. It has 8 moods, 5 poses, 5 outfits, 3 growth stages and a talking mouth. `sprout.mouth_track('vo.mp3')` lip-syncs it to a voiceover.

```bash
python src/sprout.py
```

This writes `build/sprout_sheet.png` and the `build/sprout_*.gif` animations. It also renders `output/sprout_talk_demo.mp4`, where Sprout lip-syncs the first 12 s of the VO. To render the lemonade Short with Sprout as the lead, run `python src/render.py --mascot sprout`. That writes `output/lemonade_short_sprout.mp4`. Add `--style painted` for the hand-shaded version, which writes `output/lemonade_short_painted_sprout.mp4`. The other concepts that were considered (Penny and Moolah) are in `src/mascot.py`.

## Files

- `src/pixel.py`: palette, 5×7 pixel font, sprites (kid, stand, truck, rockets…), effects
- `src/scenes.py`: the nine scenes, the money-counter HUD, transitions
- `src/captions.py`: karaoke subtitles
- `src/audio.py`: synthesized chiptune music bed and sound effects
- `src/timeline.py`: every timing in the video
