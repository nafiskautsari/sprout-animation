"""Every timing in the paper-money Short ("Paper money makes no sense!"), in seconds, taken from the VO word
timestamps (src/paper_money_words.json, VO = voice-over/vo-paper money makes no sense.mp3). The VO ends at 55.4 s;
the last 1.6 s are a silent sign-off.

Shots deliberately vary: Sprout close-ups, prop macros with no Sprout, wide story shots and a cross-section tilt."""

DURATION = 57.0

SCENES = [  # (start, scene name)
    (0.00, 'rant'),      # Sprout close-up: "Paper money makes no sense!"
    (2.50, 'macro'),     # extreme close-up on a $100 bill, no Sprout
    (5.85, 'scale'),     # wide: Sprout vs. the bill on a balance scale
    (9.20, 'oldtown'),   # wide old town, people carrying gold, no Sprout
    (11.80, 'likeme'),   # Sprout close-up: "Like me."
    (12.60, 'heavy'),    # side shot: a man staggers under a gold sack to the goldsmith
    (15.30, 'counter'),  # over-the-counter close-up: gold in, paper receipt out
    (17.00, 'trade'),    # market: the receipt hops hand to hand, Sprout pops in on "That's paper money!"
    (20.55, 'vault'),    # cross-section: camera tilts from the bill down the gold line into the vault
    (23.75, 'calendar'), # close-up: the calendar reads 1971
    (25.70, 'snip'),     # cross-section again: the line is cut, the vault door slams
    (27.50, 'window'),   # close-up: the gold window shutter slams shut
    (29.70, 'ask'),      # Sprout close-up: "So what backs it now?"
    (31.20, 'trust'),    # a bill held up by a crowd of hands
    (36.30, 'press'),    # macro: the money press spits out bills
    (39.30, 'price'),    # gold bar, price tag $35 -> $3,900+, Sprout reacts
    (45.80, 'compare'),  # split: the gold stays, the paper wilts
    (48.30, 'cta'),      # sunny hill sign-off
]
WIPES = [5.85, 9.20, 20.55, 31.20, 39.30, 48.30]     # block-wipe transitions between locations
CUTS = WIPES                                          # (name used by the shared overlay code)
HARD_CUTS = [s for s, _ in SCENES[1:] if s not in WIPES]

STEPS = []
MONEY = []

# rant
WAVE_END = 0.55                                    # Sprout waves on frame 1, then rants
# macro
PAPER = 2.60                                       # "It's paper": the bill crinkles
COST = 4.76                                        # "few cents": the print-cost tag pops
# scale
BILL_LAND = 6.50                                   # the bill flutters onto its pan
THIS = 6.64                                        # "this"
CART = 7.22                                        # "buy more": a full cart rolls in on the bill's side
APPLE = 7.98                                       # "real gold?": Sprout's side gets one apple
# oldtown
GOLD_WAS = 11.06                                   # "money was gold"
# likeme
LIKE_ME = 11.86
# heavy
HEAVY = 13.28                                      # "heavy": knees buckle
GOLDSMITH = 14.94                                  # "goldsmith": the shop sign lights
# counter
RECEIPT = (15.82, 16.48)                           # "got a paper receipt": it slides out
# trade
TRADES = (17.80, 18.32, 18.70)                     # the receipt hops to the next person each time
PAPER_MONEY = 19.38                                # "That's paper money!"
# vault
REAL_GOLD = 21.86                                  # camera has followed the line down to the vault
VAULT_IN = 23.10                                   # "vault"
# calendar
YEAR_1971 = 24.54                                  # "1971": Aug 15 gets circled on the calendar
# snip
SNIP = 26.60                                       # "cut"
SLAM = 27.02                                       # "cord": the vault door slams
# window
SHUTTER = 28.84                                    # "swapped": the shutter slams down
# ask
BACKS = 30.42
# trust
TRUST = 31.30
EVERYONE = 33.48                                   # more hands join
TAXES = 35.28                                      # the tax envelope drops in
# press
UNTIL = 37.52                                      # the press speeds up
PRINTED = 38.56                                    # flood
# price
P1971 = 39.54
P35 = 42.02                                        # "thirty-five dollars"
TODAY = 43.16
COUNT = (43.86, 45.40)                             # the tag counts up
# compare
GOLD_SAME = 46.00
PAPER_DID = 47.38
# cta
NOBODY = 50.78
CTA_GOLD = 51.82
CTA_BTC = 52.62
FOLLOW = 53.50
SIGN_OFF = 54.70

SHAKES = [  # (time, amplitude px, duration)
    (0.62, 1, 0.25), (BILL_LAND + 0.2, 1, 0.2), (HEAVY, 1, 0.3), (SLAM, 3, 0.4), (SHUTTER, 2, 0.3),
    (PRINTED, 1, 0.5), (COUNT[1], 2, 0.3),
]

