"""Aesthetic-Usability Effect reel: dark collage + typewriter cards + pixel art, with drawn-on marks.
usage: python render.py [scene ...] | --still t ...
"""
import json, math, os, random, subprocess, sys, textwrap
import numpy as np
import cairocffi as cairo

W, H, FPS = 1080, 1920, 30
DARK = (0.04, 0.04, 0.04); CREAM = (0.957, 0.941, 0.902); WHITE_BG = (0.98, 0.976, 0.965); CARD_BG = (0.969, 0.961, 0.941)
INK = (0.12, 0.12, 0.13); GREYT = (0.52, 0.52, 0.52)
PINK = (0.882, 0.188, 0.424); ORANGE = (0.961, 0.522, 0.161)
SANS = 'Poppins Medium'; MONO = 'Courier Prime'; SERIF = 'Instrument Serif'; HAND = 'Caveat'

S = json.load(open('script.json')); T = json.load(open('timing.json')); L = T['lines']; TOTAL = T['total']
XF = 0.32  # crossfade length
END_LEN = 3.4
L.append(dict(i=len(L), start=round(TOTAL + 0.3, 3), dur=1.6)); S.append(dict(say='', scene='end'))
TOTAL = round(TOTAL + END_LEN, 3)
AVATAR = cairo.ImageSurface.create_from_png('avatar.png')
IG, TW = '@shubhsig', '@shubhstwt'

def avatar(cr, cx, cy, r, ring=None):
    cr.save(); cr.new_path(); cr.arc(cx, cy, r, 0, 2 * math.pi); cr.clip()
    s_ = 2 * r / AVATAR.get_width(); cr.translate(cx - r, cy - r); cr.scale(s_, s_)
    cr.set_source_surface(AVATAR, 0, 0); cr.paint(); cr.restore()
    if ring:
        cr.new_path(); cr.arc(cx, cy, r + ring / 2, 0, 2 * math.pi); cr.set_line_width(ring)
        g = cairo.LinearGradient(cx + r, cy - r, cx - r, cy + r); g.add_color_stop_rgb(0, *PINK); g.add_color_stop_rgb(1, *ORANGE)
        cr.set_source(g); cr.stroke()

def badge(cr, alpha=1.0):
    x, y, h = 40, 48, 112; w = 430
    cr.push_group()
    for k in range(7):
        rrect(cr, x - k * 2 + 4, y - k * 2 + 10, w + k * 4, h + k * 4, h / 2 + k * 2); cr.set_source_rgba(0, 0, 0, 0.02); cr.fill()
    rrect(cr, x, y, w, h, h / 2); cr.set_source_rgb(1, 1, 1); cr.fill()
    avatar(cr, x + h / 2, y + h / 2, h / 2 - 12, ring=4)
    tx = x + h + 6
    text(cr, 'IG', tx, y + 48, MONO, 20, GREYT, True); text(cr, IG, tx + 40, y + 49, SANS, 30, INK)
    text(cr, 'X', tx + 4, y + 88, MONO, 20, GREYT, True); text(cr, TW, tx + 40, y + 89, SANS, 30, INK)
    cr.pop_group_to_source(); cr.paint_with_alpha(alpha)


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease_back(x): x = clamp(x); c = 1.5; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def font(cr, fam, size, bold=False, italic=False):
    cr.select_font_face(fam, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)

def text(cr, s, x, y, fam, size, col, bold=False, align='l', alpha=1.0, italic=False, spacing=0):
    font(cr, fam, size, bold, italic)
    tw = cr.text_extents(s)[4] + spacing * len(s)
    if align == 'c': x -= tw / 2
    elif align == 'r': x -= tw
    cr.set_source_rgba(*col, alpha)
    if spacing:
        for ch in s: cr.move_to(x, y); cr.show_text(ch); x += cr.text_extents(ch)[4] + spacing
    else: cr.move_to(x, y); cr.show_text(s)
    return tw

def rrect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2); cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); cr.close_path()

def vgrad(y0, y1, stops):
    g = cairo.LinearGradient(0, y0, 0, y1)
    for o, c in stops: g.add_color_stop_rgb(o, *c)
    return g

def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

# ---------- drawn strokes ----------
def partial(pts, prog):
    if prog <= 0 or len(pts) < 2: return []
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    left = sum(seg) * clamp(prog); out = [pts[0]]
    for i, s in enumerate(seg):
        if left >= s: out.append(pts[i + 1]); left -= s
        else:
            f = left / s if s else 0; out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)); break
    return out

def stroke(cr, pts, w=6, col=None, grad=False, alpha=1.0):
    if len(pts) < 2: return
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_line_width(w)
    cr.move_to(*pts[0])
    for p in pts[1:]: cr.line_to(*p)
    if grad:
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        g = cairo.LinearGradient(max(xs), min(ys), min(xs), max(ys))
        g.add_color_stop_rgba(0, *PINK, alpha); g.add_color_stop_rgba(1, *ORANGE, alpha); cr.set_source(g)
    else: cr.set_source_rgba(*(col or INK), alpha)
    cr.stroke()

