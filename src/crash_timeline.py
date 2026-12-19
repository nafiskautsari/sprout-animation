"""Every timing in the 2008-crash cookie Short, in seconds, taken from the VO word timestamps
(src/crash2008_words.json, VO = vo-crash-2008.mp3)."""

DURATION = 69.0

SCENES = [  # (start, scene name)
    (0.00, 'hook'), (5.60, 'note'), (12.20, 'borrowers'), (17.20, 'lunchbox'), (26.60, 'star'),
    (33.20, 'borrow'), (38.85, 'payback'), (43.60, 'spill'), (46.45, 'topple'), (50.50, 'freeze'),
    (54.85, 'reveal'), (61.70, 'y2008'), (63.35, 'cta'),
]
CUTS = [s for s, _ in SCENES[1:]]                 # block-wipe transitions

STEPS = [(5.60, 12.20, 1), (12.20, 17.20, 2), (17.20, 26.60, 3), (26.60, 33.20, 4),
         (33.20, 38.85, 5), (38.85, 50.50, 6), (50.50, 54.85, 7)]

# Cookie counter in the HUD: (start, end, from, to); the value holds between segments.
MONEY = [
    (6.45, 6.75, 0, 1),            # Max lends a cookie
    (13.50, 15.60, 1, 12),         # ...to kids who never have any
    (24.40, 26.30, 12, 40),        # lunchboxes sold for real cookies
    (34.30, 35.20, 40, 60),        # everyone wants lunchboxes
    (36.20, 38.50, 60, 150),       # borrowing cookies to buy more
    (42.30, 49.90, 150, 0),        # nobody can pay: the jar drains
    (65.95, 66.30, 0, 1),          # a loan that gets paid back
]
FROZEN = (51.00, 54.85)            # the HUD frosts over while nobody lends

SHAKES = [  # (time, amplitude px, duration)
    (39.15, 2, 0.45), (46.90, 3, 0.4), (47.25, 2, 0.3), (47.55, 2, 0.3), (62.40, 3, 0.35),
]

DARK = (38.85, 55.0)               # minor-key music bed for the crash and the freeze

SFX = [  # (time, sound, volume)
    (0.30, 'pop', 0.4), (2.30, 'zap', 0.35), (3.45, 'whoosh', 0.55), (3.95, 'whoosh', 0.4), (4.95, 'chime', 0.6),
    (6.20, 'pop', 0.5), (8.55, 'tick', 0.5), (8.70, 'tick', 0.5), (8.85, 'tick', 0.5), (9.58, 'pop', 0.6),
    (10.80, 'pop', 0.4),
    (12.60, 'pop', 0.3), (13.55, 'pop', 0.5), (14.20, 'pop', 0.5), (14.85, 'pop', 0.5), (16.15, 'tick', 0.4),
    (18.30, 'whoosh', 0.3),
    (20.45, 'pop', 0.35), (20.75, 'pop', 0.35), (21.05, 'pop', 0.35), (21.35, 'pop', 0.35), (21.65, 'pop', 0.35),
    (21.95, 'pop', 0.35), (22.25, 'pop', 0.35), (22.55, 'pop', 0.35), (23.60, 'clank', 0.5), (23.72, 'clank', 0.5),
    (23.84, 'clank', 0.5), (24.40, 'whoosh', 0.45),
    (28.20, 'whoosh', 0.25), (29.75, 'pop', 0.6), (29.95, 'pop', 0.6), (30.15, 'pop', 0.6), (30.40, 'chime', 0.5),
    (30.85, 'cash', 0.5), (32.10, 'tick', 0.4),
    (34.40, 'clank', 0.4), (36.25, 'pop', 0.35), (36.60, 'pop', 0.35), (36.95, 'pop', 0.35), (37.30, 'pop', 0.35),
    (37.65, 'pop', 0.35), (38.00, 'pop', 0.35), (36.70, 'clank', 0.35), (37.40, 'clank', 0.35), (38.10, 'clank', 0.35),
    (39.15, 'bell', 0.7), (41.90, 'thud', 0.3),
    (44.70, 'pop', 0.5), (44.85, 'crumple', 0.6), (45.30, 'crumple', 0.5), (45.70, 'crumple', 0.5),
    (46.90, 'boom', 0.45), (46.95, 'thud', 0.7), (47.25, 'thud', 0.6), (47.55, 'thud', 0.6), (48.30, 'tick', 0.4),
    (49.45, 'tick', 0.4),
    (51.00, 'freeze', 0.5), (53.60, 'freeze', 0.35),
    (55.70, 'pop', 0.4), (56.40, 'chime', 0.5), (57.25, 'pop', 0.4), (58.00, 'chime', 0.5), (58.90, 'pop', 0.4),
    (60.30, 'chime', 0.5),
    (62.36, 'boom', 0.5), (62.40, 'cash', 0.5),
    (64.30, 'pop', 0.5), (65.95, 'cash', 0.6), (66.85, 'chime', 0.5),
] + [(c - 0.12, 'whoosh', 0.35) for c in CUTS]


def money_at(t):
    """Cookie count: returns (value, trend) where trend is +1 rising, -1 falling, 0 holding."""
    v = 0
    for a, b, f, to in MONEY:
        if t >= b:
            v = to
        elif t >= a:
            p = (t - a) / (b - a)
            return int(round(f + (to - f) * p)), (1 if to > f else -1)
        else:
            break
    return v, 0


def step_at(t):
    for a, b, n in STEPS:
        if a <= t < b:
            return n, t - a
    return None, 0
