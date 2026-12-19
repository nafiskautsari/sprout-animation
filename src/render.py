"""Renders the Short.

    python src/render.py                    # full 1080x1920 MP4 -> output/lemonade_short.mp4
    python src/render.py --sheet 0 67 24    # contact sheet of 24 frames -> build/sheet.png
    python src/render.py --stills 3.1 46.5  # single frames -> build/stills/
    python src/render.py --style shaded16   # shaded, max 16 colours -> output/lemonade_short_shaded16.mp4
    python src/render.py --mascot sprout    # Sprout plays the lead -> output/lemonade_short_sprout.mp4
    python src/render.py --video crash2008 --style painted --mascot sprout   # the 2008 crash cookie Short
    python src/render.py --video traders --style painted --mascot sprout     # most traders quit: buy the haystack
    python src/render.py --video inflation --style painted --mascot sprout   # inflation: how do you turn 10 coins into 20?
    python src/render.py --video paper_money --style painted --mascot sprout # paper money makes no sense!
    python src/render.py --video marvel_broke --style painted --mascot sprout # Marvel went broke before Doomsday
    python src/render.py --video baron_vault --style painted --mascot sprout # 4 s villain clip
"""
import argparse
import os
import subprocess
import sys
import time
from multiprocessing import Pool

import numpy as np
from PIL import Image

# The drawing style must be known before pixel.py is imported (sprites are built at import),
# and spawned worker processes inherit it through the environment.
if '--style' in sys.argv:
    os.environ['PIXEL_STYLE'] = sys.argv[sys.argv.index('--style') + 1]
if '--mascot' in sys.argv:
    os.environ['MASCOT'] = sys.argv[sys.argv.index('--mascot') + 1]
if '--video' in sys.argv:
    os.environ['VIDEO'] = sys.argv[sys.argv.index('--video') + 1]
VIDEO = os.environ.get('VIDEO', 'lemonade')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixel import FPS, SCALE, W, H                           # noqa: E402
if VIDEO == 'crash2008':
    from crash_scenes import render_logical                 # noqa: E402
    import crash_timeline as timeline                       # noqa: E402
    VO, NAME = 'voice-over/vo-crash-2008.mp3', 'crash_2008_short'
elif VIDEO == 'traders':
    from traders_scenes import render_logical               # noqa: E402
    import traders_timeline as timeline                     # noqa: E402
    VO, NAME = 'voice-over/vo-most-traders-quit.mp3', 'traders_quit_short'
elif VIDEO == 'inflation':
    from inflation_scenes import render_logical             # noqa: E402
    import inflation_timeline as timeline                   # noqa: E402
    VO, NAME = 'voice-over/vo-inflation.mp3', 'inflation_short'
elif VIDEO == 'paper_money':
    from paper_money_scenes import render_logical           # noqa: E402
    import paper_money_timeline as timeline                 # noqa: E402
    VO, NAME = 'voice-over/vo-paper money makes no sense.mp3', 'paper_money_short'
elif VIDEO == 'marvel_broke':
    from marvel_scenes import render_logical               # noqa: E402
    import marvel_timeline as timeline                      # noqa: E402
    VO, NAME = 'voice-over/vo-marvel-broke-paced.mp3', 'marvel_broke_short'
elif VIDEO == 'baron_vault':
    from baron_scenes import render_logical               # noqa: E402
    import baron_timeline as timeline                       # noqa: E402
    VO, NAME = 'voice-over/vo-baron-vault.mp3', 'baron_vault_clip'
else:
    from scenes import render_logical                       # noqa: E402
    import timeline                                         # noqa: E402
    VO, NAME = 'vo.mp3', 'lemonade_short'
from captions import draw_captions                          # noqa: E402
DURATION = timeline.DURATION
import audio                                                # noqa: E402
import grade                                                # noqa: E402

MIX = '[{vo}:a]volume=1.0[v];[{sfx}:a]volume=0.55[m];[v][m]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.95[a]'   # VO + music and SFX
LOOK = None   # colour grade name (see grade.py), set per process by set_look()


def set_look(look):
    global LOOK
    LOOK = look


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, 'build')


def small_frame(i):
    """Worker job: the 180x320 scene frame (cheap to send between processes)."""
    small = np.asarray(render_logical(i / FPS, i))
    return grade.apply(small, LOOK) if LOOK else small


def upscale(i, small):
    big = small if small.shape[0] == H * SCALE else small.repeat(SCALE, 0).repeat(SCALE, 1)   # camera scenes arrive full size
    draw_captions(big, i / FPS, i, LOOK)
    return big


