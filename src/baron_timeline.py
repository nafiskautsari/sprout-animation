"""Every timing in the Baron Vault clip, in seconds, measured from the loudness of voice-over/vo-baron-vault.mp3.
The VO ends at 2.6 s; the rest is the aftermath beat."""

DURATION = 4.4

SCENES = [  # (start, scene name)
    (0.00, 'ignite'),    # close-up in the dark: the eyes light up on "I"
    (0.72, 'rise'),      # wide: the Baron over the city, the chart climbing happily behind him
    (1.80, 'doom'),      # fists up, the chart crashes into the street, the city lights go out
]
STEPS = []
MONEY = []

IGNITE = 0.17
AM = 0.72
DOOM = 1.80
CRASH = 2.10                       # the chart line hits the street
LIGHTS = (2.15, 2.75)              # windows go dark, left to right
FISTS_DOWN = 3.05
GULP = 3.40                        # Sprout blinks at the viewer

MOUTH = [  # (from, mouth)
    (0.00, 'shut'), (0.17, 'half'), (0.27, 'open'), (0.37, 'wide'), (0.57, 'open'), (0.68, 'half'),   # I
    (0.73, 'open'), (0.80, 'wide'), (1.10, 'open'), (1.27, 'half'), (1.35, 'shut'),                   # AM
    (1.79, 'half'), (1.84, 'oo'), (2.18, 'half'), (2.26, 'shut'),                                     # DOOM
]

SHAKES = [(IGNITE, 1, 0.2), (DOOM, 2, 0.3), (CRASH, 4, 0.55)]      # (time, amplitude px, duration)

MUSIC = 'menace'
SFX = [  # (time, sound, volume)
    (IGNITE - 0.05, 'zap', 0.30), (AM - 0.1, 'whoosh', 0.35), (AM + 0.02, 'clank', 0.3),
    *[(0.85 + k * 0.14, 'tick', 0.22) for k in range(5)],            # the chart ticking up
    (DOOM - 0.12, 'whoosh', 0.35), (DOOM, 'thud', 0.5),
    (CRASH, 'boom', 0.55), (CRASH + 0.04, 'rumble', 0.45),
    *[(LIGHTS[0] + k * 0.1, 'clank', 0.16) for k in range(6)],
    (FISTS_DOWN + 0.12, 'clank', 0.25), (GULP, 'pop', 0.35),
]


def money_at(t):
    return 0, 0


def step_at(t):
    return None, 0
