"""Karaoke subtitles drawn at full resolution in the same 5x7 pixel font.

Words come from src/words.json (Whisper timestamps). They are grouped into
chunks of 1-3 words, and the word being spoken pops up and turns yellow (green
for money words; keywords also shake).
"""
import json
import math
import os
from functools import lru_cache

import numpy as np

import grade
from pixel import C, dilate, text_mask

PX = 9            # real pixels per font cell
CAP_Y = 1410      # vertical centre of the caption line
MAX_CHARS = 15
VIDEO = os.environ.get('VIDEO', 'lemonade')
if VIDEO == 'crash2008':
    WORDS = 'crash2008_words.json'
    MONEY_WORDS = {'COOKIE', 'COOKIES', 'MONEY'}
    KEYWORDS = {'2008', 'COMPLICATED', 'NEVER', 'MIXED', 'GOLD', 'STAR', 'SAFE', 'BORROW', 'PAY', 'USELESS',
                'NOBODY', 'LEHMAN', 'BROTHERS', 'WRONG?'}
elif VIDEO == 'traders':
    WORDS = 'traders_words.json'
    MONEY_WORDS = {'MONEY', 'WEALTH', 'BILLION-DOLLAR', 'ASSET'}
    KEYWORDS = {'95%', 'QUIT', 'PANIC', 'LAZY', 'SLEEP', 'BEAT', 'CASINO', 'ALGORITHMS', 'S&P', '500', 'CLOCK',
                'WHOLE', 'HAYSTACK!'}
elif VIDEO == 'inflation':
    WORDS = 'inflation_words.json'
    MONEY_WORDS = {'GOLD', 'GOLD?', 'COIN', 'COINS', 'COINS!', 'MONEY', 'CASH', 'TEN', 'TWENTY', 'TWO'}
    KEYWORDS = {'TRICK', 'SHAVED', 'MELTED', 'TWICE', 'LESS?', 'EXACTLY', 'INFLATION', 'WEAKER', 'UP', 'SHRINK',
                'SNEAKY', 'DOUBLE', 'MELTS', 'GROW', 'FASTER'}
elif VIDEO == 'paper_money':
    WORDS = 'paper_money_words.json'
    MONEY_WORDS = {'MONEY', 'GOLD', 'GOLD?', 'DOLLARS', 'BILL', 'CENTS', 'THIRTY-FIVE', 'BITCOIN'}
    KEYWORDS = {'SENSE!', 'PAPER', 'HEAVY', 'RECEIPT', 'RECEIPTS', 'VAULT', '1971', 'CUT', 'CORD', 'TRUST',
                'TAXES', 'PRINTED', 'TODAY?', 'HUNDRED', 'CHANGE', 'DID', 'NOBODY', 'PRINT'}
elif VIDEO == 'marvel_broke':
    WORDS = 'marvel_words.json'
    MONEY_WORDS = {'$700', '$525', '$580', '$4', 'MILLION', 'BILLION', 'BILLIONS', 'MONEY'}
    KEYWORDS = {'RECORDS', 'BANKRUPT', 'DROWNING', 'DEBT', 'DUE!', 'HUGE', 'CONTROL', 'SCARY', 'LINE', 'BROKE', 'CHEAP'}
elif VIDEO == 'baron_vault':
    WORDS = 'baron_words.json'
    MONEY_WORDS = set()
    KEYWORDS = {'DOOM!'}
else:
    WORDS = 'words.json'
    MONEY_WORDS = {'TWENTY', 'HUNDRED', 'THOUSAND', 'TEN', 'TWO', 'THIRTY', 'DOLLARS', '$10'}
    KEYWORDS = {'SIMPLE', 'EVERY', 'SINGLE', 'HEATWAVE', 'MARATHON', 'WEATHER', 'ROCKET', 'MOON', 'VIRAL',
                'BILLIONAIRE', 'EXACTLY', 'YOURS', 'CHOICE', 'THIRSTY'}


def display(word):
    return word.upper().replace('...', '').strip('.,')


def build_chunks(words):
    chunks, cur = [], []
    for w in words:
        txt = display(w['w'])
        if cur:
            gap = w['s'] - cur[-1]['e']
            chars = sum(len(x['t']) + 1 for x in cur) + len(txt)
            if cur[-1]['raw'].endswith(('.', '?', '!', ',')) or gap > 0.35 or len(cur) >= 3 or chars > MAX_CHARS:
                chunks.append(cur)
                cur = []
        cur.append({'t': txt, 's': w['s'], 'e': w['e'], 'raw': w['w']})
    if cur:
        chunks.append(cur)
    out = []
    for k, ch in enumerate(chunks):
        start = ch[0]['s'] - 0.05
        end = ch[-1]['e'] + 0.6
        if k + 1 < len(chunks):
            end = min(end, chunks[k + 1][0]['s'] - 0.05)
        for j, w in enumerate(ch):
            w['until'] = ch[j + 1]['s'] if j + 1 < len(ch) else end
        out.append((start, end, ch))
    return out


CHUNKS = build_chunks(json.load(open(os.path.join(os.path.dirname(__file__), WORDS))))


THICK = 1   # outline width in font cells
PAINTED = os.environ.get('PIXEL_STYLE') == 'painted'
MONEY_LIGHT = (186, 255, 150)   # painted style: brighter than the grass so money words stay readable


@lru_cache(None)
def word_masks(text):
    m = np.pad(text_mask(text), THICK)
    o = dilate(m, THICK)
    up = lambda a: a.repeat(PX, 0).repeat(PX, 1)
    return up(m), up(o)


def comp(frame, mask, x, y, col):
    h, w = mask.shape
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, frame.shape[1]), min(y + h, frame.shape[0])
    if x0 < x1 and y0 < y1:
        frame[y0:y1, x0:x1][mask[y0 - y:y1 - y, x0 - x:x1 - x]] = col


def draw_captions(frame, t, fi, look=None):
    col_of = (lambda c: grade.color(C(c), look)) if look else C
    for start, end, ch in CHUNKS:
        if start <= t < end:
            break
    else:
        return
    masks = [word_masks(w['t']) for w in ch]
    gap = 2 * PX
    total = sum(m.shape[1] for m, _ in masks) + gap * (len(ch) - 1)
    x = (frame.shape[1] - total) // 2
    intro = round(PX * 2 * (1 - min(1.0, (t - start) / 0.08)))
    if look == 'shaded16':     # dialog-box plate keeps words readable on any background
        x0, x1 = x - PX * 2, x + total + PX * 2
        y0, y1 = CAP_Y - PX * 6 + intro, CAP_Y + PX * 6 + intro
        frame[max(y0, 0):y1, max(x0, 0):x1] = col_of('k')
        frame[y0 + PX:y1 - PX, x0 + PX:x1 - PX] = col_of('B')
    for w, (m, o) in zip(ch, masks):
        active = w['s'] <= t < w['until']
        dx = dy = 0
        col = col_of('w')
        if active:
            col = (MONEY_LIGHT if PAINTED else col_of('g')) if w['t'] in MONEY_WORDS else col_of('y')
            dy = -round(PX * 1.6 * math.sin(math.pi * min(1.0, (t - w['s']) / 0.22)))
            if w['t'] in KEYWORDS:
                dx = (3, -3, 2, -2)[fi % 4]
        y = CAP_Y - m.shape[0] // 2 + dy + intro
        comp(frame, o, x + dx, y + PX, col_of('K'))
        comp(frame, o, x + dx, y, col_of('k'))
        comp(frame, m, x + dx, y, col)
        x += m.shape[1] + gap
