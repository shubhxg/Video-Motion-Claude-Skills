"""Layout lint for reels: every visible text box must sit inside the Instagram safe zone
and must not overlap another visible text box.

usage: python lint_layout.py [step_seconds=0.1]
Exits 1 and lists problems if any are found. Run it before every full render.
It hooks render.text, render.headline, render.mtext (if present) and pixel.ptext.
"""
import sys, math
import cairocffi as cairo
import render as R

STEP = float(sys.argv[1]) if len(sys.argv) > 1 else 0.1
SAFE = (getattr(R, 'SAFE_L', 100), getattr(R, 'SAFE_T', 270), getattr(R, 'SAFE_R', 900), getattr(R, 'SAFE_B', 1480))
TOL = 4          # px of slack
MIN_ALPHA = 0.3  # ignore text that is still fading in or out
BOXES = []       # (x0, y0, x1, y1, label, group)

def dev_box(cr, x0, y0, x1, y1):
    pts = [cr.user_to_device(x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)

_text = R.text
def text(cr, s, x, y, fam, size, col, bold=False, align='l', alpha=1.0, italic=False, spacing=0):
    tw = _text(cr, s, x, y, fam, size, col, bold, align, alpha, italic, spacing)
    if alpha >= MIN_ALPHA and s.strip():
        x0 = x - tw / 2 if align == 'c' else (x - tw if align == 'r' else x)
        BOXES.append(dev_box(cr, x0, y - size * 0.78, x0 + tw, y + size * 0.22) + (s, id(s) ^ len(BOXES)))
    return tw
R.text = text

_ptext = R.PX.ptext if hasattr(R, 'PX') else None
if _ptext:
    def ptext(cr, s, x, y, cell, col, align='l', alpha=1.0, shadow=True):
        w = _ptext(cr, s, x, y, cell, col, align, alpha, shadow)
        if alpha >= MIN_ALPHA and s.strip():
            x0 = x - w / 2 if align == 'c' else (x - w if align == 'r' else x)
            BOXES.append(dev_box(cr, x0, y, x0 + w, y + 7 * cell) + (s, id(s) ^ len(BOXES)))
        return w
    R.PX.ptext = ptext

SPRITES = []
if hasattr(R, 'PX'):
    _ds = R.PX.draw_sprite
    def draw_sprite(cr, grid, pal, x, y, cell, outline=True, flip=False, alpha=1.0, anchor='c'):
        r = _ds(cr, grid, pal, x, y, cell, outline, flip, alpha, anchor)
        if alpha >= MIN_ALPHA:
            w = max(len(g) for g in grid) * cell; h = len(grid) * cell
            y0 = y - h / 2 if anchor == 'c' else y - h
            SPRITES.append(dev_box(cr, x - w / 2, y0, x + w / 2, y0 + h) + ('sprite %dx%d' % (len(grid[0]), len(grid)), None))
        return r
    R.PX.draw_sprite = draw_sprite

_head = R.headline
HCOUNT = [0]
def headline(cr, i, t, words, *a, **k):
    b = _head(cr, i, t, words, *a, **k); HCOUNT[0] += 1; g = ('head', HCOUNT[0])
    for kk, (x0, y0, x1, y1, tw) in b.items():
        if t >= tw + 0.1: BOXES.append(dev_box(cr, x0, y0, x1, y1) + (words[kk], g))
    return b
R.headline = headline

if hasattr(R, 'mtext'):
    _m = R.mtext
    def mtext(cr, x, y, s_, size=40, col=None, align=0.0, alpha=1.0, bold=False):
        _m(cr, x, y, s_, size, col if col is not None else R.INK, align, alpha, bold)
        if alpha >= MIN_ALPHA:
            w = len(s_.replace('$', '').replace('\\', '')) * size * 0.42
            x0 = x - w * align
            BOXES.append(dev_box(cr, x0, y - size * 0.8, x0 + w, y + size * 0.25) + (s_, id(s_) ^ len(BOXES)))
    R.mtext = mtext

def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > TOL and min(a[3], b[3]) - max(a[1], b[1]) > TOL

surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, R.W, R.H); cr = cairo.Context(surf)
problems = {}
t = 0.0
def in_transition(t):
    # skip crossfades and the first 0.6 s of a scene (entrance animations)
    i = R.scene_at(t); st = R.scene_span(i)[0]
    return i > 0 and R.S[i]['scene'] != R.S[i - 1]['scene'] and t - st < 0.6

while t < R.TOTAL:
    if in_transition(t): t += STEP; continue
    BOXES.clear(); SPRITES.clear(); HCOUNT[0] = 0
    R.draw_frame(cr, t)
    for b in BOXES:
        x0, y0, x1, y1, s, g = b
        if x0 < SAFE[0] - TOL or y0 < SAFE[1] - TOL or x1 > SAFE[2] + TOL or y1 > SAFE[3] + TOL:
            key = ('outside', s)
            problems.setdefault(key, (t, 'outside safe zone %s: %r box=(%d,%d,%d,%d)' % (SAFE, s, x0, y0, x1, y1)))
    for m in range(len(BOXES)):
        for n in range(m + 1, len(BOXES)):
            a, b = BOXES[m], BOXES[n]
            if a[5] == b[5] or (isinstance(a[5], tuple) and a[5] == b[5]): continue
            if overlap(a, b):
                key = ('overlap', a[4], b[4])
                problems.setdefault(key, (t, 'text overlap: %r x %r' % (a[4], b[4])))
    for a in SPRITES:
        for b in BOXES:
            if overlap(a, b):
                key = ('sprite', a[4], b[4])
                problems.setdefault(key, (t, 'pixel sprite (%s) overlaps text %r' % (a[4], b[4])))
    t += STEP

for key, (tt, msg) in sorted(problems.items(), key=lambda kv: kv[1][0]):
    print('t=%6.2f  %s' % (tt, msg))
print('%d problem(s)' % len(problems))
sys.exit(1 if problems else 0)