def ellipse_pts(cx, cy, rx, ry, turns=1.1, seed=1, start=2.6, wob=0.035):
    r = random.Random(seed); ph = [r.uniform(0, 6.3) for _ in range(2)]; n = 120; out = []
    for i in range(n + 1):
        a = start - turns * 2 * math.pi * i / n
        k = 1 + wob * math.sin(2 * a + ph[0]) + wob * math.sin(3 * a + ph[1]) + 0.06 * i / n
        out.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a) - 4 * i / n))
    return out

def burst_pts(cx, cy, rx, ry, n=22, seed=3):
    r = random.Random(seed); out = []
    for i in range(n * 2 + 1):
        a = 2 * math.pi * i / (n * 2) - 1.2
        k = (1.12 if i % 2 else 0.9) + r.uniform(-0.05, 0.05)
        out.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return out

def squiggle_pts(x0, x1, y, amp=7, waves=6):
    n = 80; return [(x0 + (x1 - x0) * i / n, y + amp * math.sin(i / n * waves * 2 * math.pi)) for i in range(n + 1)]

def arrow_pts(x0, y0, x1, y1, bend=0.3):
    mx, my = (x0 + x1) / 2 - (y1 - y0) * bend, (y0 + y1) / 2 + (x1 - x0) * bend
    return [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1) for u in [i / 40 for i in range(41)]]

def arrow(cr, x0, y0, x1, y1, prog, bend=0.3, w=6, col=INK, grad=False):
    pts = arrow_pts(x0, y0, x1, y1, bend); stroke(cr, partial(pts, prog), w, col, grad)
    if prog >= 0.99:
        (ax, ay), (bx, by) = pts[-5], pts[-1]; a = math.atan2(by - ay, bx - ax)
        for s in (1, -1): stroke(cr, [(bx, by), (bx - 30 * math.cos(a + s * 0.5), by - 30 * math.sin(a + s * 0.5))], w, col, grad)

MARKS = []   # (absolute time, duration) of every drawn mark, for pencil sounds
def mark(t0, dur):
    MARKS.append((round(t0, 3), dur))

# ---------- timing ----------
def scene_span(i):
    st = 0 if i == 0 else L[i]['start'] - 0.3
    en = L[i + 1]['start'] - 0.3 if i + 1 < len(L) else TOTAL
    return st, en

def word_times(i, words):
    w8 = [len(w) + 2 for w in words]; tot = sum(w8); acc = 0; out = []
    for w in w8: out.append(L[i]['start'] + L[i]['dur'] * 0.9 * acc / tot); acc += w
    return out

def headline(cr, i, t, words, x, y, size, maxw, col=INK, fam=SANS, lh=None, italic_words=(), circle=None, align='l'):
    """word-by-word headline; returns {word_index: (x0,y0,x1,y1)} boxes"""
    times = word_times(i, words); lh = lh or size * 1.18; font(cr, fam, size)
    sp = cr.text_extents(' ')[4] + size * 0.05
    lines, cur, cw = [], [], 0
    for k, w in enumerate(words):
        font(cr, fam, size, italic=k in italic_words); ww = cr.text_extents(w)[4]
        if cur and cw + sp + ww > maxw: lines.append((cur, cw)); cur, cw = [], 0
        cur.append((k, w, ww)); cw += (sp if len(cur) > 1 else 0) + ww
    lines.append((cur, cw)); boxes = {}
    for li, (ln, lw) in enumerate(lines):
        xx = x if align == 'l' else x - lw / 2; yy = y + li * lh
        for k, w, ww in ln:
            a = ease((t - times[k]) / 0.18)
            if a > 0:
                font(cr, fam, size, italic=k in italic_words)
                cr.set_source_rgba(*col, a); cr.move_to(xx, yy + (1 - a) * 16); cr.show_text(w)
            boxes[k] = (xx, yy - size * 0.78, xx + ww, yy + size * 0.22, times[k])
            xx += ww + sp
    return boxes

# ---------- illustrated cards (procedural "photos") ----------
def card_sky(cr, w, h, t):
    cr.set_source(vgrad(0, h, [(0, hexc('5E9ACB')), (0.55, hexc('CFE3E8')), (0.62, hexc('B9D08A')), (1, hexc('5F8A3A'))])); cr.paint()
    r = random.Random(4)
    for k in range(16):
        cx = w * 0.45 + r.uniform(-0.25, 0.25) * w + t * 6; cy = h * 0.28 + r.uniform(-0.1, 0.08) * h
        cr.arc(cx, cy, r.uniform(0.08, 0.16) * w, 0, 6.3); cr.set_source_rgba(1, 0.98, 0.92, 0.85); cr.fill()
    for k in range(9):
        cr.arc(w * (0.05 + k * 0.12), h * 0.62, w * 0.09, 0, 6.3); cr.set_source_rgba(*hexc('3F6B2A'), 0.9); cr.fill()

def card_sunset(cr, w, h, t):
    cr.set_source(vgrad(0, h, [(0, hexc('F7A26B')), (0.5, hexc('F6C8A0')), (1, hexc('E9867A'))])); cr.paint()
    cr.arc(w * 0.5, h * 0.55, w * 0.18, 0, 6.3); cr.set_source_rgba(1, 0.95, 0.8, 0.95); cr.fill()
    cr.move_to(0, h * 0.7)
    for k in range(9): cr.line_to(w * k / 8, h * (0.66 + 0.05 * math.sin(k * 1.7)))
    cr.line_to(w, h); cr.line_to(0, h); cr.close_path(); cr.set_source_rgb(*hexc('5A3A4A')); cr.fill()

