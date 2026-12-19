# Marvel Went Broke Before Doomsday (PLAN)
**Format:** YouTube Shorts · 1080×1920 · painted pixel art · about 71 s · host: **Sprout** · villain: **Baron Vault**
**Video key:** `marvel_broke`
**VO:** recorded as `voice-over/v0-marvel-broke.mp3` (53.3 s). The video uses the slower `voice-over/vo-marvel-broke-paced.mp3` (70.8 s), made by `python tools/pace_vo.py scripts/marvel_broke/pacing.json`
**Tone:** a fast underdog business story. Ominous when the debt arrives, hopeful from the big bet on.

**Hook concept:** timely contrast (a record-breaking movie now, a bankrupt company then). It rides the film's release and isn't modelled on one proven video.

---

## CHARACTERS: how we get recognition without lookalikes

**The real names do the work.** Sprout says "Spider-Man", "X-Men" and "Iron Man" out loud, and the names appear as plain text on contracts and a cinema sign. Viewers picture the heroes themselves.

**No superheroes on screen.** Sprout and Baron Vault are the only characters. The heroes exist as names on plain paper, and the story is told with contracts, money and the comic shop.

**Sprout's costumes tell the money story.** All are our own designs, drawn by `sprout.painted_sprite(outfit=...)`:

| Shots | Outfit | Why |
|---|---|---|
| 1 and 2 | none | Plain Sprout first, so viewers know the host |
| 3 and 4 | `teatowel` | Broke, homemade hero |
| 5 | `vaultmask` | Copies Baron Vault to look tough; nervous eyes show through |
| 6 | `teatowel` | The cape catches the wind for the first time |
| 7 and 8 | `super` | Super Sprout: the bet paid off |
| 9 | `boxmask` | Short joke after the sign-off |

**Baron Vault** plays the debt. He keeps his safe head and crown. In this video he is green and silver (`look='green'` in `villain.py`). His line is "Your debt is due!", not "I am doom!".

**Never show:** Marvel characters or near-copies of their costumes, Marvel or Avengers logos, the film's title lettering, poster layouts, clips or music.

---

## VO (plain): read this when you record

This movie is breaking records. But thirty years ago, the company behind it was bankrupt. In 1996, Marvel was drowning in about seven hundred million dollars of debt. Your debt is due! In the nineties, Marvel let other studios make movies with its biggest heroes. The X-Men went to Fox. Spider-Man went to Sony. Those movies were huge hits, but Marvel wasn't in control. So Marvel made a scary bet. It borrowed up to five hundred twenty-five million dollars to make its own movies, and put the film rights to ten characters on the line. Its first movie? Iron Man. It made over five hundred eighty million dollars. One year later, Disney agreed to buy Marvel for four billion. From broke to billions. The lesson? When you own something great, don't give it away cheap. Follow for more money stuff, made simple. Your debt is due!

## VO (TTS): same lines with tone tags

```
[excited] This movie is breaking records. [dramatic] But thirty years ago, the company behind it was bankrupt.

[serious] In 1996, Marvel was drowning in about seven hundred million dollars of debt. [villain, booming] Your debt is due!

[storytelling] In the nineties, Marvel let other studios make movies with its biggest heroes. [wistful] The X-Men went to Fox. Spider-Man went to Sony. [annoyed] Those movies were huge hits, but Marvel wasn't in control.

[tense] So Marvel made a scary bet. It borrowed up to five hundred twenty-five million dollars to make its own movies, [nervous] and put the film rights to ten characters on the line.

[curious] Its first movie? [short pause] [proud] Iron Man. [amazed] It made over five hundred eighty million dollars.

[building] One year later, Disney agreed to buy Marvel for four billion. [triumphant] From broke to billions.

[warm] The lesson? When you own something great, don't give it away cheap. [friendly] Follow for more money stuff, made simple.

[tiny, squeaky villain] Your debt is due!
```

**Recording note:** record "Your debt is due!" in a second, deeper voice if you can. The first one belongs to Baron Vault. The last one is Sprout's: high, squeaky and trying hard to be scary. Leave a one-second pause before it.

---

## SHOT LIST (timed to the paced VO)

