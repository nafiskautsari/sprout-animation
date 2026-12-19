"""Synthesised chiptune music bed + sound effects, written to build/music_sfx.wav.
The VO itself is mixed on top by ffmpeg in render.py."""
import wave

import numpy as np

import timeline as default_timeline

SR = 44100
RNG = np.random.RandomState(7)


def ts(dur):
    return np.arange(int(SR * dur)) / SR


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def square(f, dur, duty=0.5):
    return np.where((ts(dur) * f) % 1 < duty, 1.0, -1.0)


def tri(f, dur):
    return 4 * np.abs((ts(dur) * f) % 1 - 0.5) - 1


def sweep(f0, f1, dur):
    t = ts(dur)
    f = np.linspace(f0, f1, len(t))
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def noise(dur):
    return RNG.uniform(-1, 1, int(SR * dur))


def lowpass(x, k):
    return np.convolve(x, np.ones(k) / k, mode='same')


def env(x, decay, attack=0.004):
    t = np.arange(len(x)) / SR
    return x * np.minimum(1, t / attack) * np.exp(-t / decay)


def cat(*xs):
    return np.concatenate(xs)


def mix(*xs):
    out = np.zeros(max(len(x) for x in xs))
    for x in xs:
        out[:len(x)] += x
    return out


SOUNDS = {
    'pop': lambda: env(sweep(400, 1300, 0.08), 0.04),
    'cash': lambda: cat(env(square(988, 0.07, 0.25), 0.05), env(square(1319, 0.35, 0.25), 0.12)) * 0.5,
    'stamp': lambda: mix(env(sweep(90, 40, 0.35), 0.12), env(lowpass(noise(0.12), 6), 0.03) * 0.6),
    'whoosh': lambda: lowpass(noise(0.3), 10) * np.sin(np.pi * ts(0.3) / 0.3) * 1.4,
    'rattle': lambda: lowpass(noise(2.8), 3) * (np.sin(2 * np.pi * 14 * ts(2.8)) > 0.6) * 0.4,
    'rumble': lambda: env(lowpass(noise(1.4), 80), 0.6, 0.15) * 3,
    'launch': lambda: env(lowpass(noise(1.6), 50), 0.9, 0.1) * 3 + env(sweep(80, 300, 1.6), 0.8) * 0.3,
    'honk': lambda: cat(env(square(440, 0.12) + square(554, 0.12), 0.2) * 0.3, np.zeros(int(SR * 0.05)),
                        env(square(440, 0.16) + square(554, 0.16), 0.2) * 0.3),
    'zap': lambda: mix(env(noise(0.45) - lowpass(noise(0.45), 4), 0.15), env(lowpass(noise(0.6), 40), 0.3) * 2),
    'clank': lambda: mix(env(square(220, 0.08, 0.3), 0.04) * 0.5, env(noise(0.05), 0.015) * 0.5),
    'thud': lambda: env(sweep(70, 35, 0.3), 0.1) + env(lowpass(noise(0.3), 20), 0.08) * 1.5,
    'boom': lambda: env(lowpass(noise(0.8), 30), 0.25) * 2.5 + env(noise(0.8) * (RNG.rand(int(SR * 0.8)) > 0.97), 0.3) * 0.5,
    'tick': lambda: env(square(1500, 0.025, 0.25), 0.01) * 0.6,
    'bell': lambda: mix(*[env(square(f * 1.0, 1.2, 0.5) * ((ts(1.2) * 18) % 1 < 0.5), 0.35) * 0.25 for f in (1568, 1976)]),
    'chime': lambda: cat(env(tri(1047, 0.12), 0.08), env(tri(1319, 0.12), 0.08), env(tri(1568, 0.4), 0.2)) * 0.6,
    'freeze': lambda: mix(*[env(tri(f, 1.0), 0.5) * 0.25 for f in (2093, 2637, 3136)]) * (np.sin(2 * np.pi * 9 * ts(1.0)) > 0),
    'snip': lambda: cat(env(noise(0.03) - lowpass(noise(0.03), 3), 0.01), np.zeros(int(SR * 0.05)),
                        env(square(2400, 0.05, 0.2) + noise(0.05) - lowpass(noise(0.05), 3), 0.015)) * 0.6,
    'step': lambda: env(lowpass(noise(0.08), 15), 0.03) * 1.5,
    'chug': lambda: mix(env(sweep(110, 50, 0.14), 0.05) * 0.8, env(noise(0.08) - lowpass(noise(0.08), 3), 0.03) * 0.25),
    'roll': lambda: lowpass(noise(0.4), 3) * (np.sin(2 * np.pi * 30 * ts(0.4)) > 0) * 0.6,
    'flutter': lambda: lowpass(noise(0.4), 6) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * ts(0.4))) * np.sin(np.pi * ts(0.4) / 0.4) * 1.2,
    'crumple': lambda: lowpass(noise(0.35), 2) * (RNG.rand(int(SR * 0.35)) > 0.7) * np.linspace(1, 0.2, int(SR * 0.35)),
}