def card_meadow(cr, w, h, t):
    cr.set_source(vgrad(0, h, [(0, hexc('6FA0D6')), (0.35, hexc('A8C8E8'))])); cr.paint()
    cr.move_to(0, h * 0.42); cr.curve_to(w * 0.3, h * 0.34, w * 0.7, h * 0.36, w, h * 0.3); cr.line_to(w, h); cr.line_to(0, h); cr.close_path()
    cr.set_source(vgrad(h * 0.3, h, [(0, hexc('7FB04A')), (1, hexc('4E8A2E'))])); cr.fill()
    sx = w * (0.3 + 0.05 * math.sin(t * 1.5)); sy = h * 0.72 - abs(math.sin(t * 6)) * 10
    for dx, dy, rr in ((0, 0, 34), (26, -6, 30), (-24, -4, 28), (40, -26, 18)):
        cr.arc(sx + dx, sy + dy, rr, 0, 6.3); cr.set_source_rgb(0.97, 0.96, 0.93); cr.fill()

def card_melon(cr, w, h, t):
    cr.set_source(vgrad(0, h, [(0, hexc('E9E4DC')), (1, hexc('D7D0C6'))])); cr.paint()
    cr.arc(w * 0.55, h * 0.62, w * 0.32, 0, 6.3); cr.set_source_rgb(*hexc('B5643A')); cr.fill()
    for k, (dx, rot) in enumerate(((-0.08, -0.3), (0.1, 0.25))):
        cr.save(); cr.translate(w * (0.55 + dx), h * 0.6); cr.rotate(rot)
        cr.move_to(-70, 40); cr.line_to(70, 40); cr.line_to(0, -90); cr.close_path(); cr.set_source_rgb(*hexc('E8564A')); cr.fill()
        cr.rectangle(-72, 36, 144, 14); cr.set_source_rgb(*hexc('3F7A3A')); cr.fill(); cr.restore()

def phone(cr, x, y, w, h, pretty, glow=0.0):
    for k2 in range(8):
        rrect(cr, x - k2 * 2 + 6, y - k2 * 2 + 16, w + k2 * 4, h + k2 * 4, w * 0.14 + k2 * 2); cr.set_source_rgba(0, 0, 0, 0.018); cr.fill()
    if pretty:
        rrect(cr, x, y, w, h, w * 0.14); cr.set_source_rgb(*hexc('1C1C22')); cr.fill()
        rrect(cr, x + 12, y + 12, w - 24, h - 24, w * 0.12)
        cr.set_source(vgrad(y, y + h, [(0, hexc('CDBBFF')), (1, hexc('FFD3B6'))])); cr.fill()
        rrect(cr, x + w / 2 - 40, y + 26, 80, 18, 9); cr.set_source_rgb(*hexc('1C1C22')); cr.fill()
        text(cr, 'Hello, Ana', x + 40, y + 120, SANS, w * 0.085, hexc('2A2140'))
        for k, (yy, hh) in enumerate(((150, 160), (330, 70), (420, 70))):
            rrect(cr, x + 34, y + yy, w - 68, hh, 24); cr.set_source_rgba(1, 1, 1, 0.72); cr.fill()
        cr.arc(x + 90, y + 230, 34, 0, 6.3); cr.set_source(vgrad(y + 196, y + 264, [(0, PINK), (1, ORANGE)])); cr.fill()
        bx, by, bw, bh = x + 34, y + h - 130, w - 68, 76
        rrect(cr, bx, by, bw, bh, bh / 2); g = cairo.LinearGradient(bx, 0, bx + bw, 0); g.add_color_stop_rgb(0, *PINK); g.add_color_stop_rgb(1, *ORANGE); cr.set_source(g); cr.fill()
        text(cr, 'Continue', bx + bw / 2, by + 50, SANS, 30, (1, 1, 1), align='c')
    else:
        rrect(cr, x, y, w, h, 18); cr.set_source_rgb(*hexc('6B6B6B')); cr.fill()
        cr.rectangle(x + 14, y + 14, w - 28, h - 28); cr.set_source_rgb(*hexc('DADADA')); cr.fill()
        cr.rectangle(x + 14, y + 14, w - 28, 80); cr.set_source_rgb(*hexc('1E3FB4')); cr.fill()
        text(cr, 'WELCOME ANA', x + 30, y + 68, 'DejaVu Serif', w * 0.07, (1, 1, 0), True)
        for k, (yy, hh) in enumerate(((150, 160), (330, 70), (420, 70))):
            cr.rectangle(x + 30 + k * 6, y + yy, w - 68, hh); cr.set_source_rgb(1, 1, 1); cr.fill_preserve()
            cr.set_source_rgb(0, 0, 0); cr.set_line_width(2); cr.stroke()
        cr.rectangle(x + 80, y + 196, 70, 70); cr.set_source_rgb(*hexc('FF0000')); cr.fill()
        bx, by, bw, bh = x + 30, y + h - 130, w - 60, 76
        cr.rectangle(bx, by, bw, bh); cr.set_source_rgb(*hexc('A0A0A0')); cr.fill_preserve(); cr.set_source_rgb(0, 0, 0); cr.set_line_width(3); cr.stroke()
        text(cr, 'SUBMIT', bx + bw / 2, by + 50, 'DejaVu Serif', 30, (0, 0, 0), True, 'c')

