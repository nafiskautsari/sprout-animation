"""Every timing in the video, in seconds, taken from the VO word timestamps (src/words.json)."""

DURATION = 67.0

SCENES = [  # (start, scene name)
    (0.00, 'hook'), (8.40, 'step1'), (15.45, 'step2'), (24.85, 'step3'), (34.00, 'step4'),
    (44.00, 'step5'), (51.80, 'step6'), (58.45, 'result'), (62.55, 'cta'),
]
CUTS = [s for s, _ in SCENES[1:]] + [12.30, 27.75, 47.95]   # block-wipe transitions

STEPS = [(8.40, 15.45, 1), (15.45, 24.85, 2), (24.85, 34.00, 3), (34.00, 44.00, 4),
         (44.00, 51.80, 5), (51.80, 58.45, 6)]

# Money counter: (start, end, from, to); the value holds between segments.
MONEY_START = 20
MONEY = [
    (2.42, 2.50, 20, 100000), (3.55, 3.62, 100000, 20),        # hook flash
    (10.60, 11.30, 20, 0),                                      # buy every lemon
    (19.80, 24.50, 0, 2000),                                    # heatwave sales
    (26.30, 26.80, 2000, 0),                                    # buy the truck
    (30.30, 33.70, 0, 10000),                                   # marathon
    (35.20, 35.80, 10000, 0),                                   # giant cup
    (42.30, 43.70, 0, 30000),                                   # brand deal
    (44.40, 45.40, 30000, 0),                                   # rocket parts
    (56.30, 58.10, 0, 100000),                                  # billionaire
    (63.20, 63.60, 100000, 20),                                 # your turn
]

# "SIMPLE ✓" stamps: (time, x, y, rotation, scale). Removed: the stamp overlays hid the art.
STAMPS = []

SHAKES = [  # (time, amplitude px, duration)
    (8.50, 3, 0.25), (19.00, 2, 0.3), (26.85, 2, 0.25),
    (39.60, 3, 0.35), (47.25, 2, 0.8), (48.35, 2, 0.25), (48.70, 3, 0.3),
    (52.70, 3, 0.3), (55.40, 3, 0.3), (59.74, 4, 0.45),
]

SFX = [  # (time, sound, volume)
    (0.90, 'pop', 0.5), (2.42, 'cash', 0.6), (5.10, 'pop', 0.4),
    (8.50, 'stamp', 0.6), (9.40, 'rattle', 0.35), (12.48, 'pop', 0.5), (12.86, 'pop', 0.5), (13.58, 'pop', 0.6),
    (19.00, 'pop', 0.6), (20.44, 'pop', 0.4), (24.50, 'cash', 0.6),
    (26.20, 'rumble', 0.35), (26.85, 'honk', 0.45), (29.90, 'rumble', 0.5), (33.70, 'cash', 0.6),
    (35.35, 'rumble', 0.45), (39.60, 'zap', 0.6), (40.45, 'pop', 0.5), (40.65, 'pop', 0.5), (40.85, 'pop', 0.5),
    (41.45, 'whoosh', 0.5), (43.70, 'cash', 0.6),
    (45.42, 'clank', 0.5), (45.57, 'clank', 0.5), (45.72, 'clank', 0.5), (45.87, 'clank', 0.5), (46.00, 'clank', 0.5),
    (47.20, 'launch', 0.6), (48.35, 'thud', 0.6), (48.70, 'thud', 0.7), (49.90, 'pop', 0.3),
    (52.00, 'launch', 0.4), (52.70, 'thud', 0.6), (54.30, 'pop', 0.5), (55.40, 'cash', 0.5), (58.10, 'cash', 0.7),
    (59.74, 'cash', 0.7), (59.80, 'boom', 0.5), (60.25, 'boom', 0.5), (60.70, 'boom', 0.5), (61.30, 'boom', 0.5),
    (63.10, 'whoosh', 0.5),
] + [(s[0], 'stamp', 0.8) for s in STAMPS] + [(c - 0.12, 'whoosh', 0.35) for c in CUTS]


def money_at(t):
    """Returns (value, trend) where trend is +1 rising, -1 falling, 0 holding."""
    v = MONEY_START
    for a, b, f, to in MONEY:
        if t >= b:
            v = to
        elif t >= a:
            p = (t - a) / (b - a)
            return int(f + (to - f) * p), (1 if to > f else -1)
        else:
            break
    return v, 0


def step_at(t):
    for a, b, n in STEPS:
        if a <= t < b:
            return n, t - a
    return None, 0
