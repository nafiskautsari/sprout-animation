"""Every timing in "Marvel Went Broke Before Doomsday", in seconds, taken from the word timestamps of the slower VO
(voice-over/vo-marvel-broke-paced.mp3, src/marvel_words.json). Story and shot list: scripts/marvel_broke/SCRIPT.md.

Pacing rule for this video (STYLE_GUIDE 3b): one idea per shot, and nothing new appears during a QUIET window."""

DURATION = 70.8

SCENES = [  # (start, scene name)
    (0.00, 'street'),    # pan: packed cinema -> dark comic shop, 1996
    (7.80, 'debt'),      # the bill unrolls, Baron Vault rises behind the roof
    (17.00, 'boxes'),    # inside the shop: two of the three boxes leave
    (25.70, 'truck'),    # coins pour into someone else's truck
    (30.70, 'bet'),      # poker table against Baron Vault
    (42.70, 'ironman'),  # the last box opens
    (50.50, 'billions'), # the vault bursts, gold flood
    (58.90, 'lesson'),   # warm shop, follow
    (66.90, 'joke'),     # cardboard mask
]
WIPES = [17.00, 25.70, 30.70, 42.70, 50.50, 58.90, 66.90]
CUTS = WIPES
STEPS = []
MONEY = []

# street
WALK = (2.75, 5.25)                                # Sprout and the camera go back 30 years
LIGHTS_OFF = 5.72                                  # "bankrupt"
CLOSED = 6.05
# debt
UNROLL = (9.95, 10.75)                             # "drowning"
N700 = 10.80
RISE = (13.20, 13.90)
BARON_SAYS = (13.90, 15.30)                        # his line: Sprout's mouth stays shut
# boxes
HEROES = 20.16                                     # "biggest heroes"
FOX = (22.14, 22.90, 22.95)                        # contract drops, is signed, box starts to leave
SONY = (23.70, 24.20, 24.22)
# truck
HITS = 26.64
LEAVE = 28.10                                      # "wasn't in control": the truck drives off
COIN_STOP = 29.60
# bet
BET = 32.12
LOAN = 35.00                                       # "$525 million"
RIGHTS = (38.80, 40.50)                            # the contracts are pushed forward
# ironman
GLOW = 42.95
OPEN = 44.74
ROLL = (46.96, 48.12)
# billions
DISNEY, MARVEL = 51.88, 52.74                      # name boards drop as each is spoken
BURST = 52.40
FOUR = 53.28
RICH = 56.74
# lesson
LESSON = 59.18
CHEAP = 62.02
FOLLOW = 64.04
# joke
STOMP = (66.95, 67.95)
BUMP = 68.45
REVEAL = 69.15

SHAKES = [(RISE[0] + 0.35, 2, 0.4), (BURST, 3, 0.5), (OPEN, 1, 0.3), (BUMP, 1, 0.2)]

MUSIC = 'comic'                                    # this Short's own theme (audio.THEMES)
DARK = (5.72, 42.70)                               # minor key from the bankruptcy until Iron Man
QUIET = [  # breaths: the music drops back and nothing new appears on screen
    (2.35, 3.10), (6.25, 8.00), (12.95, 13.90), (15.25, 17.10), (20.90, 22.10), (24.70, 25.90), (29.15, 30.95),
    (32.95, 34.20), (40.95, 42.90), (43.65, 44.70), (45.20, 46.45), (48.65, 50.70), (54.20, 55.45),
    (57.30, 59.15), (62.35, 64.00), (65.90, 67.20),
]

SFX = [  # (time, sound, volume) - sparse on purpose
    (0.25, 'pop', 0.25),
    *[(WALK[0] + 0.1 + k * 0.4, 'step', 0.18) for k in range(6)],
    (LIGHTS_OFF, 'clank', 0.4), (CLOSED, 'tick', 0.4), (CLOSED + 0.4, 'tick', 0.2),
    (UNROLL[0], 'flutter', 0.35), (N700, 'thud', 0.4),
    (RISE[0], 'rumble', 0.4), (BARON_SAYS[0], 'thud', 0.35),
    (HEROES, 'chime', 0.3),
    (FOX[0], 'flutter', 0.3), (FOX[1] - 0.25, 'crumple', 0.12), (FOX[2], 'whoosh', 0.25),
    (SONY[0], 'flutter', 0.3), (SONY[1] - 0.25, 'crumple', 0.12), (SONY[2], 'whoosh', 0.25),
    *[(26.0 + k * 0.17, 'tick', 0.16) for k in range(12)], (HITS, 'cash', 0.35),
    (LEAVE, 'chug', 0.35), (LEAVE + 0.25, 'chug', 0.35), (LEAVE + 0.5, 'chug', 0.3), (LEAVE + 0.45, 'tick', 0.4), (COIN_STOP, 'tick', 0.3),
    (BET, 'thud', 0.3), (LOAN, 'thud', 0.4), (LOAN + 0.05, 'cash', 0.3), (RIGHTS[0], 'flutter', 0.25), (RIGHTS[1], 'thud', 0.25),
    (GLOW + 0.1, 'rattle', 0.12), (OPEN, 'pop', 0.4), (OPEN + 0.05, 'chime', 0.5),
    *[(ROLL[0] + k * 0.12, 'tick', 0.3) for k in range(10)], (ROLL[1], 'cash', 0.45),
    (BURST, 'boom', 0.45), (BURST + 0.15, 'rattle', 0.15), (FOUR, 'cash', 0.45), (RICH, 'chime', 0.35),
    (FOLLOW, 'pop', 0.4), (FOLLOW + 0.2, 'chime', 0.35),
    *[(STOMP[0] + 0.15 + k * 0.22, 'step', 0.3) for k in range(4)], (BUMP, 'thud', 0.35), (REVEAL, 'pop', 0.4), (REVEAL + 0.2, 'chime', 0.3),
] + [(c - 0.12, 'whoosh', 0.25) for c in WIPES]


def money_at(t):
    return 0, 0


def step_at(t):
    return None, 0