def photo_card(cr, kind, x, y, w, h, t, alpha=1.0, r=46):
    cr.save(); cr.push_group()
    rrect(cr, x, y, w, h, r); cr.clip(); cr.translate(x, y)
    {'sky': card_sky, 'sunset': card_sunset, 'meadow': card_meadow, 'melon': card_melon}[kind](cr, w, h, t)
    cr.pop_group_to_source(); cr.paint_with_alpha(alpha); cr.restore()

def brackets(cr, x, y, w, h, a, col=INK):
    s = 1 + 0.25 * (1 - ease_back(a)); cx, cy = x + w / 2, y + h / 2; w2, h2 = w * s / 2, h * s / 2; L_ = min(w, h) * 0.2; r = 26
    cr.set_source_rgba(*col, clamp(a * 2)); cr.set_line_width(7); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        px, py = cx + sx * w2, cy + sy * h2
        cr.move_to(px, py - sy * L_); cr.line_to(px, py - sy * r)
        cr.move_to(px, py - sy * L_); cr.line_to(px, py); cr.line_to(px - sx * L_, py)
    cr.stroke()

# ---------- pixel art ----------
def pixel_flower():
    r = random.Random(11); px = []
    cx, cy = 16, 11
    for y in range(45, 20, -1):
        x = 16 + (1 if 30 < y < 38 else 0)
        px.append((x, y, r.choice(['6E9A3A', '5C8A30', '4F7A2A']), 0))
    for (lx, ly, ang, ln) in ((11, 33, 0.5, 7), (21, 29, -0.6, 7)):
        for u in range(ln):
            for v in range(-2, 3):
                if abs(v) <= 2 - abs(u - ln / 2) / (ln / 2) * 2 + 0.6:
                    x = round(16 + (lx - 16) * u / ln + v * math.sin(ang)); y = round(ly + (u - ln / 2) * math.sin(ang) * 0.6 + v)
                    px.append((x if lx < 16 else 16 + (x - 16), y, r.choice(['7FB04A', '6E9A3A', '93C25A', '4F7A2A']), 1))
    for y in range(0, 23):
        for x in range(4, 29):
            dx, dy = x - cx, (y - cy) * 1.05; d = math.hypot(dx, dy); a = math.atan2(dy, dx)
            rp = 7.2 + 3.2 * abs(math.cos(6 * a)) + r.uniform(-0.6, 0.6)
            if d <= rp:
                if d < 2.4: c = r.choice(['C9762E', 'B5652A'])
                elif d > rp - 1.6: c = r.choice(['F09A5B', 'E9867A', 'F4B26A'])
                else: c = r.choice(['F7D046', 'F3B93A', 'FBE38A', 'F7D046'])
                px.append((x, y, c, 2 + d / 12))
    order = sorted(range(len(px)), key=lambda k: (px[k][3], -px[k][1] if px[k][3] == 0 else r.random()))
    return [px[k] for k in order]
FLOWER = pixel_flower()

def pixel_eye():
    r = random.Random(5); px = []
    for y in range(-10, 11):
        for x in range(-19, 20):
            e = (x / 19) ** 2 + (y / (10 * (1 - (x / 19) ** 2) ** 0.5 + 0.01)) ** 2 if abs(x) < 19 else 2
            yy = y / 9.5; xx = x / 18.5
            inside = abs(yy) < (1 - xx * xx) * 1.0
            edge = inside and abs(yy) > (1 - xx * xx) * 1.0 - 0.16
            if not inside: continue
            d = math.hypot(x, y * 1.05)
            if edge: c = '1E1E24'
            elif d < 2.6: c = '101014'
            elif d < 6.4: c = r.choice(['3B8C8C', '2F7A7A', '4FA3A0'])
            else: c = r.choice(['FFFFFF', 'F2F2F0'])
            px.append((x, y, c, d))
    for (hx, hy) in ((-2, -2), (-1, -2), (-2, -1)): px.append((hx, hy, 'FFFFFF', 0.1))
    for k, x in enumerate(range(-14, 15, 4)):
        top = -(1 - (x / 18.5) ** 2) * 9.5 - 1
        px.append((x, round(top) - 1, '1E1E24', 9)); px.append((x + (1 if x > 0 else -1), round(top) - 2, '1E1E24', 9.5))
    return sorted(px, key=lambda p: p[3])
EYE = pixel_eye()

def draw_pixels(cr, pix, x0, y0, size, prog, squash=1.0, cy_rows=0):
    n = int(len(pix) * clamp(prog))
    for k in range(n):
        x, y, c, _ = pix[k]
        yy = cy_rows + (y - cy_rows) * squash
        pop = clamp((prog * len(pix) - k) / 6)
        s = size * (0.4 + 0.6 * pop)
        cr.rectangle(x0 + x * size + (size - s) / 2, y0 + yy * size + (size - s) / 2, s, s * max(squash, 0.15))
        cr.set_source_rgb(*hexc(c)); cr.fill()

