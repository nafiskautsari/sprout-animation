# How Do You Turn 10 Coins Into 20? Inflation, Explained (PLAN)
**Format:** YouTube Shorts · 1080×1920 · painted pixel art · about 50 s · host: **Sprout**
**Video key:** `inflation` → `python src/render.py --video inflation --style painted --mascot sprout`
**VO file (to record):** `voice-over/vo-inflation.mp3`
**Tone:** a friendly big-sibling voice telling a sneaky history story. It opens as a riddle, the answer is ancient Rome cheating with coins, and then it pays off in today's prices.

---

## Inspiration & hook concept

**Source:** Tuttle Twins, *"How do you make money out of money?"*: a 60 s animated Short with **10.7M views** (https://youtu.be/o1e7la2UvGk). Found in `research/video_ideas_report.md`.

**Its hook mechanic:**
1. It opens with a **paradox question** that is also the title: *how do you make money out of money?*
2. That question is answered with a **history story**: ancient Rome shaved gold off its coins and melted the shavings into extra coins.
3. A naive character asks "won't that make them worth less?" The **payoff** is that more coins with the same gold means you need more coins to buy the same thing. That's inflation.

**Our version (same concept, own words and staging):**
- The riddle becomes **"How do you turn ten gold coins into twenty… without finding any more gold?"** Sprout holds up a pile of coins, it doubles, and Sprout looks confused.
- The answer is the same Roman coin-clipping story, but **Sprout is a gold coin**. So when the emperor's shears come out, Sprout covers its own rim in panic. That's the gag the source can't have.
- Sprout plays the naive asker ("Wait… won't that make each coin worth less?"), and the narrator answers it.
- After Rome we go beyond the source: money today, shrinkflation, the rule of 72 and a CTA.

**Running gags (no stamps):**
- **Sprout protecting its rim:** every time coins lose value, Sprout clutches its edge nervously.
- **The loaf price tag:** the HUD at the top is a small painted bread loaf with its price in coins: `1` → `2` → `3`.
- **The melt:** at the end, cash under a mattress melts like ice cream in the sun.

---

## THE ANALOGY (cheat sheet)

| In the story | In real life |
|---|---|
| A gold coin worth its gold | Commodity money: value came from the metal inside |
| Shaving coins, melting shavings into new coins | Debasement: Rome's silver denarius fell from nearly pure to a few % silver by the 3rd century |
| Bakers asking for more coins | Prices rising because each unit of money is worth less |
| Creating new money today | Money supply growing faster than goods and services |
| Smaller cone, same price | Shrinkflation |
| Cash melting under the mattress | Savings losing buying power over time |

**Fact check:**
- Roman debasement: the denarius started out nearly pure silver and was about 5% silver or less by around 270 AD. ✔ The source and the VO say **gold** for simplicity, which keeps it visual with Sprout as a gold coin. The real metal debased was mostly silver. If you want it exact, change "gold" to "silver" in the VO lines, but the gold-coin gag is stronger.
- "At 3% a year, prices double about every 24 years" is the rule of 72: 72 / 3 = 24. ✔

---

## VO (plain): read this when you record

How do you turn ten gold coins into twenty… without finding any more gold? Ancient Rome had a trick. Back then, a coin was worth the gold inside it. One coin, one loaf of bread. So the emperor shaved a little gold off every coin, melted the shavings, and made brand new coins. Twice the coins! But wait… won't that make each coin worth less? Exactly. Same gold, same bread, but twice the coins. So bakers wanted two coins for one loaf. That's inflation. Today, money isn't even gold. New money just gets created, and when it grows faster than the stuff we can buy, prices go up. Sometimes they keep the price… and just shrink the snack. Sneaky. Even at three percent a year, prices double about every twenty-four years. Cash under your mattress melts… like ice cream in the sun. Lesson? Don't just save your money. Help it grow faster than prices. Follow for more money stuff, made simple.

**About 160 words, so about 50 seconds at a quick Shorts pace.** If it runs long, cut "Twice the coins!" and "Sneaky."

## VO (TTS): same lines with tone tags

```
[curious, playful] How do you turn ten gold coins into twenty... [short pause] without finding any more gold? [sly] Ancient Rome had a trick.

[storytelling] Back then, a coin was worth the gold inside it. [cheerful] One coin, one loaf of bread.

[sneaky] So the emperor shaved a little gold off every coin, melted the shavings, and made brand new coins. [excited] Twice the coins!

[innocent, worried] But wait... won't that make each coin worth less?

[knowing] Exactly. Same gold, same bread, but twice the coins. [building] So bakers wanted two coins for one loaf. [revealing] That's inflation.

[matter-of-fact] Today, money isn't even gold. New money just gets created, and when it grows faster than the stuff we can buy, prices go up.

[sly] Sometimes they keep the price... [whisper] and just shrink the snack. [mock offended] Sneaky.

[serious] Even at three percent a year, prices double about every twenty-four years. [slowly] Cash under your mattress melts... [short pause] like ice cream in the sun.

[warm, wise] Lesson? Don't just save your money. Help it grow faster than prices. [friendly] Follow for more money stuff, made simple.
```

---

## Scene table (times are estimates until the VO is recorded and transcribed)

| # | Beat | VO | Scene | Sprout |
|---|---|---|---|---|
| 1 | hook | "How do you turn ten gold coins into twenty… without any more gold?" | Navy background, a neat stack of **10** painted gold coins beside Sprout. On "twenty" the stack pops to **20** with a `back_out` bounce and sparkles. | Waves on frame 1, then `think` (thought dots) on "without any more gold?" |
| 2 | "Rome had a trick." | | Block-wipe to a sunny Roman street: painted columns, a bakery stall with bread loaves, puffy `painted.cloud`s. HUD loaf tag appears: `1`. | `wink` |
| 3 | real gold | "…a coin was worth the gold inside it. One coin, one loaf." | A coin slices open like a cutaway and shows solid gold inside. Sprout hands one coin to the baker and gets one loaf (held beside its hand, not over its face). | `happy` |
| 4 | the shave | "…shaved a little gold off every coin, melted the shavings, made brand new coins." | The emperor's mint: a table of coins, giant shears snip a sliver off each one (snip SFX), and the shavings drop into a glowing pot. New coins plop out and the pile doubles. | `shock`: Sprout clutches its own rim and backs away from the shears (sweat drop). |
| 5 | the question | "But wait… won't that make each coin worth less?" | Close shot of Sprout lip-syncing this line (Sprout is the asker). A shaved coin beside it visibly thinner. | `think` → `sad` |
| 6 | price doubles | "Same gold, same bread, twice the coins… two coins for one loaf. That's inflation." | Back at the bakery. The baker swaps the price sign `1` → `2`, the HUD loaf tag flips to `2` (coin SFX). | `angry` (inflation mood per SPROUT_GUIDE) |
| 7 | today | "Today, money isn't even gold… prices go up." | Block-wipe to a modern street at a shop window. Painted bills pour from a printer-like money press behind the shop (spawned from behind it, never across text), and the price tags in the window tick up. HUD tag `3`. | `think` |
| 8 | shrinkflation | "…keep the price… and just shrink the snack. Sneaky." | A snack bag on the counter shrinks in three steps while its price tag stays the same (pop SFX). | `wink` on "Sneaky." |
| 9 | the melt | "…three percent a year… double about every twenty-four years… melts like ice cream in the sun." | A calendar strip flips 2026 → 2050 while a price tag climbs. Then a bedroom: a cash stack under a mattress drips and melts in a sunbeam from the window. | `shock` → `sad` |
| 10 | CTA | "Help it grow faster than prices. Follow…" | Sunny hill. Sprout plants a coin and a small money tree grows past a rising price line. A FOLLOW! bubble appears beside Sprout (not over its face). | `cheer` → `wave` sign-off |

Transitions: block-wipes between scenes. Music: bright, sneaky pizzicato bed, with a minor sting on "worth less" and on "melts".

## Build steps (after the VO is recorded)

1. Extract the plain VO above into `build/inflation_vo_plain.txt` (it is already plain text), then run `python tools/transcribe.py voice-over/vo-inflation.mp3 build/inflation_vo_plain.txt build/inflation_words.json` and clean the result into `src/inflation_words.json`.
2. `src/inflation_timeline.py`: scene starts, HUD price changes, SFX and shakes, all taken from the word timestamps.
3. `src/inflation_scenes.py`: one function per beat, using the painted engine only. New props (gold coin stack + cutaway, Roman columns + bakery + bread, shears, melting pot, money press, shop window + price tags, snack bag, calendar strip, mattress + melting cash, money tree) go into `painted_assets.py` in Volume style.
4. Any new Sprout options (e.g. a "clutching rim" pose) go in `src/sprout.py` only, then regenerate the sheet.
5. Wire `--video inflation` into `render.py` and `tools/preview.py`.
6. Review in the live preview. No full render until you say "render final".