MUSIC = 'swing'                    # this Short's own chiptune theme (audio.THEMES)
DARK = (25.70, 29.70)              # minor-key bed from the cut to the closed window

SFX = [  # (time, sound, volume)
    # rant + macro
    (0.30, 'flutter', 0.25), (0.62, 'thud', 0.3), (PAPER, 'crumple', 0.45), (COST, 'pop', 0.45), (COST + 0.05, 'tick', 0.35),
    # scale: the bill flutters down, the pan clanks; the cart rolls in; the apple pops
    (BILL_LAND - 0.5, 'flutter', 0.25), (BILL_LAND, 'clank', 0.4), (CART, 'roll', 0.35), (CART + 0.45, 'cash', 0.4), (APPLE, 'pop', 0.4),
    # old town: footsteps, gold glints, Sprout's rim-tap
    *[(9.4 + k * 0.42, 'step', 0.12) for k in range(6)], (GOLD_WAS, 'chime', 0.35), (LIKE_ME, 'bell', 0.3),
    # heavy: slow footsteps, knees buckle, the coin bounces away, the shop bell
    *[(12.75 + k * 0.5, 'step', 0.3) for k in range(5)], (HEAVY, 'thud', 0.4), (HEAVY + 0.3, 'tick', 0.45), (HEAVY + 0.45, 'tick', 0.3),
    (GOLDSMITH, 'bell', 0.3),
    # counter: the sack lands and is taken, the receipt slides over
    (15.5, 'thud', 0.35), (15.52, 'clank', 0.25), (15.75, 'whoosh', 0.15), (RECEIPT[0], 'flutter', 0.3), (RECEIPT[1], 'pop', 0.35),
    # trade
    *[(s, 'pop', 0.35) for s in TRADES], (PAPER_MONEY, 'chime', 0.5), (PAPER_MONEY + 0.05, 'cash', 0.4),
    # vault: the camera tilts down the line
    (21.0, 'whoosh', 0.2), (REAL_GOLD, 'chime', 0.35), (VAULT_IN, 'clank', 0.3),
    (YEAR_1971, 'bell', 0.4), (YEAR_1971 + 0.05, 'pop', 0.35),
    # snip: shears swoop in and cut, the hatch slams
    (SNIP - 0.6, 'whoosh', 0.25), (SNIP, 'snip', 0.6), (SLAM, 'thud', 0.6), (SLAM + 0.05, 'rumble', 0.35),
    # window: the bill slides in, the shutter rolls down and slams, the sign swings
    (27.7, 'flutter', 0.25), (SHUTTER - 0.18, 'roll', 0.45), (SHUTTER, 'thud', 0.5), (SHUTTER + 0.05, 'clank', 0.4),
    (SHUTTER + 0.35, 'tick', 0.2), (SHUTTER + 0.7, 'tick', 0.15),
    # ask + trust: more people pop in, the envelope sails over
    (BACKS, 'pop', 0.35), (TRUST, 'chime', 0.45), *[(EVERYONE + k * 0.12, 'pop', 0.22) for k in range(5)],
    (TAXES - 0.5, 'flutter', 0.3), (TAXES, 'pop', 0.4),
    # press: the machine chugs, then races, bills spill out
    *[(36.4 + k * 0.5, 'chug', 0.4) for k in range(3)], *[(UNTIL + k * 0.18, 'chug', 0.45) for k in range(10)],
    *[(36.6 + k * 0.3, 'crumple', 0.2) for k in range(3)], *[(UNTIL + k * 0.12, 'crumple', 0.25) for k in range(14)],
    (PRINTED, 'rumble', 0.3),
    # price
    (P35, 'cash', 0.35), (TODAY, 'pop', 0.4), *[(COUNT[0] + k * 0.12, 'tick', 0.4) for k in range(13)],
    (COUNT[1], 'cash', 0.5), (COUNT[1] + 0.02, 'pop', 0.4),
    # compare: the gold glows, the bill shrinks in three steps
    (GOLD_SAME, 'chime', 0.4), *[(PAPER_DID + k * 0.3, 'crumple', 0.45) for k in range(3)],
    # cta
    (CTA_GOLD, 'pop', 0.4), (CTA_GOLD + 0.03, 'chime', 0.25), (CTA_BTC, 'pop', 0.4), (CTA_BTC + 0.03, 'cash', 0.3),
    (FOLLOW, 'pop', 0.4), (FOLLOW + 0.3, 'chime', 0.4),
] + [(c - 0.12, 'whoosh', 0.35) for c in WIPES] + [(c, 'whoosh', 0.18) for c in HARD_CUTS]


def money_at(t):
    return 0, 0


def step_at(t):
    return None, 0
