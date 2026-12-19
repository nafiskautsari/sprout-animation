"""Live preview of a Short in the browser, without rendering the MP4.

    python tools/preview.py                 # http://localhost:8765  (crash2008 by default)
    python tools/preview.py --port 9000

Frames are drawn on demand by the same code render.py uses (painted style, Sprout), so what you
see is what the final render will be. When anything in src/ changes, the render workers restart
and the browser refreshes on its own. Comments pinned on frames are saved to review/<video>_notes.json.
"""
import argparse
import io
import json
import os
import sys
import threading
import time
from collections import OrderedDict
from concurrent.futures import ProcessPoolExecutor
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
REVIEW = os.path.join(ROOT, 'review')
VIDEOS = {'crash2008': 'voice-over/vo-crash-2008.mp3', 'traders': 'voice-over/vo-most-traders-quit.mp3',
          'inflation': 'voice-over/vo-inflation.mp3',
          'paper_money': 'voice-over/vo-paper money makes no sense.mp3', 'baron_vault': 'voice-over/vo-baron-vault.mp3',
          'marvel_broke': 'voice-over/vo-marvel-broke-paced.mp3', 'lemonade': 'vo.mp3'}

# ---------------------------------------------------------------- render workers (separate processes)
R = None


def _init(video):
    global R
    os.environ.update(PIXEL_STYLE='painted', MASCOT='sprout', VIDEO=video)
    sys.argv = [sys.argv[0]]
    sys.path.insert(0, SRC)
    import render
    R = render


def _png(arr, step=1):
    from PIL import Image
    buf = io.BytesIO()
    Image.fromarray(arr[::step, ::step]).save(buf, 'PNG', compress_level=1)
    return buf.getvalue()


def job_frame(i):
    """Full frame with captions, at half resolution (540x960)."""
    return _png(R.frame(i), 2)


def job_mix():
    return R.mix_preview(os.path.join(R.BUILD, f'preview_mix_{R.VIDEO}.wav'))


def job_info():
    tl = R.timeline
    import captions
    chunks = [{'s': round(s, 3), 'e': round(e, 3), 'text': ' '.join(w['t'] for w in ch)} for s, e, ch in captions.CHUNKS]
    return {'duration': tl.DURATION, 'fps': R.FPS, 'scenes': [[s, n] for s, n in tl.SCENES],
            'steps': [list(x) for x in getattr(tl, 'STEPS', [])], 'captions': chunks}


# ---------------------------------------------------------------- server state
class Engine:
    def __init__(self, video):
        self.lock = threading.Lock()
        self.mix_lock = threading.Lock()        # the browser sends several range requests: build the mix only once
        self.video = video
        self.gen = int(time.time())             # unique per server start, so the browser never reuses cached frames from an older run
        self.pool = None
        self.stamp = None
        self.cache = OrderedDict()
        self.info = None
        self.stamp = self._stamp()
        self._restart()

    @staticmethod
    def _stamp():
        files = []
        for d, _, names in os.walk(SRC):
            files += [os.path.join(d, n) for n in names if n.endswith(('.py', '.json'))]
        return max(os.path.getmtime(f) for f in files)

    def _restart(self):
        if self.pool:
            self.pool.shutdown(wait=False, cancel_futures=True)
        self.pool = ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 1), initializer=_init, initargs=(self.video,))
        self.gen += 1
        self.cache.clear()
        self.info = None

    def check(self):
        """Restart the workers when the source changed (debounced: the file must be quiet for 0.5 s)."""
        with self.lock:
            st = self._stamp()
            if st != self.stamp and time.time() - st > 0.5:
                self.stamp = st
                self._restart()

    def set_video(self, video):
        with self.lock:
            if video != self.video:
                self.video = video
                self._restart()

    def get(self, kind, i=None):
        key = (self.gen, kind, i)
        with self.lock:
            if key in self.cache:
                self.cache.move_to_end(key)
                return self.cache[key]
            pool = self.pool
        fn = {'frame': job_frame, 'info': job_info, 'mix': job_mix}[kind]
        fut = pool.submit(fn) if i is None else pool.submit(fn, i)
        data = fut.result()
        with self.lock:
            if key[0] == self.gen:
                self.cache[key] = data
                while len(self.cache) > 900:
                    self.cache.popitem(last=False)
        return data


ENGINE = None


def notes_path(video):
    return os.path.join(REVIEW, f'{video}_notes.json')


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype, cache=False, extra=()):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'public, max-age=86400' if cache else 'no-store')
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def json(self, obj, code=200):
        self.send(code, json.dumps(obj).encode(), 'application/json')

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path == '/':
                with open(os.path.join(ROOT, 'tools', 'preview.html'), 'rb') as f:
                    return self.send(200, f.read(), 'text/html; charset=utf-8')
            if 'video' in q and q['video'] in VIDEOS:
                ENGINE.set_video(q['video'])
            if u.path == '/api/state':
                ENGINE.check()
                return self.json({'gen': ENGINE.gen, 'video': ENGINE.video, 'videos': list(VIDEOS)})
            if u.path == '/api/info':
                info = dict(ENGINE.get('info'), gen=ENGINE.gen, video=ENGINE.video, videos=list(VIDEOS))
                return self.json(info)
            if u.path == '/api/frame':
                data = ENGINE.get('frame', int(q['i']))
                return self.send(200, data, 'image/png', cache=True)
            if u.path == '/api/audio':
                return self.audio()
            if u.path == '/api/notes':
                p = notes_path(ENGINE.video)
                notes = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else []
                return self.json(notes)
            self.send(404, b'not found', 'text/plain')
        except Exception as e:                                   # a scene bug shows in the UI instead of hanging it
            import traceback
            self.json({'error': f'{type(e).__name__}: {e}', 'trace': traceback.format_exc()[-3000:]}, 500)

    def do_POST(self):
        u = urlparse(self.path)
        if u.path != '/api/notes':
            return self.send(404, b'not found', 'text/plain')
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        notes = json.loads(body)
        os.makedirs(REVIEW, exist_ok=True)
        with open(notes_path(ENGINE.video), 'w', encoding='utf-8') as f:
            json.dump(notes, f, indent=1)
        self.json({'ok': True, 'count': len(notes)})

    def audio(self):
        with ENGINE.mix_lock:
            path = ENGINE.get('mix')
        size = os.path.getsize(path)
        rng = self.headers.get('Range')
        start, end = 0, size - 1
        if rng and rng.startswith('bytes='):
            a, _, b = rng[6:].partition('-')
            start = int(a) if a else 0
            end = int(b) if b else size - 1
        with open(path, 'rb') as f:
            f.seek(start)
            body = f.read(end - start + 1)
        if rng:
            self.send(206, body, 'audio/wav', extra=(('Accept-Ranges', 'bytes'), ('Content-Range', f'bytes {start}-{end}/{size}')))
        else:
            self.send(200, body, 'audio/wav', extra=(('Accept-Ranges', 'bytes'),))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--video', choices=list(VIDEOS), default='crash2008')
    a = ap.parse_args()
    ENGINE = Engine(a.video)
    print(f'preview: http://localhost:{a.port}  (video {a.video}, watching src/ for changes)', flush=True)
    ThreadingHTTPServer(('127.0.0.1', a.port), Handler).serve_forever()
