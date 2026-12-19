"""Every timing in the 'most traders quit' Short, in seconds, taken from the VO word timestamps
(src/traders_words.json, VO = voice-over/vo-most-traders-quit.mp3). The VO ends at 42.7 s; the last 2 s
are a silent sign-off."""

DURATION = 44.7

SCENES = [  # (start, scene name); 'loss', 'shop' and 'needle' are extreme close-up inserts
    (0.00, 'hook'), (1.80, 'loss'), (2.90, 'hook'), (4.75, 'desk'), (7.50, 'shop'), (9.55, 'desk'),
    (11.80, 'lazy'), (20.25, 'casino'), (24.75, 'index'), (30.55, 'work'), (36.50, 'haystack'),
    (39.20, 'needle'), (40.40, 'haystack'), (42.70, 'cta'),
]
INSERT_CUTS = [1.80, 2.90, 7.50, 9.55, 39.20, 40.40]                   # hard cuts into and out of the inserts
CUTS = [s for s, _ in SCENES[1:] if s not in INSERT_CUTS]          # block-wipe transitions between beats

STEPS = []                                        # no step badge in this Short
MONEY = []                                        # no HUD counter: the numbers live in the scenes

SHAKES = [  # (time, amplitude px, duration)
    (9.70, 1, 0.25), (10.35, 1, 0.25), (10.72, 2, 0.35), (23.70, 2, 0.35), (41.15, 2, 0.3),
]

DARK = (4.75, 11.80)               # minor-key music bed while Sprout day-trades

SFX = [  # (time, sound, volume)
    (0.10, 'pop', 0.5), (0.45, 'chime', 0.4), (1.90, 'thud', 0.4), (2.95, 'whoosh', 0.3), (3.40, 'whoosh', 0.3),
    (3.60, 'tick', 0.5), (3.92, 'tick', 0.5),
    (5.20, 'zap', 0.25), (6.40, 'rattle', 0.35),
    (8.04, 'tick', 0.8), (8.07, 'cash', 0.35), (8.45, 'tick', 0.8), (8.48, 'cash', 0.35), (8.85, 'tick', 0.8),
    (8.88, 'cash', 0.35), *[(1.95 + k * 0.08, 'tick', 0.35) for k in range(10)], (2.42, 'thud', 0.5),
    (14.45, 'pop', 0.3), (22.74, 'bell', 0.35), (29.12, 'chime', 0.5), (35.40, 'whoosh', 0.25), (39.62, 'chime', 0.4),
    (9.70, 'tick', 0.6), (10.05, 'tick', 0.6), (10.35, 'tick', 0.6), (10.72, 'bell', 0.5),
    (12.60, 'chime', 0.4), (14.50, 'pop', 0.5), (15.05, 'cash', 0.5), (16.10, 'whoosh', 0.35),
    (16.50, 'pop', 0.4), (18.10, 'chime', 0.5), (19.30, 'cash', 0.5),
    (21.15, 'pop', 0.4), (22.20, 'clank', 0.4), (22.75, 'zap', 0.45), (23.70, 'whoosh', 0.5), (23.80, 'thud', 0.5),
    (25.10, 'pop', 0.4), (26.40, 'chime', 0.4),
    *[(26.60 + k * 0.22, 'pop', 0.3) for k in range(14)], (29.70, 'cash', 0.6),
    (30.70, 'pop', 0.5), (31.24, 'pop', 0.5), (32.04, 'pop', 0.5), (32.70, 'pop', 0.5),
    (33.50, 'whoosh', 0.3), (34.10, 'whoosh', 0.3),
    (35.00, 'cash', 0.4), (35.40, 'cash', 0.4), (35.80, 'cash', 0.4),
    (37.40, 'crumple', 0.4), (38.20, 'crumple', 0.4), (39.00, 'crumple', 0.4), (39.40, 'tick', 0.5),
    (40.75, 'pop', 0.4), (41.15, 'thud', 0.5), (41.20, 'chime', 0.6), (42.80, 'pop', 0.4), (43.10, 'chime', 0.4),
] + [(c - 0.12, 'whoosh', 0.35) for c in CUTS] + [(c, 'whoosh', 0.2) for c in INSERT_CUTS]


def money_at(t):
    return 0, 0


def step_at(t):
    return None, 0