# ---------- typewriter cards ----------
STACK = [('3B2A3F', -0.10, -70, -40), ('4E7A86', 0.07, 60, -70), ('A9CDB6', -0.05, 90, 40), ('E85D5D', 0.12, -60, 60)]
FRONTS = {
    'card_study': dict(col='F4B6B0', rot=0.03, label='Study on… CASH MACHINES (1995)',
                       body='In 1995, researchers in Japan tested cash-machine screens. The prettier layouts were rated easier to use.',
                       mark='prettier', kind='ellipse'),
    'card_forgive': dict(col='F6D35B', rot=-0.045, label='Users on… FORGIVENESS',
                         body='When something looks good, we forgive its small flaws, and trust it faster.', mark='forgive', kind='underline'),
    'card_test': dict(col='F0901A', rot=0.025, label='Testers on… THE SIGN-UP FORM',
                      body='“It was easy!”', mark='easy!”', kind='burst', note='(after 4 tries)'),
}
CW, CH = 880, 640; CHARS = 27; TSZ = 50; TLH = 66

def card_layout(body):
    return textwrap.wrap(body, CHARS)

def word_box(lines, word):
    for li, ln in enumerate(lines):
        j = ln.find(word)
        if j >= 0: return li, j, len(word)
    return None

def draw_index_card(cr, spec, cx, cy, rot, typed, t_mark, mono_w, big=False, alpha=1.0, idx=0):
    cr.save(); cr.translate(cx, cy); cr.rotate(rot); cr.translate(-CW / 2, -CH / 2)
    for k in range(6):  # soft shadow
        cr.rectangle(-k * 2 + 8, -k * 2 + 14, CW + k * 4, CH + k * 4); cr.set_source_rgba(0, 0, 0, 0.025 * alpha); cr.fill()
    cr.rectangle(0, 0, CW, CH); cr.set_source_rgba(*hexc(spec['col']), alpha); cr.fill()
    dark = spec['col'] in ('3B2A3F', '4E7A86')
    ink = (0.96, 0.94, 0.9) if dark else INK
    text(cr, spec['label'], 50, 70, MONO, 24, ink, alpha=0.85 * alpha)
    lines = card_layout(spec['body']); size = TSZ if not big else 96; lh = TLH if not big else 120
    if big: lines = [spec['body']]
    left = typed
    font(cr, MONO, size); cw = cr.text_extents('M')[4]
    for li, ln in enumerate(lines):
        if left <= 0: break
        s = ln[:left]; left -= len(ln) + 1
        cr.set_source_rgba(*ink, alpha); cr.move_to(70 if not big else 90, 170 + li * lh + (60 if big else 0)); cr.show_text(s)
    # mark around word
    wb = word_box(lines, spec['mark'])
    if wb and t_mark is not None:
        li, j, n = wb; x0 = (70 if not big else 90) + j * cw; x1 = x0 + n * cw; yb = 170 + li * lh + (60 if big else 0)
        cy_ = yb - size * 0.32; prog = ease_io(t_mark / 0.55)
        if spec['kind'] == 'underline':
            stroke(cr, partial(squiggle_pts(x0 - 6, x1 + 6, yb + 16, 6, 5), prog), 5, hexc('B03A2E'), alpha=alpha)
            stroke(cr, partial(squiggle_pts(x0 + 4, x1 - 4, yb + 32, 5, 4), clamp(prog * 1.5 - 0.5)), 4, hexc('B03A2E'), alpha=alpha)
        elif spec['kind'] == 'ellipse':
            stroke(cr, partial(ellipse_pts((x0 + x1) / 2, cy_, (x1 - x0) / 2 + 26, size * 0.72, seed=idx + 3), prog), 5, hexc('C0392B'), alpha=alpha)
        else:
            stroke(cr, partial(burst_pts((x0 + x1) / 2, cy_, (x1 - x0) / 2 + 30, size * 0.85, seed=idx + 5), prog), 4.5, hexc('B03A2E') if not dark else (1, 1, 1), alpha=alpha)
        if spec.get('note') and t_mark > 0.9:
            a = ease((t_mark - 0.9) / 0.3)
            arrow(cr, x1 - 40, yb + 120, x1 - 120, yb + 40, ease_io((t_mark - 0.9) / 0.4), bend=-0.3, w=5, col=INK)
            text(cr, spec['note'], x1 - 10, yb + 190, HAND, 76, INK, True, 'r', a)
    # stamp
    cr.save(); cr.translate(CW - 130, CH - 110); cr.rotate(-0.25 + 0.1 * idx)
    cr.new_path(); cr.arc(0, 0, 64, 0, 6.3); cr.set_line_width(3); cr.set_source_rgba(*ink, 0.35 * alpha); cr.stroke()
    font(cr, MONO, 17, True)
    for k, ch in enumerate('LAWS OF UX · LAWS OF UX · '):
        a = k / 26 * 2 * math.pi; cr.save(); cr.rotate(a); cr.move_to(-5, -42); cr.show_text(ch); cr.restore()
    cr.restore()
    cr.restore()

