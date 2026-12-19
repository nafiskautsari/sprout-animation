# Most Traders Quit: Buy the Haystack (PLAN)
**Format:** YouTube Shorts · 1080×1920 · painted pixel art · ~44.7 s (42.7 s VO + 2 s silent sign-off tail; VO `voice-over/vo-most-traders-quit.mp3`) · host: **Sprout**
**Video key:** `traders` → `python src/render.py --video traders --style painted --mascot sprout`
**Tone:** fast, punchy contrast: the frantic trader vs the sleepy investor.

**Story spine:** Sprout *tries* day trading first (sweaty, panicking, losing coins), then learns the lazy way, buys the whole haystack, and naps while the money grows. That fits Sprout's personality: a naive beginner who panics cutely and learns the lesson by the end.

**Running gags (no stamps):**
- **The clock**: a wall clock spins frantically for the trader; for the investor it's replaced by a calm moon and "Zzz".

---

## VO (transcribed, 42.7 s)

> 95% of day traders lose money and quit within two years. They stare at candlestick charts 12 hours a day, buy expensive indicators, and panic with every tick. Yet, lazy investors who buy just one single asset and go to sleep consistently beat Wall Street hedge funds. Day trading is a casino where you bet against billion-dollar algorithms. An index fund like the S&P 500 lets you own the 500 strongest companies in America. Apple, Microsoft, Nvidia, Google? They work around the clock. You just collect the wealth. As Warren Buffett famously said, don't look for the needle in the haystack. Just buy the whole haystack!

---

## Scene table (times from Whisper word timestamps)

| # | Time | VO | Scene | Sprout |
|---|---|---|---|---|
| 1 hook | 0.0–4.9 | "95% of day traders lose money and quit within two years." | Street outside a trading floor. 20 mini traders in a row; on "95%" a big shaded **95%** pops in and 19 of them slump and walk off one by one ("quit"), leaving one. A two-year calendar flips on "two years". | Waves in on frame 1 (close shot, left), then `shock` on "lose money". |
| 2 desk | 4.9–11.9 | "They stare at candlestick charts 12 hours a day, buy expensive indicators, and panic with every tick." | Dark trading room, Sprout behind a desk with 3 glowing monitors of animated candlesticks. Wall clock spins 12 hours (sky in window goes day → night). On "indicators" shiny gadget boxes with price tags drop onto the desk (coins fly out). On "every tick" the chart jitters red/green with tick SFX and small shakes. | `think` (staring, eye bags) → `money` on indicators → `shock` + sweat on each tick |
| 3 lazy | 11.9–20.4 | "Yet lazy investors who buy just one single asset and go to sleep consistently beat Wall Street hedge funds." | Block-wipe to a bright grassy hill. Sprout drops ONE coin into a box marked S&P 500, then lies in a hammock between two trees, Zzz. Split race on "consistently beat": a green line (Sprout, sleeping) overtakes a grey line from a glass Wall Street tower with suited hedge-funders. | `happy` → sleeping (closed eyes; new `sleep` mood in sprout.py if needed) |
| 4 casino | 20.4–24.9 | "Day trading is a casino where you bet against billion-dollar algorithms." | Flashback: casino table with slot machine. Across the table a huge server-rack robot ("ALGO") with glowing eyes and a mountain of gold. Sprout pushes in its last chip, robot sweeps it. | `sad` / `shock` (small, dwarfed by the robot) |
| 5 index | 24.9–30.7 | "An index fund like the S&P 500 lets you own the 500 strongest companies in America." | A big basket labelled S&P 500. Tiny painted company buildings rain into it while a counter ticks 1 → **500**. US-flag colours in the backdrop sky. | `point` at the basket, `happy` |
| 6 work | 30.7–36.7 | "Apple, Microsoft, Nvidia, Google? They work around the clock. You just collect the wealth." | Four tall office towers pop up one per name (names as shaded text on each building, **no logos**). Day/night cycles fast over them with windows lit, coins flowing down pipes into Sprout's basket. | Sprout in a beach chair with shades, `money` mood, coins landing beside it (never over its face) |
| 7 haystack | 36.7–42.7 | "…don't look for the needle in the haystack. Just buy the whole haystack!" | Farm field at sunset. A stressed trader digs through a haystack with a magnifying glass. On "just buy the whole haystack" Sprout cheers, rolls the entire haystack away / sits on top of it, gold sparkles. | `think` → `cheer` |
| 8 tail | 42.7–44.7 | (silent, music outro) | Close-up of Sprout waving with a FOLLOW! bubble beside it (not over its face). | `wave`, `happy` |

**Decisions (agreed):** no HUD counter (top stays clear, numbers live in the scenes); the VO's Buffett attribution stays as recorded; Sprout is the day trader who learns the lesson; 2 s silent sign-off tail.

Transitions: block-wipes between scenes (as in the crash Short). Music: frantic/minor bed for scenes 2 and 4, bright bed from scene 3 and 5 on.

## Build steps

1. Clean word timings → `src/traders_words.json` (fix Whisper slips: "by" → "buy", "pay work" → "They work").
2. `src/traders_timeline.py`: scenes, shakes, SFX, dark-music windows.
3. `src/traders_scenes.py`: one function per scene, painted engine only. New props (monitors + candlesticks, indicator gadget boxes, wall clock, hammock, casino table + robot, basket, office towers, haystack, magnifying glass) go into `painted_assets.py` in Volume style.
4. Any new Sprout bits (sleep face, beach chair/shades pose) as options in `src/sprout.py`, then regenerate the sheet.
5. Wire `--video traders` into `render.py` and `tools/preview.py`.
6. Review in the live preview (`python tools/preview.py --video traders`). No full render until you say "render final".

---

## YOUTUBE METADATA

**File:** `output/02_traders_quit_short_painted_sprout.mp4`

**Title:**

```text
Why Most Day Traders Quit: Buy the Whole Haystack
```

**Alternate title:** `Day Trading vs Index Funds: Buy the Haystack`

**Description:**

```text
Day trading vs index funds: why most day traders quit, and why Sprout buys the whole haystack instead.

Sprout tries day trading first, with 12-hour charts, expensive indicators and panic at every tick. Then it learns the lazy way: an S&P 500 index fund and a nap in a hammock.

Correction: the haystack quote comes from Vanguard founder John Bogle, not Warren Buffett.

General education, not financial advice. All investing has risk, and index funds can lose money too.

#daytrading #indexfunds #investing #sp500
```

**Tags:** none needed (no common misspelling to cover)

**Keyword note:** "day trading" and "index funds" are judgment calls based on the video's topic, not measured search data.

**Fact-check notes on the recorded VO:**
- The "don't look for the needle" quote is John Bogle's, but the VO credits Warren Buffett.
- No primary source was found for "95% of day traders lose money and quit within two years". Research supports "most day traders lose money", so the metadata doesn't repeat the 95% figure.
