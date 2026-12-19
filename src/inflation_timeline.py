"""Every timing in the inflation Short ("How do you turn 10 coins into 20?"), in seconds, taken from the VO word
timestamps (src/inflation_words.json, VO = voice-over/vo-inflation.mp3). The VO ends at 58.8 s; the last 1.2 s
are a silent sign-off."""

DURATION = 60.0

SCENES = [  # (start, scene name); 'ask' is a close-up insert on Sprout asking the naive question
    (0.00, 'hook'), (5.35, 'rome'), (11.66, 'mint'), (19.95, 'ask'), (23.15, 'bakery'), (32.40, 'today'),
    (39.75, 'snack'), (44.15, 'years'), (48.65, 'mattress'), (52.45, 'cta'),
]
INSERT_CUTS = [19.95]                              # hard cut into the close-up
CUTS = [s for s, _ in SCENES[1:] if s not in INSERT_CUTS]          # block-wipe transitions between beats

STEPS = []                                        # no step badge in this Short
MONEY = []                                        # no HUD in this Short: the prices live in the scenes

# hook: the coin stack
STACK_10 = 0.86                                   # "ten": ten coins pop in one by one
STACK_20 = 2.14                                   # "twenty": the stack doubles
# rome
CUTAWAY = 8.84                                    # "the gold inside it": the big coin opens
PAY = 10.24                                       # "one coin": Sprout pays
LOAF = 11.06                                      # "one loaf": the baker hands over the bread
# mint
SHAVE = (13.66, 15.62)                            # "shaved a little gold off every coin": the shears snip
MELT = 15.98                                      # "melted the shavings"
NEW_COINS = (17.06, 18.12)                        # "made brand new coins"
TWICE = 18.56                                     # "Twice the coins!"
# bakery
SAME = (24.34, 25.16, 26.04)                      # "Same gold, same bread, but twice the coins": three plates light up
SIGN_FLIP = 28.22                                 # "two coins": the baker flips the price sign
INFLATION = 30.80                                 # "That's inflation."
# today
CREATED = 34.76                                   # "New money just gets created": bills puff out behind the shop
PRICES_UP = 38.82                                 # "prices go up"
# snack
SHRINK = (41.84, 42.14, 42.44)                    # "shrink the snack": three steps down
SNEAKY = 43.40
# years
FLIP = (46.14, 48.34)                             # the calendar flips 2026 -> 2050
DOUBLE = 46.36                                    # "double"
# mattress
MELTS = 49.88                                     # "melts"
# cta
PLANT = 53.92                                     # "save": Sprout plants a coin
GROW = (54.78, 56.14)                             # "Help it grow faster than prices": the tree outgrows the price line
FOLLOW = 56.68

SHAKES = [  # (time, amplitude px, duration)
    (STACK_20, 1, 0.25), (TWICE, 1, 0.25), (SIGN_FLIP, 2, 0.3), (INFLATION, 1, 0.3), (PRICES_UP, 1, 0.25),
]

DARK = (19.95, 23.15)              # minor-key bed while Sprout realises its coins are worth less

SFX = [  # (time, sound, volume)
    *[(STACK_10 + k * 0.1, 'tick', 0.35) for k in range(10)], (STACK_20, 'chime', 0.5), (STACK_20 + 0.05, 'cash', 0.35),
    (5.50, 'bell', 0.25), (CUTAWAY, 'pop', 0.45), (CUTAWAY + 0.1, 'chime', 0.4), (PAY, 'cash', 0.45), (LOAF, 'pop', 0.4),
    *[(SHAVE[0] + k * 0.39, 'clank', 0.4) for k in range(5)], (MELT, 'rumble', 0.25),
    *[(NEW_COINS[0] + k * 0.18, 'pop', 0.35) for k in range(5)], (TWICE, 'cash', 0.5),
    (20.40, 'thud', 0.3), (22.38, 'tick', 0.4),
    *[(s, 'pop', 0.4) for s in SAME], (SIGN_FLIP, 'clank', 0.5), (SIGN_FLIP + 0.08, 'cash', 0.4), (INFLATION, 'bell', 0.35),
    (CREATED, 'whoosh', 0.35), *[(CREATED + 0.3 + k * 0.25, 'crumple', 0.25) for k in range(5)],
    *[(PRICES_UP + k * 0.12, 'tick', 0.5) for k in range(4)],
    *[(s, 'pop', 0.45) for s in SHRINK], (SNEAKY, 'chime', 0.35),
    *[(FLIP[0] + k * 0.25, 'tick', 0.35) for k in range(9)], (DOUBLE, 'cash', 0.4),
    (MELTS, 'whoosh', 0.3), (50.10, 'crumple', 0.25),
    (PLANT, 'pop', 0.4), (GROW[0], 'chime', 0.4), (GROW[1], 'chime', 0.5), (FOLLOW, 'pop', 0.4), (FOLLOW + 0.3, 'chime', 0.4),
] + [(c - 0.12, 'whoosh', 0.35) for c in CUTS] + [(c, 'whoosh', 0.2) for c in INSERT_CUTS]


def money_at(t):
    return 0, 0


def step_at(t):
    return None, 0
