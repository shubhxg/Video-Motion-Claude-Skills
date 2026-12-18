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

# (no on-screen name badge: branding appears only on the end card)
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

def headline(cr, i, t, words, x, y, size, maxw, col=INK, fam=SANS, lh=None, italic_words=(), circle=None, align='l', bottom=None):
    """word-by-word headline; returns {word_index: (x0,y0,x1,y1)} boxes"""
    times = word_times(i, words); lh = lh or size * 1.18; font(cr, fam, size)
    sp = cr.text_extents(' ')[4] + size * 0.05
    lines, cur, cw = [], [], 0
    for k, w in enumerate(words):
        font(cr, fam, size, italic=k in italic_words); ww = cr.text_extents(w)[4]
        if cur and cw + sp + ww > maxw: lines.append((cur, cw)); cur, cw = [], 0
        cur.append((k, w, ww)); cw += (sp if len(cur) > 1 else 0) + ww
    lines.append((cur, cw)); boxes = {}
    if bottom is not None: y = bottom - (len(lines) - 1) * lh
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
CW, CH = 800, 600; CHARS = 26; TSZ = 46; TLH = 62

def card_layout(body):
    return [ln for para in body.split('\n') for ln in textwrap.wrap(para, CHARS)]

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
            arrow(cr, x1 + 70, yb + 105, x1 + 10, yb + 30, ease_io((t_mark - 0.9) / 0.4), bend=-0.3, w=5, col=INK)
            text(cr, spec['note'], x1 + 50, yb + 175, HAND, 72, INK, True, 'l', a)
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