def scene_cards(cr, i, t, lt):
    cr.set_source_rgb(*CARD_BG); cr.paint()
    order = ['card_study', 'card_forgive', 'card_test']; me = S[i]['scene']; mi = order.index(me)
    cx, cy = W / 2, 980
    for col, rot, dx, dy in STACK:
        draw_index_card(cr, dict(col=col, label='Paul on…'.replace('Paul', 'Notes'), body='', mark='~', kind='x'), cx + dx, cy + dy, rot, 0, None, 0)
    for k in range(mi):  # earlier fronts stay in the pile
        sp = FRONTS[order[k]]; draw_index_card(cr, sp, cx + (k - 0.5) * 40, cy - 30 + k * 20, sp['rot'] - 0.06, 999, 9, 0, big=order[k] == 'card_test', idx=k)
    sp = FRONTS[me]; enter = ease_back(lt / 0.55)
    y = cy + (1 - enter) * 1300; rot = sp['rot'] + (1 - enter) * 0.4
    body = sp['body']; n = len(body)
    span = L[i]['dur'] * (0.35 if me == 'card_test' else 0.92); typed = int(n * clamp((t - L[i]['start']) / span)) if t >= L[i]['start'] else 0
    lines = card_layout(body) if me != 'card_test' else [body]
    # time when the marked word finishes typing
    pos = body.find(sp['mark']) + len(sp['mark']); tm = L[i]['start'] + span * pos / n + 0.1
    draw_index_card(cr, sp, cx, y, rot, typed, (t - tm) if t > tm else None, 0, big=me == 'card_test', idx=mi)
    text(cr, 'AESTHETIC-USABILITY EFFECT', 70, 250, MONO, 26, GREYT, True, spacing=3)
    text(cr, f'0{mi + 1}', W - 70, 250, MONO, 26, GREYT, True, 'r')

# ---------- scenes ----------
def float_xy(x, y, t, ph, amp=14):
    return x + amp * 0.6 * math.sin(t * 0.5 + ph), y + amp * math.sin(t * 0.7 + ph * 1.3)