def add(track, t, x, vol):
    i = int(t * SR)
    if i >= len(track):
        return
    x = x[:len(track) - i]
    track[i:i + len(x)] += x * vol


def music(n, dark=None):
    """dark = (start, end): a minor progression with a sparser beat for the sad stretch of a video."""
    bpm = 124
    beat = 60 / bpm
    track = np.zeros(n)
    chords = [(48, [60, 64, 67, 72]), (43, [55, 59, 62, 67]), (45, [57, 60, 64, 69]), (41, [53, 57, 60, 65])]
    minor = [(45, [57, 60, 64, 69]), (41, [53, 57, 60, 65]), (40, [52, 55, 59, 64]), (45, [57, 60, 64, 69])]
    total_beats = int(n / SR / beat)
    for b in range(total_beats):
        t0 = b * beat
        if dark and dark[0] <= t0 < dark[1]:
            root, tones = minor[(b // 4) % 4]
            if b % 2 == 0:
                add(track, t0, env(square(midi(root), beat * 2, 0.25), 0.5), 0.08)
            add(track, t0, env(tri(midi(tones[b % 4] + 12), beat), 0.3), 0.07)
            continue
        root, tones = chords[(b // 4) % 4]
        for k in range(2):
            add(track, t0 + k * beat / 2, env(square(midi(root + 12 * k), beat / 2, 0.25), 0.12), 0.10)
        for k in range(4):
            add(track, t0 + k * beat / 4, env(tri(midi(tones[(b * 4 + k) % 4] + 12), beat / 4), 0.06), 0.06)
        if b % 2 == 0:
            add(track, t0, env(sweep(130, 45, 0.18), 0.08), 0.30)
        else:
            add(track, t0, env(noise(0.12) - lowpass(noise(0.12), 3), 0.04), 0.10)
        add(track, t0 + beat / 2, env(noise(0.03) - lowpass(noise(0.03), 2), 0.01), 0.05)
    fade = np.ones(n)
    k = int(SR * 1.2)
    fade[-k:] = np.linspace(1, 0, k)
    return track * fade


def music_swing(n, dark=None):
    """A cheeky swung theme (112 bpm, D minor): walking triangle bass, off-beat pulse stabs, a thin square lead
    that leaves gaps for the VO, shuffled drums. 16-bar form, so it does not sound like the default bed."""
    beat = 60 / 112
    swung = 2 / 3                                             # the "and" of each beat falls late: that's the swing
    track = np.zeros(n)
    bars = [  # (bass root, stab tones)
        (50, (65, 69, 72)), (43, (65, 67, 71)), (48, (64, 67, 71)), (45, (64, 67, 69)),   # Dm7 G7 Cmaj7 Am7
        (50, (65, 69, 72)), (43, (65, 67, 71)), (52, (64, 67, 71)), (45, (64, 67, 69)),   # Dm7 G7 Em7 A7
        (53, (65, 69, 72)), (52, (64, 67, 71)), (50, (65, 69, 72)), (48, (64, 67, 71)),   # Fmaj7 Em7 Dm7 Cmaj7
        (46, (65, 69, 74)), (45, (64, 67, 72)), (43, (65, 67, 71)), (43, (65, 67, 74)),   # Bbmaj7 Am7 G7 G7
    ]
    lead = {  # bar -> [(beat in the bar, note)]; bars left out are rests
        0: [(0, 77), (swung, 79), (1, 81), (2 + swung, 79)], 1: [(1, 77), (1 + swung, 74)],
        2: [(0, 76), (swung, 79), (1, 84), (2 + swung, 83)], 3: [(1, 81), (1 + swung, 76)],
        4: [(0, 77), (swung, 79), (1, 81), (2, 84), (2 + swung, 81)], 5: [(1, 79), (1 + swung, 77)],
        6: [(0, 76), (1, 79), (2, 83)], 7: [(0, 81), (2, 73)],
        8: [(0, 84), (swung, 81), (1, 77)], 9: [(0, 83), (swung, 79), (1, 76)],
        10: [(0, 81), (swung, 77), (1, 74)], 11: [(0, 79), (1, 76), (2 + swung, 79)],
        12: [(0, 81), (1, 77)], 13: [(0, 79), (1, 76)], 14: [(0, 74), (1, 77), (2, 79)], 15: [(0, 83), (swung, 86), (1, 83)],
    }
    walk = (0, 7, 12, 10)                                     # root, fifth, octave, seventh
    gloom = [(38, 69), (46, 70), (45, 69), (45, 73)]          # Dm Bb A A for the sad stretch
    total_beats = int(n / SR / beat)
    for b in range(total_beats):
        t0 = b * beat
        bar, pos = (b // 4), b % 4
        if dark and dark[0] <= t0 < dark[1]:
            root, tone = gloom[bar % 4]
            if pos == 0:
                add(track, t0, env(tri(midi(root + 12), beat * 3), 1.0), 0.28)
                add(track, t0, env(square(midi(tone + 12), beat * 2, 0.125), 0.5), 0.05)
            if pos == 2:
                add(track, t0, env(noise(0.04) - lowpass(noise(0.04), 2), 0.015), 0.05)
            continue
        root, stab = bars[bar % 16]
        add(track, t0, env(tri(midi(root + walk[pos]), beat * 0.8), 0.3), 0.30)
        for x in stab:
            add(track, t0 + swung * beat, env(square(midi(x), beat * 0.25, 0.25), 0.05), 0.045)
        for at, note in lead.get(bar % 16, ()):
            if pos == int(at):
                add(track, t0 + (at - pos) * beat, env(square(midi(note), beat * 0.45, 0.125), 0.13), 0.06)
        if pos % 2 == 0:
            add(track, t0, env(sweep(120, 42, 0.16), 0.07), 0.26)
        else:
            add(track, t0, env(noise(0.1) - lowpass(noise(0.1), 3), 0.035), 0.11)
        for at in (0, swung):                                 # shuffled hat
            add(track, t0 + at * beat, env(noise(0.025) - lowpass(noise(0.025), 2), 0.008), 0.05 if at else 0.03)
    fade = np.ones(n)
    k = int(SR * 1.2)
    fade[-k:] = np.linspace(1, 0, k)
    return track * fade * 0.67                               # same loudness under the VO as the default bed


def music_menace(n, dark=None):
    """Villain sting (E minor, 4.4 s): a creeping low pulse, silence, one big low hit at 1.8 s, then a plodding tail."""
    track = np.zeros(n)
    for k in range(8):                                        # tiptoe bass, creeping up by semitones
        add(track, 0.1 + k * 0.2, env(tri(midi((40, 40, 41, 41, 43, 43, 46, 47)[k]), 0.2), 0.09), 0.10 + 0.025 * k)
    for m in (28, 40, 43, 46, 52):                            # the hit: a diminished stack
        add(track, 1.8, env(square(midi(m), 1.2, 0.25), 0.45), 0.11)
    add(track, 1.8, env(sweep(110, 36, 0.5), 0.2), 0.5)
    for k, m in enumerate((40, 46, 45, 40)):                  # plod away
        add(track, 2.75 + k * 0.36, env(tri(midi(m), 0.35), 0.15), 0.28)
        add(track, 2.75 + k * 0.36, env(square(midi(m + 24), 0.15, 0.125), 0.05), 0.05)
    k = int(SR * 0.4)
    fade = np.ones(n)
    fade[-k:] = np.linspace(1, 0, k)
    return track * fade


def music_comic(n, dark=None):
    """A paperback-caper theme (96 bpm, G major, E minor in the dark stretch): plucked arpeggio, round bass, a small
    four-bar tune that rests every other phrase. Built to leave room; build() also ducks it in the QUIET windows."""
    beat = 60 / 96
    track = np.zeros(n)
    major = [(43, (59, 62, 67)), (40, (59, 64, 67)), (48, (60, 64, 67)), (50, (57, 62, 66))]      # G Em C D
    minor = [(40, (59, 64, 67)), (48, (60, 64, 67)), (45, (57, 60, 64)), (47, (59, 63, 66))]      # Em C Am B
    tune = {0: [(0, 74), (1.5, 71), (2, 74), (3, 79)], 1: [(0, 78), (1, 76)], 2: [(0, 76), (1.5, 72), (2, 76), (3, 79)], 3: [(0, 81), (2, 78)]}
    for b in range(int(n / SR / beat)):
        t0, bar, pos = b * beat, b // 4, b % 4
        sad = dark and dark[0] <= t0 < dark[1]
        root, tones = (minor if sad else major)[bar % 4]
        if pos in (0, 2):
            add(track, t0, env(tri(midi(root), beat * 1.6), 0.5), 0.26)
        if sad:
            add(track, t0, env(tri(midi(tones[b % 3] + 12), beat), 0.35), 0.09)
            if pos == 3:
                add(track, t0, env(noise(0.04) - lowpass(noise(0.04), 2), 0.015), 0.04)
            continue
        for k in range(2):
            add(track, t0 + k * beat / 2, env(square(midi(tones[(b * 2 + k) % 3] + 12), beat / 2, 0.25), 0.10), 0.05)
        if (bar // 4) % 2 == 0:
            for at, note in tune[bar % 4]:
                if pos == int(at):
                    add(track, t0 + (at - pos) * beat, env(tri(midi(note), beat * 0.9), 0.28), 0.13)
        if pos % 2 == 0:
            add(track, t0, env(sweep(120, 42, 0.16), 0.07), 0.22)
        else:
            add(track, t0, env(noise(0.1) - lowpass(noise(0.1), 3), 0.03), 0.07)
    k = int(SR * 1.2)
    track[-k:] *= np.linspace(1, 0, k)
    return track * 0.85


def duck(track, windows, depth=0.4, ramp=0.25):
    """Turn the music down (not off) inside the (start, end) windows, so pauses in the VO feel like pauses."""
    t = np.arange(len(track)) / SR
    gain = np.ones(len(track))
    for a, b in windows:
        gain = np.minimum(gain, 1 - (1 - depth) * np.clip(np.minimum((t - a) / ramp, (b - t) / ramp), 0, 1))
    return track * gain


THEMES = {'swing': music_swing, 'menace': music_menace, 'comic': music_comic}


def build(path, tl=default_timeline):
    n = int(SR * tl.DURATION)
    track = THEMES.get(getattr(tl, 'MUSIC', None), music)(n, getattr(tl, 'DARK', None)) * 0.55
    track = duck(track, getattr(tl, 'QUIET', ()))
    for t, name, vol in tl.SFX:
        add(track, t, SOUNDS[name](), vol)
    for a, b, f, to in tl.MONEY:
        steps = max(1, int((b - a) / 0.07))
        for k in range(steps):
            pitch = 1 + 0.6 * k / steps if to > f else 1.4 - 0.5 * k / steps
            add(track, a + k * (b - a) / steps, env(square(1200 * pitch, 0.025, 0.25), 0.01), 0.10)
    track = np.clip(track, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((track * 32000).astype(np.int16).tobytes())