def scene_end(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    a = ease_back(lt / 0.55); r = 150 * (0.6 + 0.4 * a)
    cr.push_group(); avatar(cr, CX, 560, r, ring=10); cr.pop_group_to_source(); cr.paint_with_alpha(clamp(lt / 0.3))
    words = 'Follow me for more such informative content.'.split()
    boxes = headline(cr, i, t, words, CX, 900, 76, SAFE_R - SAFE_L - 40, col=INK, align='c')
    x0, y0, x1, y1, tw = boxes[0]
    stroke(cr, partial(ellipse_pts((x0 + x1) / 2 + 4, (y0 + y1) / 2, (x1 - x0) / 2 + 32, (y1 - y0) / 2 + 24, seed=12), ease_io((t - tw - 0.35) / 0.6)), 7, grad=True)
    for k, (lab, url) in enumerate((('IG', 'instagram.com/shubhsig'), ('X', 'twitter.com/shubhstwt'))):
        aa = ease((lt - 1.1 - k * 0.2) / 0.4); y = 1230 + k * 96 + (1 - aa) * 20
        rrect(cr, CX - 300, y - 58, 600, 82, 41); cr.set_source_rgba(1, 1, 1, aa); cr.fill()
        cr.set_line_width(2.5); rrect(cr, CX - 300, y - 58, 600, 82, 41); cr.set_source_rgba(*INK, 0.15 * aa); cr.stroke()
        text(cr, lab, CX - 262, y - 4, MONO, 24, GREYT, True, alpha=aa)
        text(cr, url, CX + 25, y - 2, SANS, 34, INK, align='c', alpha=aa)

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


# ======================= CHOICE OVERLOAD scenes =======================
PASTELS = ['F4B6B0', 'F6D35B', 'A9CDB6', 'B9C8F2', 'F7C6D9', 'FFD9A0', 'CDBBFF', 'BDE8D0']

def tile(cr, x, y, w, h, col, a=1.0, r=18, hi=False):
    for k in range(5):
        rrect(cr, x - k + 3, y - k + 8, w + 2 * k, h + 2 * k, r + k); cr.set_source_rgba(0, 0, 0, 0.02 * a); cr.fill()
    rrect(cr, x, y, w, h, r); cr.set_source_rgba(1, 1, 1, a); cr.fill()
    rrect(cr, x + 10, y + 10, w - 20, h * 0.48, r - 6); cr.set_source_rgba(*hexc(col), a); cr.fill()
    rrect(cr, x + 12, y + h * 0.64, (w - 24) * 0.8, 10, 5); cr.set_source_rgba(*INK, 0.25 * a); cr.fill()
    rrect(cr, x + 12, y + h * 0.64 + 20, (w - 24) * 0.45, 10, 5); cr.set_source_rgba(*INK, 0.15 * a); cr.fill()

def mark_word(cr, boxes, k, t, kind='circle', delay=0.2, dur=0.55, seed=1, k2=None):
    x0, y0, x1, y1, tw = boxes[k]
    if k2 is not None: x1 = boxes[k2][2]
    p = ease_io((t - tw - delay) / dur)
    if kind == 'circle':
        stroke(cr, partial(ellipse_pts((x0 + x1) / 2 + 4, (y0 + y1) / 2, (x1 - x0) / 2 + 34, (y1 - y0) / 2 + 24, seed=seed), p), 7, grad=True)
    else:
        stroke(cr, partial(squiggle_pts(x0, x1, y1 + 4, 6, max(3, int((x1 - x0) / 45))), p), 6, grad=True)

def HEAD(i): return S[i]['head'].split()

def scene_menu(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    r = random.Random(3); cols, rows = 5, 6; tw_, th_ = 176, 132; gx = (W - cols * tw_) / (cols + 1)
    k = 0
    for rr in range(rows):
        for c in range(cols):
            a = ease((lt - 0.1 - k * 0.045) / 0.25)
            if a > 0:
                fx, fy = float_xy(gx + c * (tw_ + gx), 230 + rr * (th_ + 26), t, k * 0.7, 5)
                tile(cr, fx, fy + (1 - a) * 30, tw_, th_, PASTELS[(k * 3) % 8], a)
            k += 1
    # cursor wandering
    cx = 540 + 300 * math.sin(lt * 1.7); cy = 700 + 260 * math.sin(lt * 1.1 + 1)
    if lt > 1.0:
        cr.move_to(cx, cy); cr.line_to(cx, cy + 56); cr.line_to(cx + 15, cy + 42); cr.line_to(cx + 34, cy + 40); cr.close_path()
        cr.set_source_rgb(*INK); cr.fill_preserve(); cr.set_source_rgb(1, 1, 1); cr.set_line_width(3); cr.stroke()
    b = headline(cr, i, t, HEAD(i), 90, 1400, 88, 900)
    mark_word(cr, b, 11, t, 'circle', seed=4)

def pixel_brain():
    r = random.Random(7); px = []
    for y in range(-11, 12):
        for x in range(-16, 17):
            inside = (x / 16) ** 2 + (y / 11.5) ** 2 <= 1 and not (y > 7 and abs(x) > 6)
            if y >= 9 and -3 <= x <= 3: inside = True  # stem
            if not inside: continue
            edge = (x / 16) ** 2 + (y / 11.5) ** 2 > 0.82
            fold = (abs(math.sin(x * 0.55 + y * 0.35)) < 0.22) or x == 0
            c = 'B5466B' if edge else ('C9587E' if fold else r.choice(['F28DAF', 'F49CB9', 'EE80A5']))
            px.append((x, y, c, math.hypot(x, y)))
    return sorted(px, key=lambda p: p[3])
BRAIN = pixel_brain()

def scene_pixel_brain(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    size = 22; cx, cy = W / 2, 620
    shake = 3 * math.sin(lt * 40) if lt > 2.2 else 0
    draw_pixels(cr, BRAIN, cx + shake, cy, size, ease_io((lt - 0.1) / 1.6))
    # overflowing option sparks
    r = random.Random(2)
    for k in range(14):
        st_ = 1.3 + k * 0.12; p = clamp((lt - st_) / 1.2)
        if p <= 0: continue
        ang = r.uniform(-2.6, -0.5); d = 300 + 160 * ease(p)
        x, y = cx + math.cos(ang) * d, cy + math.sin(ang) * d * 0.8
        s = 22 * (1 - 0.3 * p); cr.rectangle(x - s / 2, y - s / 2, s, s); cr.set_source_rgba(*hexc(PASTELS[k % 8]), 1 - p * 0.6); cr.fill()
    text(cr, 'Too many options, too little brain.', 110, 1130, SANS, 30, GREYT, alpha=ease((lt - 0.6) / 0.4))
    b = headline(cr, i, t, HEAD(i), 110, 1290, 104, 880, col=INK, fam=SERIF, lh=116, italic_words=(1, 2, 6, 7, 8))
    b2 = dict(b); b2[2] = (b[1][0],) + tuple(b[2][1:])
    mark_word(cr, b2, 2, t, 'under', seed=2)
    mark_word(cr, b, 6, t, 'circle', seed=6)

FRONTS = {
    'card_toffler': dict(col='F4B6B0', rot=0.03, label='Book on… FUTURE SHOCK (1970)',
                         body='Alvin Toffler named the idea in his 1970 book, Future Shock.', mark='Future Shock.', kind='ellipse'),
    'card_jam': dict(col='F6D35B', rot=-0.045, label='Study on… JAM TASTING (2000)',
                     body='24 jams: 3% bought.\n6 jams: 30% bought.', mark='30%', kind='burst', note='(10x more!)'),
    'card_compare': dict(col='A9CDB6', rot=0.025, label='Tip on… COMPARING',
                         body='When choices matter, show them side by side, like pricing tiers.', mark='side by side,', kind='underline'),
}

def scene_cards(cr, i, t, lt):
    cr.set_source_rgb(*CARD_BG); cr.paint()
    order = ['card_toffler', 'card_jam', 'card_compare']; me = S[i]['scene']; mi = order.index(me)
    cx, cy = W / 2, 980
    for col, rot, dx, dy in STACK:
        draw_index_card(cr, dict(col=col, label='Notes on…', body='', mark='~', kind='x'), cx + dx, cy + dy, rot, 0, None, 0)
    for k in range(mi):
        sp = FRONTS[order[k]]; draw_index_card(cr, sp, cx + (k - 0.5) * 40, cy - 30 + k * 20, sp['rot'] - 0.06, 999, 9, 0, idx=k)
    sp = FRONTS[me]; enter = ease_back(lt / 0.55)
    y = cy + (1 - enter) * 1300; rot = sp['rot'] + (1 - enter) * 0.4
    body = sp['body']; n = len(body); span = L[i]['dur'] * 0.92
    typed = int(n * clamp((t - L[i]['start']) / span)) if t >= L[i]['start'] else 0
    pos = body.find(sp['mark']) + len(sp['mark']); tm = L[i]['start'] + span * pos / n + 0.1
    draw_index_card(cr, sp, cx, y, rot, typed, (t - tm) if t > tm else None, 0, idx=mi)
    text(cr, 'CHOICE OVERLOAD', 70, 250, MONO, 26, GREYT, True, spacing=3)
    text(cr, f'0{mi + 1}', W - 70, 250, MONO, 26, GREYT, True, 'r')

def qmark(cr, x, y, s, p, rot=0.0):
    cr.save(); cr.translate(x, y); cr.rotate(rot); cr.scale(s, s)
    pts = [(-18, -30), (-14, -44), (0, -50), (16, -44), (18, -28), (8, -16), (0, -8), (0, 8)]
    stroke(cr, partial(pts, p * 1.2), 7 / s, INK)
    if p > 0.85: cr.new_path(); cr.arc(0, 26, 5, 0, 6.3); cr.set_source_rgb(*INK); cr.fill()
    cr.restore()

def scene_overwhelm(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    r = random.Random(9); n = 34
    for k in range(n):
        a = ease((lt - k * 0.05) / 0.3)
        if a <= 0: continue
        x = r.uniform(40, W - 220); y = r.uniform(240, 950); rot = r.uniform(-0.25, 0.25)
        fx, fy = float_xy(x, y, t, k, 8)
        cr.save(); cr.translate(fx + 80, fy + 60); cr.rotate(rot); tile(cr, -80, -60, 160, 120, PASTELS[k % 8], a); cr.restore()
    # tangled scribble on top
    sc = [(540 + 260 * math.sin(u * 0.37) * math.cos(u * 0.11), 620 + 220 * math.sin(u * 0.29 + 1)) for u in [k * 0.9 for k in range(140)]]
    stroke(cr, partial(sc, ease_io((lt - 1.4) / 1.6)), 6, grad=True)
    for k, (x, y, rr) in enumerate(((200, 330, -0.2), (880, 420, 0.25), (300, 880, 0.15), (820, 900, -0.1))):
        qmark(cr, x, y, 1.3, ease_io((lt - 2.0 - k * 0.25) / 0.4), rr)
    b = headline(cr, i, t, HEAD(i), 90, 1220, 84, 900)
    mark_word(cr, b, 10, t, 'circle', seed=5)
    mark_word(cr, b, 1, t, 'under', delay=0.1, dur=0.4)

def scene_feature(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    cw = 290; gap = 30; x0 = (W - 3 * cw - 2 * gap) / 2
    for j, (name, price) in enumerate((('Basic', '$9'), ('Pro', '$19'), ('Team', '$39'))):
        mid = j == 1; a = ease((lt - j * 0.1) / 0.35)
        x = x0 + j * (cw + gap); y = 330 if not mid else 270; h = 560 if not mid else 680
        fx, fy = float_xy(x, y, t, j, 5)
        for k in range(6):
            rrect(cr, fx - k + 4, fy - k + 12, cw + 2 * k, h + 2 * k, 26 + k); cr.set_source_rgba(0, 0, 0, 0.02 * a); cr.fill()
        rrect(cr, fx, fy, cw, h, 26); cr.set_source_rgba(1, 1, 1, a); cr.fill()
        if mid:
            g = cairo.LinearGradient(fx, 0, fx + cw, 0); g.add_color_stop_rgba(0, *PINK, a); g.add_color_stop_rgba(1, *ORANGE, a)
            cr.set_line_width(6); rrect(cr, fx, fy, cw, h, 26); cr.set_source(g); cr.stroke()
            rrect(cr, fx + cw / 2 - 90, fy - 24, 180, 48, 24); cr.set_source(g); cr.fill()
            text(cr, 'BEST PICK', fx + cw / 2, fy + 9, MONO, 22, (1, 1, 1), True, 'c', a, spacing=2)
        text(cr, name, fx + cw / 2, fy + 100, SANS, 38, INK, align='c', alpha=a)
        text(cr, price, fx + cw / 2, fy + 210, SANS, 78, INK if mid else GREYT, align='c', alpha=a)
        for k in range(4):
            rrect(cr, fx + 30, fy + 270 + k * 46, cw - 60, 12, 6); cr.set_source_rgba(*INK, 0.12 * a); cr.fill()
    # search + filter chips
    a = ease((lt - 0.6) / 0.4); y = 1010
    rrect(cr, 90, y, 520, 76, 38); cr.set_source_rgba(1, 1, 1, a); cr.fill_preserve(); cr.set_source_rgba(*INK, 0.2 * a); cr.set_line_width(2.5); cr.stroke()
    cr.new_path(); cr.arc(135, y + 36, 14, 0, 6.3); cr.set_source_rgba(*GREYT, a); cr.set_line_width(4); cr.stroke()
    stroke(cr, [(145, y + 46), (158, y + 59)], 4, GREYT, alpha=a)
    text(cr, 'Search plans…', 175, y + 48, SANS, 30, GREYT, alpha=a)
    for k, lab in enumerate(('Monthly', 'Teams')):
        xx = 640 + k * 180; rrect(cr, xx, y + 6, 165, 64, 32); cr.set_source_rgba(*INK, 0.08 * a); cr.fill()
        text(cr, lab, xx + 82, y + 48, SANS, 28, INK, align='c', alpha=a)
    b = headline(cr, i, t, HEAD(i), 90, 1300, 88, 900)
    mark_word(cr, b, 1, t, 'circle', seed=3)
    mark_word(cr, b, 6, t, 'under', delay=0.1, dur=0.4, k2=8)

def scene_final(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    cols, rows = 5, 4; tw_, th_ = 176, 132; gx = (W - cols * tw_) / (cols + 1)
    keep = {(1, 1), (1, 2), (1, 3)}; k = 0
    for rr in range(rows):
        for c in range(cols):
            x = gx + c * (tw_ + gx); y = 260 + rr * (th_ + 26)
            if (rr, c) in keep:
                p = ease_io((lt - 0.9) / 0.8); j = c - 1; bw, bh = 270, 340
                tx_ = (W - 3 * bw - 2 * 40) / 2 + j * (bw + 40); ty_ = 420
                fx, fy = float_xy(x + (tx_ - x) * p, y + (ty_ - y) * p, t, j, 4 * p)
                tile(cr, fx, fy, tw_ + (bw - tw_) * p, th_ + (bh - th_) * p, PASTELS[k % 8])
            else:
                a = 1 - ease((lt - 0.2 - k * 0.03) / 0.3)
                if a > 0: tile(cr, x, y + (1 - a) * -20, tw_, th_, PASTELS[k % 8], a)
            k += 1
    b = headline(cr, i, t, HEAD(i), 90, 1200, 104, 900)
    mark_word(cr, b, 2, t, 'circle', seed=4)
    mark_word(cr, b, 0, t, 'under', delay=0.1, dur=0.4)
    a = ease((t - (L[i]['start'] + L[i]['dur'] + 0.2)) / 0.5)
    text(cr, 'CHOICE OVERLOAD  ·  LAWS OF UX', 90, 1600, MONO, 24, GREYT, True, 'l', a, spacing=2)

def draw_scene(cr, i, t):
    st, en = scene_span(i); lt = t - st; sc = S[i]['scene']
    if sc.startswith('card_'): scene_cards(cr, i, t, lt)
    elif sc == 'end': scene_end(cr, i, t, lt)
    else: globals()['scene_' + sc](cr, i, t, lt)


# ======================= FEATURE CREEP scenes =======================
# Instagram safe zone (1080x1920): text and key visuals stay inside it.
SAFE_L, SAFE_R, SAFE_T, SAFE_B = 100, 900, 270, 1480
CX = (SAFE_L + SAFE_R) / 2
STACK = [('3B2A3F', -0.10, -50, -30), ('4E7A86', 0.07, 45, -50), ('A9CDB6', -0.05, 55, 30), ('E85D5D', 0.12, -45, 45)]
import pixel as PX
_PTEXT_RAW = PX.ptext   # clipped duplicate labels (split block) bypass the layout lint
GROUND = 1440
RED_ = hexc('C8323A'); GRN = hexc('3F9E4A')

def HEAD(i): return S[i]['head'].split()

def say_times(i):
    w = S[i]['say'].split(); wt = [len(x) + 2 for x in w]; tot = sum(wt); acc = 0; out = []
    for x in wt: out.append(L[i]['start'] + L[i]['dur'] * 0.9 * acc / tot); acc += x
    return w, out

def say_at(i, word):
    w, ts = say_times(i)
    for k, x in enumerate(w):
        if x.strip('.,?!').lower().startswith(word.lower()): return ts[k]
    return L[i]['start']

def marks(cr, i, t, b, seed=3):
    for k, m in enumerate(S[i]['mk']):
        if m in b: mark_word(cr, b, m, t, 'circle' if k == 0 else 'under', seed=seed + k)

def ground(cr, y=GROUND):
    cr.set_source_rgba(*INK, 0.9); cr.set_line_width(2.5); cr.move_to(40, y); cr.line_to(W - 40, y); cr.stroke()
    for k in range(26):
        x = 50 + k * 40; cr.move_to(x, y + 2); cr.line_to(x - 18, y + 22); cr.set_source_rgba(*INK, 0.22); cr.stroke()

# ---------- schedule (shared with mix.py) ----------
T_LIFT = 1.0; T_HOVER = 2.6
ATTACH = []   # (t_arrive, icon, dx, dy, from_x)
def _sched():
    r = random.Random(5)
    keyed = [('moon', say_at(1, 'Dark')), ('spark', say_at(1, 'AI')), ('plug', say_at(1, 'Integrations')), ('chart', say_at(1, 'dashboard'))]
    t0, t1 = L[1]['start'] + 0.35, L[1]['start'] + L[1]['dur'] + 0.2
    times = sorted([t0 + (t1 - t0) * k / 22 for k in range(23)])
    # replace nearest slots with keyed arrivals
    icons = [PX.ICON_ORDER[(k * 5) % len(PX.ICON_ORDER)] for k in range(23)]
    for name, tk in keyed:
        j = min(range(23), key=lambda k: abs(times[k] - tk)); times[j] = tk + 0.25; icons[j] = name
    slots = []
    for ring in range(4):
        n = 6 + ring * 2
        for k in range(n):
            a = (k + 0.5 * ring) / n * 2 * math.pi
            slots.append((math.cos(a) * (150 + ring * 60), math.sin(a) * (200 + ring * 55) * 0.6))
    r.shuffle(slots)
    for k in range(23):
        dx, dy = slots[k]
        ATTACH.append((times[k], icons[k], dx, dy, r.uniform(80, W - 80)))
    ATTACH.sort()
_sched()
T_STALL = L[2]['start'] + 0.15
T_CRASH = T_STALL + 0.85
CHART_T = [a for a in ATTACH if a[1] == 'chart'][0]

def n_attached(t): return sum(1 for a in ATTACH if a[0] <= t)

# churn
CHURN0 = L[5]['start'] - 0.2
CUST = [(CHURN0 + k * 0.45, k) for k in range(4)]
WALK = 0.8; PAUSE = 0.4
def cust_exit(k): return CUST[k][0] + 2 * WALK + PAUSE
# knife
T_SWISS = L[6]['start'] + 0.45; T_SLICE = say_at(6, 'Solve') - 0.1
# levelup
T_SHIP = say_at(7, 'Ship'); T_LISTEN = say_at(7, 'Listen'); T_EARN = say_at(7, 'earn')
T_LVL = T_EARN + 0.55

def features_at(t):
    if t < L[1]['start']: return 1
    if t < L[6]['start']: return 1 + n_attached(t)
    if t < T_SLICE + 0.2: return 24
    if t < T_LVL: return 1
    return 2

def hearts_at(t):
    if t < CHURN0: return 5
    if t < L[7]['start']: return 5 - sum(1 for k in range(4) if t >= cust_exit(k) - 0.1)
    return min(5, 1 + max(0, int((t - L[7]['start'] - 0.3) / 0.35)))

def heart_x(k): return SAFE_L + 24 + k * 60

def hud(cr, t, alpha=1.0):
    n = features_at(t); col = INK if n <= 2 else RED_
    ptext = PX.ptext
    ptext(cr, 'FEATURES', SAFE_R - 2 * 36 - 22, 290, 4, hexc('8A8A8A'), 'r', alpha, shadow=False)
    ptext(cr, '%02d' % n, SAFE_R, 278, 6, col, 'r', alpha)
    h = hearts_at(t)
    for k in range(5):
        x = heart_x(k)
        g = PX.HEART if k < h else PX.HEART_BROKEN
        PX.draw_sprite(cr, g, {'R': 'E8565A' if k < h else 'C9C3BB'}, x, 300, 6, outline=True, alpha=alpha)

def flame(cr, x, y, t, scale=1.0, cell=12):
    fr = PX.FLAME[int(t * 14) % 2]
    PX.draw_sprite(cr, fr, PX.FLAME_PAL, x, y, cell * scale, outline=False, anchor='c')

def smoke(cr, x, y, t, t0, n=10, seed=1):
    r = random.Random(seed)
    for k in range(n):
        st = t0 + k * 0.06; p = (t - st) / 1.2
        if not 0 < p < 1: continue
        dx = r.choice((-1, 1)) * (40 + 200 * ease(p)) * r.uniform(0.4, 1); s = 26 * (1 - p) + 10
        cr.rectangle(x + dx - s / 2, y - 20 * p - s / 2, s, s); cr.set_source_rgba(0.75, 0.73, 0.7, 0.8 * (1 - p)); cr.fill()

def scene_rocket(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint(); ground(cr)
    # launch pad
    rrect(cr, CX - 160, GROUND - 26, 320, 26, 6); cr.set_source_rgb(*hexc('D9D4C8')); cr.fill_preserve(); cr.set_source_rgb(*INK); cr.set_line_width(2.5); cr.stroke()
    cell = 17; rh = len(PX.ROCKET) * cell
    na = n_attached(t)
    if t < T_LIFT: ry = GROUND - 26 - rh / 2
    else:
        p = ease_io((t - T_LIFT) / (T_HOVER - T_LIFT)); ry = (GROUND - 26 - rh / 2) + (930 - (GROUND - 26 - rh / 2)) * p
    ry += 14 * math.sin(t * 2.2) * (1 if t > T_HOVER else 0)
    ry += na * 9                                   # sinking under weight
    wob = 0.012 * na * math.sin(t * 9)
    rx = CX
    if t > T_STALL:
        u = t - T_STALL; ry0 = ry
        ry = min(GROUND - 120, ry0 + 0.5 * 2600 * u * u); wob = 0.35 * min(1, u / 0.8)
    crashed = t >= T_CRASH
    if not crashed:
        if t > T_LIFT - 0.2: flame(cr, rx, ry + rh / 2 + 40, t, max(0.35, 1.0 - na * 0.03) if t < T_STALL else 0.25)
        smoke(cr, rx, GROUND - 30, t, T_LIFT - 0.1, 16, 2)
        cr.save(); cr.translate(rx, ry); cr.rotate(wob)
        PX.draw_sprite(cr, PX.ROCKET, PX.ROCKET_PAL, 0, 0, cell)
        for (ta, name, dx, dy, fx) in ATTACH:
            if ta - 0.55 > t: continue
            g, pal = PX.ICONS[name]
            if t < ta:   # flying in from above
                p = ease_io(1 - (ta - t) / 0.55); ox = -rx - 120 if fx < CX else W - rx + 120
                sx = ox * (1 - p) + dx * p; sy = (dy + 260) * (1 - p) + dy * p
                PX.draw_sprite(cr, g, pal, sx, sy, 9)
            else:
                pop = 1 + 0.35 * max(0, 1 - (t - ta) / 0.15)
                stroke(cr, [(0, 0 + dy * 0.2), (dx * 0.8, dy * 0.85)], 3, hexc('9A958A'))
                PX.draw_sprite(cr, g, pal, dx, dy, 9 * pop)
        cr.restore()
    else:
        # wreck + explosion
        u = t - T_CRASH; r = random.Random(3)
        for k in range(46):
            ang = r.uniform(-math.pi, 0); sp = r.uniform(350, 1100)
            x = rx + math.cos(ang) * sp * u; y = GROUND - 60 + math.sin(ang) * sp * u + 0.5 * 2200 * u * u
            y = min(y, GROUND - 8); s = r.choice((14, 18, 24)) * max(0.3, 1 - u * 0.5)
            cr.rectangle(x - s / 2, y - s / 2, s, s); cr.set_source_rgb(*hexc(r.choice(['FF8A3D', 'FFE066', 'E8565A', 'F6F2E9', '8A8F99']))); cr.fill()
        for k, (ta, name, dx, dy, fx) in enumerate(ATTACH):
            ang = r.uniform(-math.pi * 0.95, -math.pi * 0.05); sp = r.uniform(400, 1000)
            x = rx + dx * 0.3 + math.cos(ang) * sp * u; y = GROUND - 100 + math.sin(ang) * sp * u + 0.5 * 2400 * u * u
            y = min(y, GROUND - 38); g, pal = PX.ICONS[name]
            cr.save(); cr.translate(x, y); cr.rotate((u * 6 + k) * (1 if y < GROUND - 40 else 0) + k)
            PX.draw_sprite(cr, g, pal, 0, 0, 9); cr.restore()
        cr.save(); cr.translate(rx + 60, GROUND - 60); cr.rotate(1.35)
        PX.draw_sprite(cr, PX.ROCKET, {**PX.ROCKET_PAL, 'W': 'BDB6A8', 'R': '8E3B3D'}, 0, 0, cell); cr.restore()
        if u > 0.35 and int((u - 0.35) * 6) % 2 == 0 or u > 1.3:
            PX.ptext(cr, 'MISSION FAILED', CX, 700, 9, RED_, 'c')
    if not crashed and t >= T_LIFT + 0.3 and t < L[1]['start']:
        a = ease((t - T_LIFT - 0.3) / 0.4)
        text(cr, 'MVP', rx + 150, ry + 20, HAND, 64, INK, True, 'l', a)
        arrow(cr, rx + 145, ry + 6, rx + 70, ry - 20, ease_io((t - T_LIFT - 0.3) / 0.4), bend=0.3, w=5, col=INK)
    # "nobody asked for this" note on the chart icon
    tc = CHART_T[0]
    if tc - 0.1 < t < T_STALL:
        x = rx + CHART_T[2]; y = ry + CHART_T[3]; p = ease_io((t - tc - 0.15) / 0.45)
        ty_ = 640
        arrow(cr, CX + (-120 if x < CX else 120), ty_ + 25, x, y - 50, p, bend=0.25, w=5, col=RED_)
        text(cr, 'nobody asked for this', CX, ty_, HAND, 60, RED_, True, 'c', ease((t - tc - 0.4) / 0.3))
    hud(cr, t)
    b = headline(cr, i, t, HEAD(i), SAFE_L, 450, 76, SAFE_R - SAFE_L)
    marks(cr, i, t, b)

# ---------- Pendo card ----------
FRONTS = {'card_pendo': dict(col='F6D35B', rot=0.03, label='Report on\u2026 FEATURE ADOPTION (PENDO, 2019)',
          body='615 products studied.\n80% of features: rarely or never used.', mark='80%', kind='burst', note='(4 in 5!)')}

def scene_cards(cr, i, t, lt):
    cr.set_source_rgb(*CARD_BG); cr.paint()
    cx, cy = CX, 860
    for col, rot, dx, dy in STACK:
        draw_index_card(cr, dict(col=col, label='', body='', mark='~', kind='x'), cx + dx, cy + dy, rot, 0, None, 0)
    me = S[i]['scene']; sp = FRONTS[me]; enter = ease_back(lt / 0.55)
    y = cy + (1 - enter) * 1300; rot = sp['rot'] + (1 - enter) * 0.4
    body = sp['body']; n = len(body); span = L[i]['dur'] * 0.92
    typed = int(n * clamp((t - L[i]['start']) / span)) if t >= L[i]['start'] else 0
    pos = body.find(sp['mark']) + len(sp['mark']); tm = L[i]['start'] + span * pos / n + 0.1
    draw_index_card(cr, sp, cx, y, rot, typed, (t - tm) if t > tm else None, 0, idx=0)
    # pixel usage bar: 5 blocks, 4 greyed
    for k in range(5):
        a = ease((t - tm - 0.3 - k * 0.12) / 0.2)
        x = CX - 272 + k * 112; cr.rectangle(x, 1300, 96, 96)
        cr.set_source_rgba(*(hexc('3F9E4A') if k == 0 else hexc('D8D3C8')), a); cr.fill()
        if k > 0 and a > 0: PX.ptext(cr, 'X', x + 48, 1325, 7, hexc('A39E93'), 'c', a, shadow=False)
    text(cr, 'FEATURE CREEP', SAFE_L, 300, MONO, 26, GREYT, True, spacing=3)

# ---------- maze ----------
MCW, MCH, MC = 11, 11, 68
MX0, MY0 = CX - MCW * MC / 2, 360
MAZE = PX.make_maze(MCW, MCH, seed=11)
DEADS = [c for c in PX.dead_ends(MAZE, MCW, MCH) if c not in ((0, 0), (MCW - 1, MCH - 1))]
def _walk():
    r = random.Random(2); route = [(0, 0)]; cur = (0, 0)
    far = sorted(DEADS, key=lambda c: -(abs(c[0] - 0) + abs(c[1] - 0)) + r.random() * 6)
    targets = [c for c in far if c[1] < MCH - 3][:3]
    for tg in targets:
        p = PX.maze_bfs(MAZE, MCW, MCH, cur, tg); route += p[1:]; cur = tg
    return route, targets
ROUTE, MTARGETS = _walk()
MZ0 = L[4]['start'] - 0.1; MZ1 = L[5]['start'] - 0.5

def mcell(c): return (MX0 + (c[0] + 0.5) * MC, MY0 + (c[1] + 0.5) * MC)

def draw_maze_walls(cr, a):
    cr.set_source_rgba(*INK, a); wt = 12
    for x in range(MCW):
        for y in range(MCH):
            cx, cy = MX0 + x * MC, MY0 + y * MC
            if x + 1 < MCW and frozenset(((x, y), (x + 1, y))) not in MAZE: cr.rectangle(cx + MC - wt / 2, cy - wt / 2, wt, MC + wt)
            if y + 1 < MCH and frozenset(((x, y), (x, y + 1))) not in MAZE: cr.rectangle(cx - wt / 2, cy + MC - wt / 2, MC + wt, wt)
    cr.rectangle(MX0 - wt / 2 + MC, MY0 - wt / 2, MCW * MC - MC + wt, wt)              # top (gap at entrance)
    cr.rectangle(MX0 - wt / 2, MY0 + MCH * MC - wt / 2, MCW * MC - MC + wt, wt)          # bottom (gap at exit)
    cr.rectangle(MX0 - wt / 2, MY0 - wt / 2, wt, MCH * MC + wt); cr.rectangle(MX0 + MCW * MC - wt / 2, MY0 - wt / 2, wt, MCH * MC + wt)
    cr.fill()

def scene_maze(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    a = ease(lt / 0.35)
    draw_maze_walls(cr, a)
    for k, c in enumerate(DEADS):
        x, y = mcell(c); g, pal = PX.ICONS[PX.ICON_ORDER[k % len(PX.ICON_ORDER)]]
        PX.draw_sprite(cr, g, pal, x, y, 6, alpha=a * 0.9)
    ex, ey = mcell((MCW - 1, MCH - 1)); PX.draw_sprite(cr, PX.STAR, {'Y': 'F2B705'}, ex, ey + 4, 8, alpha=a)
    text(cr, 'the value', ex + 30, MY0 + MCH * MC + 62, HAND, 50, GRN, True, 'r', a)
    # walker
    u = clamp((t - MZ0 - 0.4) / (MZ1 - MZ0 - 0.4)); pos = u * (len(ROUTE) - 1)
    k = int(pos); f = pos - k; c0 = mcell(ROUTE[k]); c1 = mcell(ROUTE[min(k + 1, len(ROUTE) - 1)])
    wx, wy = c0[0] + (c1[0] - c0[0]) * f, c0[1] + (c1[1] - c0[1]) * f
    trail = [mcell(c) for c in ROUTE[:k + 1]] + [(wx, wy)]
    stroke(cr, trail, 6, grad=True, alpha=0.85)
    PX.draw_sprite(cr, PX.PERSON[int(t * 8) % 2], PX.person_pal(0), wx, wy, 5.2, flip=c1[0] < c0[0])
    for tg in MTARGETS:
        j = ROUTE.index(tg); tj = MZ0 + 0.4 + (MZ1 - MZ0 - 0.4) * j / (len(ROUTE) - 1)
        if tj < t < tj + 0.9:
            x, y = mcell(tg); PX.ptext(cr, '?', x + 30, y - 90 - 20 * ease((t - tj) / 0.3), 7, RED_, 'c')
    b = headline(cr, i, t, HEAD(i), SAFE_L, 0, 80, SAFE_R - SAFE_L, bottom=SAFE_B - 20)
    marks(cr, i, t, b); hud(cr, t)

# ---------- churn ----------
def busy_phone(cr, x, y, w, h, t):
    rrect(cr, x, y, w, h, 46); cr.set_source_rgb(*hexc('1C1C22')); cr.fill()
    rrect(cr, x + 14, y + 14, w - 28, h - 28, 36); cr.set_source_rgb(1, 1, 1); cr.fill()
    r = random.Random(4)
    for row in range(7):
        for col in range(4):
            bx = x + 34 + col * (w - 68) / 4; by = y + 70 + row * 66
            c = hexc(r.choice(PX.SHIRTS + ['F7C948', '00A6A6', 'C26DD1', 'D9D4C8']))
            rrect(cr, bx + 3, by, (w - 68) / 4 - 8, 52, 10); cr.set_source_rgb(*c); cr.fill()
    blink = int(t * 5) % 3
    rrect(cr, x + 34, y + h - 110, w - 68, 60, 30); cr.set_source_rgb(*(RED_ if blink == 0 else hexc('F2A23B'))); cr.fill()
    text(cr, 'NEW! TRY 12 MORE', x + w / 2, y + h - 70, SANS, 26, (1, 1, 1), align='c')

def scene_churn(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint(); ground(cr, 1180)
    pw, ph = 340, 640; px_, py_ = SAFE_R - pw, 1180 - ph - 10
    busy_phone(cr, px_, py_, pw, ph, t)
    stopx = px_ - 70
    for (t0, k) in CUST:
        u = t - t0
        if u < 0: continue
        if u < WALK: x = -60 + (stopx + 60) * ease_io(u / WALK); flip = False; walking = True
        elif u < WALK + PAUSE: x = stopx; flip = False; walking = False
        elif u < 2 * WALK + PAUSE: x = stopx - (stopx + 120) * ease_io((u - WALK - PAUSE) / WALK); flip = True; walking = True
        else: continue
        off = -k * 75
        PX.draw_sprite(cr, PX.PERSON[int(t * 8) % 2 if walking else 0], PX.person_pal(k + 1), x + off, 1180, 11, flip=flip, anchor='b')
        if WALK - 0.05 < u < WALK + PAUSE + 0.15 and x + off > SAFE_L + 30:
            PX.ptext(cr, '?', x + off, 1180 - 190 - 14 * ease((u - WALK) / 0.25), 8, RED_, 'c')
        if u > 2 * WALK + PAUSE - 0.4:
            pass
    for k in range(4):
        te = cust_exit(k) - 0.1
        if te < t < te + 0.8:
            p = (t - te) / 0.8; PX.ptext(cr, '-1', heart_x(4 - k), 345 + 50 * p, 5, RED_, 'c', 1 - p)
    tlast = cust_exit(3)
    if t > tlast - 0.2:
        u = t - tlast + 0.2
        if int(u * 6) % 2 == 0 or u > 0.8:
            PX.ptext(cr, 'CUSTOMERS', 310, 470, 7.5, RED_, 'c'); PX.ptext(cr, 'LOST', 310, 545, 7.5, RED_, 'c')
    b = headline(cr, i, t, HEAD(i), SAFE_L, 0, 76, SAFE_R - SAFE_L, bottom=SAFE_B - 20)
    marks(cr, i, t, b); hud(cr, t)

# ---------- knife ----------
SWISS_BLADES = [(-1.9, 120), (-1.5, 140), (-1.1, 110), (-0.7, 150), (-0.35, 100), (0.0, 135), (0.35, 120), (0.8, 90), (1.2, 115), (1.6, 100)]

def pixel_rect(cr, x, y, w, h, col, cell=10, outline=True):
    if outline:
        cr.rectangle(x - cell, y - cell, w + 2 * cell, h + 2 * cell); cr.set_source_rgb(*PX.INKP); cr.fill()
    cr.rectangle(x, y, w, h); cr.set_source_rgb(*col); cr.fill()

def pain_block(cr, x, y, t, split=0.0, wob=0.0):
    w, h = 240, 180
    if split <= 0:
        cr.save(); cr.translate(x, y); cr.rotate(wob)
        pixel_rect(cr, -w / 2, -h / 2, w, h, hexc('E8565A'))
        PX.ptext(cr, 'PAIN', 0, -24, 9, (1, 1, 1), 'c'); cr.restore()
    else:
        for s in (-1, 1):
            cr.save(); cr.translate(x + s * 70 * split, y + 30 * split * split); cr.rotate(s * 0.25 * split)
            cr.rectangle(-w / 4 - (w / 4 if s < 0 else -w / 4) - 10, -h / 2 - 10, w / 2 + 20, h + 20)
            cr.clip()
            pixel_rect(cr, -w / 2, -h / 2, w, h, hexc('E8565A')); _PTEXT_RAW(cr, 'PAIN', 0, -24, 9, (1, 1, 1), 'c')
            cr.restore()

def swiss(cr, x, y, ang):
    cr.save(); cr.translate(x, y); cr.rotate(ang)
    for a, ln in SWISS_BLADES:
        cr.save(); cr.rotate(a - 1.57); pixel_rect(cr, 0, -8, ln, 16, hexc('B7BCC4'), 5); cr.restore()
    pixel_rect(cr, -110, -32, 220, 64, hexc('D7263D'), 6)
    cr.rectangle(-14, -20, 28, 40); cr.rectangle(-20, -14, 40, 28); cr.set_source_rgb(1, 1, 1); cr.fill()
    cr.restore()

def knife(cr, x, y, ang):
    cr.save(); cr.translate(x, y); cr.rotate(ang)
    pixel_rect(cr, -26, -60, 52, 120, hexc('5A3A1E'), 6)
    cr.move_to(-26, -60); cr.line_to(26, -60); cr.line_to(26, -330); cr.line_to(-26, -280); cr.close_path()
    cr.set_source_rgb(*PX.INKP); cr.set_line_width(10); cr.stroke_preserve(); cr.set_source_rgb(*hexc('DDE2E8')); cr.fill()
    cr.rectangle(14, -320, 10, 250); cr.set_source_rgba(1, 1, 1, 0.9); cr.fill()
    cr.restore()

def scene_knife(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint(); ground(cr, 1060)
    lx, rx_, by = 290, 710, 900
    # left: swiss army knife bonks off
    u = t - T_SWISS
    if u < 0: sx = lx - 170
    elif u < 0.35: sx = lx - 170 + 90 * ease_io(u / 0.35)
    else: sx = lx - 80 - 70 * ease((u - 0.35) / 0.5)
    wob = 0.08 * math.sin((u - 0.35) * 30) * math.exp(-(u - 0.35) * 4) if u > 0.35 else 0
    pain_block(cr, lx, by, t, 0, wob)
    cr.save(); cr.translate(sx, by - 190); cr.scale(0.75, 0.75); swiss(cr, 0, 0, 0.15 * math.sin(t * 3)); cr.restore()
    if 0.3 < u < 1.2: PX.ptext(cr, 'CLUNK', lx, 600, 6, hexc('8A8A8A'), 'c', 1 - ease((u - 0.8) / 0.4))
    # right: one sharp knife slices
    v = t - T_SLICE
    ky = by - 380 if v < 0 else by - 380 + 420 * ease_io(min(1, v / 0.22))
    split = ease(clamp((v - 0.2) / 0.5))
    pain_block(cr, rx_, by, t, split)
    knife(cr, rx_, ky + 180, 0)
    if v > 0.2:
        r = random.Random(1)
        for k in range(12):
            a = r.uniform(0, 6.28); d = 60 + 220 * ease((v - 0.2) / 0.6)
            s = 14 * max(0, 1 - (v - 0.2) / 0.8)
            cr.rectangle(rx_ + math.cos(a) * d - s / 2, by + math.sin(a) * d - s / 2, s, s); cr.set_source_rgb(*hexc('F2B705')); cr.fill()
    a = ease((lt - 0.4) / 0.4)
    text(cr, '24 features', lx, 1150, HAND, 60, RED_, True, 'c', a)
    text(cr, '1 feature', rx_ - 20, 1150, HAND, 60, GRN, True, 'c', ease((v - 0.3) / 0.3))
    stroke(cr, partial([(rx_ + 100, 1120), (rx_ + 122, 1142), (rx_ + 165, 1090)], ease_io((v - 0.5) / 0.3)), 8, GRN)
    stroke(cr, partial([(lx - 130, 1130), (lx + 130, 1117)], ease_io((v - 0.4) / 0.3)), 6, RED_)
    hud(cr, t)
    b = headline(cr, i, t, HEAD(i), SAFE_L, 0, 76, SAFE_R - SAFE_L, bottom=SAFE_B - 20)
    marks(cr, i, t, b)

# ---------- level up ----------
LV_G = 1010

def scene_levelup(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint(); ground(cr, LV_G)
    # XP bar
    x0, y0, w, h = 130, 560, 740, 66
    fill = 0.0
    for tk, v in ((T_SHIP, 0.33), (T_LISTEN, 0.66), (T_EARN, 1.0)):
        if t > tk: fill = max(fill, (v - 0.33) + 0.33 * ease((t - tk) / 0.35))
    pixel_rect(cr, x0, y0, w, h, hexc('EDE9E0'), 8)
    cr.rectangle(x0, y0, w * min(1, fill), h); cr.set_source_rgb(*hexc('3F9E4A')); cr.fill()
    for k in range(1, 3): cr.rectangle(x0 + w * k / 3 - 4, y0, 8, h); cr.set_source_rgb(*PX.INKP); cr.fill()
    PX.ptext(cr, 'XP', x0, y0 - 70, 7, INK)
    for k, (tk, lab) in enumerate(((T_SHIP, 'SHIP'), (T_LISTEN, 'LISTEN'), (T_EARN, 'EARN'))):
        PX.ptext(cr, lab, x0 + w * (k + 0.5) / 3, y0 + 100, 5, INK if t > tk else hexc('B8B2A7'), 'c', shadow=False)
    if t > T_LVL:
        u = t - T_LVL; s = 1 + 0.25 * math.sin(min(1, u / 0.25) * math.pi)
        cr.save(); cr.translate(CX, 430); cr.scale(s, s)
        PX.ptext(cr, 'LEVEL UP!', 0, -40, 10, hexc('3F9E4A'), 'c'); cr.restore()
    # customers that stay, with hearts
    for k in range(5):
        tin = L[7]['start'] + 0.1 + k * 0.18; u = t - tin
        if u < 0: continue
        x = 150 + k * 105; xx = -80 + (x + 80) * ease_io(min(1, u / 0.7))
        PX.draw_sprite(cr, PX.PERSON[int(t * 8) % 2 if u < 0.7 else 0], PX.person_pal(k), xx, LV_G, 10, anchor='b')
        if t > T_LISTEN + k * 0.12:
            p = ease_back((t - T_LISTEN - k * 0.12) / 0.3)
            PX.draw_sprite(cr, PX.HEART, {'R': 'E8565A'}, xx, LV_G - 160 - 10 * math.sin(t * 4 + k), 5 * p)
    # chest + unlocked feature
    cxh, cyh = 790, LV_G
    opened = t > T_EARN + 0.2
    PX.draw_sprite(cr, PX.CHEST[1 if opened else 0], PX.CHEST_PAL, cxh, cyh, 14, anchor='b')
    if opened:
        u = t - T_EARN - 0.2; g, pal = PX.ICONS['spark']
        PX.draw_sprite(cr, g, pal, cxh, cyh - 130 - 40 * ease(u / 0.6), 10)
        PX.ptext(cr, '+1 FEATURE', cxh - 30, cyh - 260 - 30 * ease(u / 0.6), 4, hexc('3F9E4A'), 'c', ease(u / 0.3))
    hud(cr, t)
    b = headline(cr, i, t, HEAD(i), SAFE_L, 0, 76, SAFE_R - SAFE_L, bottom=SAFE_B - 20)
    marks(cr, i, t, b)

# ---------- final ----------
def scene_final(cr, i, t, lt):
    cr.set_source_rgb(*WHITE_BG); cr.paint()
    r = random.Random(8)
    for k in range(40):   # pixel starfield drifting down
        x = r.uniform(40, W - 40); y = (r.uniform(0, 1100) + lt * r.uniform(200, 600)) % 1100 + 200; s = r.choice((6, 8, 12))
        cr.rectangle(x, y, s, s); cr.set_source_rgba(*hexc(r.choice(['F2B705', '9FD3F5', 'E8565A', 'D9D4C8'])), 0.8); cr.fill()
    cell = 15; ry = 760 - 1500 * max(0, (lt - 0.9)) ** 2
    flame(cr, CX, ry + len(PX.ROCKET) * cell / 2 + 40, t, 1.2)
    PX.draw_sprite(cr, PX.ROCKET, PX.ROCKET_PAL, CX, ry, cell)
    g, pal = PX.ICONS['spark']; PX.draw_sprite(cr, g, pal, CX + 130, ry + 40, 8)
    b = headline(cr, i, t, HEAD(i), SAFE_L, 0, 90, SAFE_R - SAFE_L, bottom=SAFE_B - 20)
    marks(cr, i, t, b)
    hud(cr, t)

def draw_scene(cr, i, t):
    st, en = scene_span(i); lt = t - st; sc = S[i]['scene']
    if sc.startswith('card_'): scene_cards(cr, i, t, lt)
    elif sc == 'end': scene_end(cr, i, t, lt)
    else: globals()['scene_' + sc](cr, i, t, lt)

def draw_frame(cr, t):
    i = scene_at(t); st, _ = scene_span(i)
    draw_scene(cr, i, t)
    if i > 0 and t - st < XF and S[i]['scene'] != S[i - 1]['scene']:
        cr.push_group(); draw_scene(cr, i - 1, t); cr.pop_group_to_source(); cr.paint_with_alpha(1 - ease_io((t - st) / XF))

if __name__ == '__main__':
    os.makedirs('scenes', exist_ok=True); os.makedirs('frames', exist_ok=True)
    if '--still' in sys.argv:
        for ts in sys.argv[sys.argv.index('--still') + 1:]:
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
            draw_frame(cr, float(ts)); surf.write_to_png(f'frames/still_{ts}.png')
    else:
        for i in ([int(a) for a in sys.argv[1:]] or range(len(S))): print(i, render_scene(i), flush=True)