Nine shots, about 8 s each. One idea per shot. During every **breath** the picture holds: no new text, props or facts, only idle life (blinking, dust, a swinging sign).

| # | Time | VO | What happens | Breath | Sprout |
|---|---|---|---|---|---|
| 1 | 0.0-7.8 | "This movie is breaking records..." to "bankrupt" | One slow pan along a night street: a bright cinema with a queue and a `SOLD OUT` sign and our own Doomsday poster (plain pixel title, green doomsday clock, dark city), then a dark comic shop next door. The sign swings to `CLOSED`, dated `1996` | 1.5 s on the dark shop | waves from the queue, then `sad` |
| 2 | 7.8-17.0 | "In 1996..." to Baron's "Your debt is due!" | Same street. A bill unrolls to the ground, `$700M`. Baron Vault rises behind the roofs | 0.9 s on the number, 1.8 s on Baron glaring | `shock`, tiny |
| 3 | 17.0-25.7 | "In the nineties..." to "Sony" | Inside the shop. Three sealed boxes with plain labels: `X-MEN`, `SPIDER-MAN`, `IRON MAN`. The first two slide away, one per line, as a `FILM RIGHTS` contract is signed | 1.2 s on the boxes, 1.1 s on the gap they leave | `sad`, `teatowel` |
| 4 | 25.7-30.7 | "Those movies were huge hits..." | Coins pour into someone else's truck. One rolls to Sprout | 1.5 s on the single coin | `think`, `teatowel` |
| 5 | 30.7-42.7 | "So Marvel made a scary bet..." to "on the line" | Poker table against Baron Vault. `$525M` lands, then Sprout slowly pushes ten `FILM RIGHTS` contracts forward | 1.0 s after "bet", 2.0 s of staring | `shock`, `vaultmask` |
| 6 | 42.7-50.5 | "Its first movie? Iron Man..." | The last box glows, then opens: only golden light. Cinema sign `IRON MAN 2008` in plain text. Counter rolls to `$580M+` | 1.1 s before the name, 1.0 s after, 1.7 s on the number | `cheer`, `teatowel` |
| 7 | 50.5-58.9 | "One year later..." to "billions" | Baron Vault's door springs open and gold floods out with Sprout on top. `DISNEY` and `MARVEL` name boards (plain lettering, no logos), then `$4 BILLION` | 1.2 s on the number, 1.7 s of calm | `money`, `super` |
| 8 | 58.9-66.9 | "The lesson?..." to "made simple" | Quiet, warm shop. Sprout hugs the last box. FOLLOW! bubble on "Follow" | 1.4 s after the lesson | `happy` then `wave`, `super` |
| 9 | 66.9-70.8 | squeaky "Your debt is due!" | Sprout stomps in wearing the box, bumps into Baron's leg, lifts it and waves | 2.0 s ending | `boxmask`, then plain `wave` |

The signature in shot 3 is ink on paper, not a screen overlay.

---

## FACT CHECK (2026-12-19)

| Claim | Status |
|---|---|
| Bankruptcy in December 1996, about $700M of debt | Supported (Den of Geek) |
| X-Men went to Fox | Supported: 1993-94, **before** the bankruptcy |
| Spider-Man went to Sony | Supported, but sources say 1998 or 1999, so the VO only says "in the nineties" |
| Up to $525M loan, film rights to ten characters as security | Supported (Marvel deal coverage). Iron Man was **not** funded by this loan, so never say the loan paid for it |
| Iron Man made over $580M | Supported: about $585M worldwide (Box Office Mojo) |
| Disney announced the $4B deal on 31 August 2009 | Supported |
| "Breaking records" | Previews record reported at $75M. The opening weekend wasn't final when this was written |
| "Marvel wasn't in control" | Simplified but fair: the studios held the film rights. Don't say Marvel earned almost nothing, because Spider-Man 2 reportedly brought it over $100M in royalties |

## BUILD STEPS

1. Recheck the opening-weekend result, then record the VO.
2. Transcribe it and set the scene times.
3. Build the scenes. Reuse Baron Vault (`src/villain.py`) and his rooftop. New props: comic shop, labelled boxes, contracts, cinema sign, poker table.
4. Give it its own chiptune theme.
5. Review in the live preview. No full render until you ask for the final one.