def scene_dark_phones(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    pw, ph = 380, 760
    for k, (x, pretty) in enumerate(((90, False), (W - 90 - pw, True))):
        a = ease((lt - 0.15 - k * 0.25) / 0.45); fx, fy = float_xy(x, 300, t, k * 2, 10)
        cr.save(); cr.push_group(); phone(cr, fx, fy + (1 - a) * 80, pw, ph, pretty); cr.pop_group_to_source(); cr.paint_with_alpha(a); cr.restore()
    wt = word_times(i, 'Two apps. Same features. Same bugs.'.split())
    # hand-drawn "=" between phones on "Same features"
    p = ease_io((t - wt[2]) / 0.45)
    if p > 0:
        stroke(cr, partial([(W / 2 - 50, 660), (W / 2 + 50, 655)], p), 8, grad=True)
        stroke(cr, partial([(W / 2 - 50, 700), (W / 2 + 50, 696)], clamp(p * 1.6 - 0.6)), 8, grad=True)
    boxes = headline(cr, i, t, 'Two apps. Same features. Same bugs.'.split(), W / 2, 1300, 96, 900, align='c')
    # little bug doodles on both phones at "bugs"
    pb = ease_io((t - wt[5] - 0.1) / 0.5)
    for k, x in enumerate((90 + 300, W - 90 - 80)):
        if pb > 0: bug(cr, x - 110, 600, pb, t, col=(0.12, 0.1, 0.14), s=0.8)

def bug(cr, x, y, prog, t, col=CREAM, s=1.0, ang=0.0):
    cr.save(); cr.translate(x, y); cr.rotate(ang); cr.scale(s, s)
    body = ellipse_pts(0, 0, 26, 36, turns=1.0, seed=8, wob=0.02, start=0)
    stroke(cr, partial(body, prog * 1.5), 5, col)
    if prog > 0.45:
        q = clamp((prog - 0.45) / 0.55)
        stroke(cr, partial(ellipse_pts(0, -50, 16, 14, turns=1, seed=2, wob=0.02, start=0), q * 1.4), 5, col)
        for k, yy in enumerate((-14, 4, 22)):
            wig = 6 * math.sin(t * 14 + k)
            for sgn in (1, -1):
                stroke(cr, partial([(sgn * 24, yy), (sgn * 46, yy - 10 + wig * sgn), (sgn * 56, yy + 8 + wig)], q), 4, col)
        stroke(cr, partial([(-6, -62), (-16, -86), (-26, -92)], q), 4, col); stroke(cr, partial([(6, -62), (16, -86), (26, -92)], q), 4, col)
        stroke(cr, partial([(0, -36), (0, 34)], q), 3, col)
    cr.restore()

def collage(cr, t, lt, layout, appear=0.0):
    for k, (kind, x, y, w, h) in enumerate(layout):
        a = ease((lt - appear - k * 0.09) / 0.45); fx, fy = float_xy(x, y, t, k * 1.7)
        s = 0.88 + 0.12 * a
        cr.save(); cr.translate(fx + w / 2, fy + h / 2); cr.scale(s, s); cr.translate(-w / 2, -h / 2)
        for k2 in range(8):
            rrect(cr, -k2 * 2 + 6, -k2 * 2 + 16, w + k2 * 4, h + k2 * 4, 46 + k2 * 2); cr.set_source_rgba(0, 0, 0, 0.018 * a); cr.fill()
        if kind == 'phone':
            cr.push_group(); phone(cr, 0, 0, w, h, True); cr.pop_group_to_source(); cr.paint_with_alpha(a)
        else: photo_card(cr, kind, 0, 0, w, h, t, a)
        cr.restore()

LAYOUT_A = [('sky', 300, 150, 380, 500), ('melon', 770, 520, 260, 260), ('sunset', -60, 1290, 330, 430), ('meadow', 560, 1500, 420, 470), ('phone', 820, -120, 300, 560)]
LAYOUT_B = [('meadow', -80, 120, 360, 460), ('sky', 700, 1380, 420, 520), ('phone', 640, 160, 330, 660), ('melon', 80, 1480, 300, 300)]

def scene_dark_circle(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    collage(cr, t, lt, LAYOUT_A)
    fx, fy = float_xy(770, 520, t, 1.7); brackets(cr, fx - 50, fy - 50, 360, 360, (lt - 1.0) / 0.4)
    words = 'Yet people swear the beautiful one is easier to use.'.split()
    boxes = headline(cr, i, t, words, 120, 930, 92, 840)
    x0, y0, x1, y1, tw = boxes[4]; p = ease_io((t - tw - 0.25) / 0.6)
    stroke(cr, partial(ellipse_pts((x0 + x1) / 2 + 6, (y0 + y1) / 2, (x1 - x0) / 2 + 40, (y1 - y0) / 2 + 26, seed=2), p), 7, grad=True)

def scene_pixel(cr, i, t, lt, which):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    if which == 'flower':
        size = 19; x0 = W / 2 - 16 * size; y0 = 230
        draw_pixels(cr, FLOWER, x0, y0, size, ease_io((lt - 0.15) / 1.9))
        text(cr, 'One of the Laws of UX: people judge', 110, 1230, SANS, 30, GREYT, alpha=ease((lt - 0.5) / 0.4))
        text(cr, 'attractive things as easier to use.', 110, 1272, SANS, 30, GREYT, alpha=ease((lt - 0.6) / 0.4))
        words = 'That’s the aesthetic- usability effect.'.split()
        boxes = headline(cr, i, t, words, 110, 1420, 112, 880, col=INK, fam=SERIF, lh=122, italic_words=(2, 3))
        x0_, y0_, x1_, y1_, tw = boxes[3]
        stroke(cr, partial(squiggle_pts(x0_, x1_, y1_ + 22, 6, 5), ease_io((t - tw - 0.2) / 0.5)), 5, grad=True)
    else:
        size = 20; cxp, cyp = W / 2, 560
        blink = 0
        bt = lt - 2.1
        if 0 < bt < 0.3: blink = math.sin(bt / 0.3 * math.pi)
        draw_pixels(cr, EYE, cxp, cyp, size, ease_io((lt - 0.1) / 1.4), squash=1 - 0.92 * blink)
        text(cr, 'Behaviour beats opinion.', 110, 1080, SANS, 30, GREYT, alpha=ease((lt - 0.6) / 0.4))
        words = 'So watch what people do, not just what they say.'.split()
        boxes = headline(cr, i, t, words, 110, 1260, 112, 880, col=INK, fam=SERIF, lh=122, italic_words=(4,))
        x0_, y0_, x1_, y1_, tw = boxes[4]
        stroke(cr, partial(ellipse_pts((x0_ + x1_) / 2, (y0_ + y1_) / 2 + 6, (x1_ - x0_) / 2 + 30, 66, seed=6), ease_io((t - tw - 0.15) / 0.55)), 6, grad=True)
        x0b, _, x1b, y1b, twb = boxes[9]
        stroke(cr, partial([(x0b, y1b + 16), (x1b, y1b + 12)], ease_io((t - twb - 0.1) / 0.3)), 4, GREYT)

def scene_dark_bug(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    pw, ph = 470, 940; a = ease(lt / 0.5); fx, fy = float_xy(W / 2 - pw / 2, 760, t, 0.4, 8)
    cr.save(); cr.push_group(); phone(cr, fx, fy + (1 - a) * 60, pw, ph, True); cr.pop_group_to_source(); cr.paint_with_alpha(a); cr.restore()
    words = 'But here’s the catch. Beauty can hide real problems.'.split()
    boxes = headline(cr, i, t, words, 110, 300, 92, 860)
    wt = boxes[8][4]
    pb = ease_io((t - wt + 0.3) / 0.8)
    if pb > 0:
        walk = clamp((t - wt) / 1.6); bx = fx + 150 + walk * 170; by = fy + 560 - walk * 120
        bug(cr, bx, by, pb, t, col=(0.12, 0.1, 0.14), s=1.1, ang=0.9)
        stroke(cr, partial(ellipse_pts(bx, by - 20, 120, 120, seed=9), ease_io((t - wt - 0.5) / 0.6)), 7, grad=True)
    x0, y0, x1, y1, tw = boxes[8]
    stroke(cr, partial(squiggle_pts(x0, x1, y1 + 20, 6, 6), ease_io((t - tw - 0.15) / 0.5)), 6, grad=True)

def scene_dark_final(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    collage(cr, t, lt, LAYOUT_B)
    fx, fy = float_xy(640, 160, t, 2 * 1.7); brackets(cr, fx - 40, fy - 40, 410, 740, (lt - 0.8) / 0.4)
    words = 'Make it beautiful. Then make sure it works.'.split()
    boxes = headline(cr, i, t, words, 110, 1000, 96, 860)
    x0, y0, x1, y1, tw = boxes[7]; p = ease_io((t - tw - 0.2) / 0.6)
    stroke(cr, partial(ellipse_pts((x0 + x1) / 2 + 6, (y0 + y1) / 2, (x1 - x0) / 2 + 40, (y1 - y0) / 2 + 28, seed=4), p), 7, grad=True)
    x0b, y0b, x1b, y1b, twb = boxes[2]
    stroke(cr, partial(squiggle_pts(x0b, x1b - 20, y1b + 18, 5, 5), ease_io((t - twb - 0.1) / 0.45)), 5, grad=True)
    a = ease((t - (L[i]['start'] + L[i]['dur'] + 0.2)) / 0.5)
    text(cr, 'AESTHETIC-USABILITY EFFECT  ·  LAWS OF UX', 110, 1335, MONO, 24, GREYT, True, 'l', a, spacing=2)

def scene_end(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    a = ease_back(lt / 0.55); r = 170 * (0.6 + 0.4 * a)
    cr.push_group(); avatar(cr, W / 2, 620, r, ring=10); cr.pop_group_to_source(); cr.paint_with_alpha(clamp(lt / 0.3))
    words = 'Follow me for more such informative content.'.split()
    boxes = headline(cr, i, t, words, W / 2, 1020, 84, 880, col=INK, align='c')
    x0, y0, x1, y1, tw = boxes[0]
    stroke(cr, partial(ellipse_pts((x0 + x1) / 2 + 4, (y0 + y1) / 2, (x1 - x0) / 2 + 36, (y1 - y0) / 2 + 26, seed=12), ease_io((t - tw - 0.35) / 0.6)), 7, grad=True)
    for k, (lab, url) in enumerate((('IG', 'instagram.com/shubhsig'), ('X', 'twitter.com/shubhstwt'))):
        aa = ease((lt - 1.1 - k * 0.2) / 0.4); y = 1330 + k * 96 + (1 - aa) * 20
        rrect(cr, W / 2 - 330, y - 58, 660, 82, 41); cr.set_source_rgba(1, 1, 1, aa); cr.fill()
        cr.set_line_width(2.5); rrect(cr, W / 2 - 330, y - 58, 660, 82, 41); cr.set_source_rgba(*INK, 0.15 * aa); cr.stroke()
        text(cr, lab, W / 2 - 290, y - 4, MONO, 24, GREYT, True, alpha=aa)
        text(cr, url, W / 2 + 25, y - 2, SANS, 36, INK, align='c', alpha=aa)

def draw_scene(cr, i, t):
    st, en = scene_span(i); lt = t - st; sc = S[i]['scene']
    if sc == 'dark_phones': scene_dark_phones(cr, i, t, lt)
    elif sc == 'dark_circle': scene_dark_circle(cr, i, t, lt)
    elif sc == 'pixel_flower': scene_pixel(cr, i, t, lt, 'flower')
    elif sc == 'pixel_eye': scene_pixel(cr, i, t, lt, 'eye')
    elif sc.startswith('card_'): scene_cards(cr, i, t, lt)
    elif sc == 'dark_bug': scene_dark_bug(cr, i, t, lt)
    elif sc == 'dark_final': scene_dark_final(cr, i, t, lt)
    elif sc == 'end': scene_end(cr, i, t, lt)

def scene_at(t):
    i = 0
    for k in range(len(L)):
        if t >= scene_span(k)[0]: i = k
    return i

def draw_frame(cr, t):
    i = scene_at(t); st, _ = scene_span(i)
    draw_scene(cr, i, t)
    same_cards = i > 0 and S[i]['scene'].startswith('card_') and S[i - 1]['scene'].startswith('card_')
    if i > 0 and t - st < XF and not same_cards:
        cr.push_group(); draw_scene(cr, i - 1, t); cr.pop_group_to_source(); cr.paint_with_alpha(1 - ease_io((t - st) / XF))
    if S[i]['scene'] != 'end': badge(cr, ease(t / 0.4) if t < 0.4 else 1.0)
    elif t - st < XF: badge(cr, 1 - ease_io((t - st) / XF))

def render_scene(i):
    st, en = scene_span(i); f0, f1 = round(st * FPS), round(en * FPS)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    tmp = f'scenes/s{i:02d}.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        draw_frame(cr, f / FPS); surf.flush(); p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, f'scenes/s{i:02d}.mp4')
    return f1 - f0

if __name__ == '__main__':
    os.makedirs('scenes', exist_ok=True); os.makedirs('frames', exist_ok=True)
    if '--still' in sys.argv:
        for ts in sys.argv[sys.argv.index('--still') + 1:]:
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
            draw_frame(cr, float(ts)); surf.write_to_png(f'frames/still_{ts}.png')
    else:
        for i in ([int(a) for a in sys.argv[1:]] or range(len(S))): print(i, render_scene(i), flush=True)