def frame(i):
    return upscale(i, small_frame(i))


def stills(times):
    os.makedirs(os.path.join(BUILD, 'stills'), exist_ok=True)
    for t in times:
        p = os.path.join(BUILD, 'stills', f't{t:06.2f}.png')
        Image.fromarray(frame(round(t * FPS))).save(p)
        print(p)


def sheet(a, b, n, cols=6):
    thumbs = [Image.fromarray(frame(round((a + (b - a) * k / max(1, n - 1)) * FPS))).resize((270, 480), Image.NEAREST)
              for k in range(n)]
    rows = (n + cols - 1) // cols
    out = Image.new('RGB', (cols * 270, rows * 480))
    for k, im in enumerate(thumbs):
        out.paste(im, ((k % cols) * 270, (k // cols) * 480))
    p = os.path.join(BUILD, 'sheet.png')
    out.save(p)
    print(p)


def mix_preview(out_path):
    """The finished soundtrack (VO + music + SFX, same mix as full()) as a WAV the preview can seek exactly."""
    sfx = os.path.join(BUILD, f'preview_sfx_{VIDEO}.wav')
    audio.build(sfx, timeline)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(ROOT, VO), '-i', sfx,
                    '-filter_complex', MIX.format(vo=0, sfx=1), '-map', '[a]', '-c:a', 'pcm_s16le', out_path], check=True)
    return out_path


def full(out_path, workers, start=0.0, end=DURATION):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)
    sfx = os.path.join(BUILD, 'music_sfx.wav')
    audio.build(sfx, timeline)
    first, n = int(start * FPS), int((end - start) * FPS)
    cut = ['-ss', f'{start:.3f}', '-t', f'{end - start:.3f}']
    cmd = ['ffmpeg', '-y', '-v', 'error',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W * SCALE}x{H * SCALE}', '-r', str(FPS), '-i', '-',
           *cut, '-i', os.path.join(ROOT, VO), *cut, '-i', sfx,
           '-filter_complex', MIX.format(vo=1, sfx=2),
           '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k', '-t', f'{end - start:.3f}', '-movflags', '+faststart', out_path]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    most = 0
    with Pool(workers, initializer=set_look, initargs=(LOOK,)) as pool:
        for i, small in enumerate(pool.imap(small_frame, range(first, first + n), chunksize=8), first):
            big = upscale(i, small)
            if LOOK:                                      # palette check on the finished frame
                packed = (big[..., 0].astype(np.uint32) << 16) | (big[..., 1].astype(np.uint32) << 8) | big[..., 2]
                most = max(most, len(np.unique(packed)))
            ff.stdin.write(big.tobytes())
            if (i - first) % 150 == 0:
                print(f'frame {i - first}/{n}  {time.time() - t0:.0f}s', flush=True)
    ff.stdin.close()
    ff.wait()
    if LOOK:
        print(f'palette check: every one of {n} frames uses at most {most} colours '
              f'(palette "{LOOK}" has {len(grade.PALETTES[LOOK])})')
    print('done', out_path, f'{time.time() - t0:.0f}s')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--stills', type=float, nargs='+')
    ap.add_argument('--sheet', type=float, nargs=3, metavar=('START', 'END', 'N'))
    ap.add_argument('--out')
    ap.add_argument('--style', choices=['flat', 'shaded16', 'painted'], default='flat',
                    help='shaded16 = shaded, max 16 colours; painted = hand-shaded, unlimited colours (hook only so far)')
    ap.add_argument('--mascot', choices=['kid', 'sprout'], default='kid', help='sprout = the channel mascot plays the lead')
    ap.add_argument('--video', choices=['lemonade', 'crash2008', 'traders', 'inflation', 'paper_money', 'baron_vault', 'marvel_broke'], default='lemonade')
    ap.add_argument('--start', type=float, default=0.0)
    ap.add_argument('--end', type=float, default=DURATION)
    ap.add_argument('--grade', choices=sorted(grade.PALETTES), help='colour grade, e.g. finance')
    ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = ap.parse_args()
    set_look(a.grade or ('shaded16' if a.style == 'shaded16' else None))
    a.out = a.out or os.path.join(ROOT, 'output', NAME + ('' if a.style == 'flat' else '_' + a.style)
                                  + ('' if a.mascot == 'kid' else '_' + a.mascot) + '.mp4')
    if a.stills:
        stills(a.stills)
    elif a.sheet:
        sheet(a.sheet[0], a.sheet[1], int(a.sheet[2]))
    else:
        full(a.out, a.workers, a.start, a.end)
