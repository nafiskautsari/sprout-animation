"""Add breathing room to a recorded VO: longer pauses between ideas, the voice itself untouched.

    python tools/pace_vo.py scripts/marvel_broke/pacing.json

The JSON holds src, out, words, words_out, tail (silent seconds at the end) and pauses: [[time, extra seconds, why], ...].
Each time must fall inside an existing gap in the recording. Word timestamps are shifted to match."""
import json
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 44100
c = json.load(open(sys.argv[1], encoding='utf-8'))
p = lambda k: os.path.join(ROOT, c[k])
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p('src'), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                     capture_output=True, check=True).stdout
a = np.frombuffer(raw, np.int16).astype(np.float32)
parts, last, n = [], 0, int(0.012 * SR)
for t, extra, why in c['pauses']:
    i = int(t * SR)
    level = np.sqrt((a[i - n:i + n] ** 2).mean()) / 32768
    assert level < 0.02, f'{t}s is not a gap ({why}): level {level:.3f}'
    seg = a[last:i].copy()
    seg[-n:] *= np.linspace(1, 0, n)                                # tiny fades, so the joins never click
    if last:
        seg[:n] *= np.linspace(0, 1, n)
    parts += [seg, np.zeros(int(extra * SR), np.float32)]
    last = i
seg = a[last:].copy()
seg[:n] *= np.linspace(0, 1, n)
out = np.concatenate(parts + [seg, np.zeros(int(c['tail'] * SR), np.float32)]).astype(np.int16)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-i', '-', '-b:a', '192k', p('out')],
               input=out.tobytes(), check=True)
shift = lambda t: round(t + sum(e for at, e, _ in c['pauses'] if at <= t + 0.12), 3)
w = [{'w': x['w'], 's': shift(x['s']), 'e': round(shift(x['s']) + x['e'] - x['s'], 3)} for x in json.load(open(p('words')))]
json.dump(w, open(p('words_out'), 'w'), indent=1)
print(f"{len(a) / SR:.1f} s -> {len(out) / SR:.1f} s")
for at, e, why in c['pauses']:
    nxt = next(x for x in w if x['s'] >= shift(at) - 0.15)
    print(f"  next line at {nxt['s']:6.2f}  (+{e} s)  after {why}")
