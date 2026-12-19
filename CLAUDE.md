# Project: pixel-art finance videos

This project makes code-generated pixel-art YouTube Shorts for a finance / crypto / stocks / economics channel. See [README.md](README.md) for how to render.

## Before any new animation, read these two guides (required)

1. **[STYLE_GUIDE.md](STYLE_GUIDE.md)**: the channel look. Every video uses the hand-shaded "painted" pixel-art style of the approved reference `output/lemonade_short_painted_sprout.mp4`, plus its do's, don'ts and QA checklist. Don't ask the user which style to use: it is always this one.
2. **[SPROUT_GUIDE.md](SPROUT_GUIDE.md)**: the mascot. Every video stars **Sprout**, the gold-coin seedling.

## Non-negotiables

- Render with `python src/render.py --style painted --mascot sprout`. Everything is form-shaded with the painted engine (`painted.Volume`, `painted.ramp`). Never use flat sprites.
- Draw Sprout only from `src/sprout.py`:
  - `painted_sprite` for close shots
  - `mini_sprite(..., painted=True)` for long shots
  Never redraw or restyle it. New outfits, moods or poses become options there.
- Sprout hosts: it waves in the hook, reacts to the numbers, signs off in the CTA, and lip-syncs the VO (`sprout.mouth_track()`).
- No stamp or tag overlays ("SIMPLE ✓", "SOLD!"). Clouds come from `painted.cloud` only (no outlines, no block bottoms).
- Nothing covers Sprout's face, flies across text, or overlaps the HUD or captions.
- Run the QA pass in STYLE_GUIDE.md section 6 (2 fps contact sheets) before delivering a render.

## Review workflow: preview first, render only when the user says so

- **Never render the full MP4 until the user explicitly asks for the final render** (e.g. "render final now"). Finishing an animation, fixing comments, or passing QA is not permission to render.
- All review happens in the live preview tool: `python tools/preview.py --port 8765 --video <name>` (launch config `preview` in `.claude/launch.json`), then open http://localhost:8765. It reloads by itself when `src/*.py` changes, so after each edit just tell the user to look in the preview.
- The user pins comments on frames there. They land in `review/<video>_notes.json`. When asked to "check my comments / pin review", read that file, fix every open note, then set `done: true` and write a short `reply` saying what changed.
- To check your own work while iterating, use the preview's frames or `python src/render.py ... --stills <t> ...` (single frames), never a full render.
- When the user does ask for the final render: render, run the STYLE_GUIDE section 6 QA, fix anything it finds, re-render, and report what was fixed.

## YouTube metadata (title, description, hashtags, tags)

When asked to write a video's metadata, base it on the final VO and save it in a `## YOUTUBE METADATA` section of `SCRIPT.md`.

Follow YouTube's rules:
- Pick 1-2 main topic words and use them prominently in both the title and description. Titles can be up to 100 characters and descriptions up to 5,000.
- Write a new description for each video and put the most important information first.
- Only use hashtags directly related to the video. Never use more than 60, because YouTube then ignores them all.
- Tags are only for common misspellings. Don't list tags or repeat keywords in the description.
- Links in Shorts descriptions and comments aren't clickable, so never write "click the link". Point to the channel profile instead, but only if the link is really set up there.

Channel defaults:
- Keep titles short, with the topic as early as possible.
- Use 2-4 hashtags.
- Never promise results or present a joke money plan as real advice. If a video is satire, make that clear in the first line of the description.
- Don't make up search volumes, stats or quotes. Keyword picks are judgment calls unless backed by real data, such as the Research tab in YouTube Analytics, and must be labeled that way.
- Metadata mainly helps in search. Shorts feed reach depends on how viewers respond, so fix low reach through the hook and retention, not more keywords.
