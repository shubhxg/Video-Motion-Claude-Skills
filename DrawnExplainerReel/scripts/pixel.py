"""Pixel-art kit: sprites, 5x7 font, outline drawing, maze. Drawn with cairo rectangles."""
import math, random

INKP = (0.12, 0.12, 0.13)

def hx(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

def draw_sprite(cr, grid, pal, x, y, cell, outline=True, flip=False, alpha=1.0, anchor='c'):
    """grid: list of strings; '.' empty. (x, y) = centre (anchor 'c') or bottom-centre ('b')."""
    h = len(grid); w = max(len(r) for r in grid)
    ox = x - w * cell / 2; oy = y - h * cell / 2 if anchor == 'c' else y - h * cell
    filled = set()
    for j, row in enumerate(grid):
        for i, ch in enumerate(row):
            if ch != '.': filled.add((w - 1 - i if flip else i, j))
    if outline:
        cr.set_source_rgba(*INKP, alpha)
        ring = set()
        for (i, j) in filled:
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (i + di, j + dj) not in filled: ring.add((i + di, j + dj))
        for (i, j) in ring: cr.rectangle(ox + i * cell, oy + j * cell, cell + 0.6, cell + 0.6)
        cr.fill()
    for j, row in enumerate(grid):
        for i, ch in enumerate(row):
            if ch == '.': continue
            ii = w - 1 - i if flip else i
            cr.rectangle(ox + ii * cell, oy + j * cell, cell + 0.6, cell + 0.6)
            cr.set_source_rgba(*hx(pal[ch]), alpha); cr.fill()
    return w * cell, h * cell

ROCKET = [
    "......R......",
    ".....RRR.....",
    "....RRRRR....",
    "....WWWWW....",
    "...WWWWWWW...",
    "...WWBBBWW...",
    "...WBBCBBW...",
    "...WBCCCBW...",
    "...WWBBBWW...",
    "...WWWWWWW...",
    "...WWWWWWW...",
    "...WWRRRWW...",
    "...WWWWWWW...",
    "..RWWWWWWWR..",
    ".RRWWWWWWWRR.",
    "RRRWWWWWWWRRR",
    "RR.WWWWWWW.RR",
    "R...GGGGG...R",
    ".....GGG.....",
]
ROCKET_PAL = {'R': 'E8565A', 'W': 'F6F2E9', 'B': '3E6DB5', 'C': '9FD3F5', 'G': '8A8F99'}
FLAME = [[
    "..YOOOY..",
    "..OYYYO..",
    "...OYO...",
    "...OYO...",
    "....O....",
], [
    ".YOOOOOY.",
    "..OYYYO..",
    "..OYYYO..",
    "...OYO...",
    "...OYO...",
    "....O....",
]]
FLAME_PAL = {'Y': 'FFE066', 'O': 'FF8A3D'}

PERSON = [[
    "..HHH..",
    ".HHHHH.",
    ".HSSSH.",
    "..SSS..",
    "..TTT..",
    ".TTTTT.",
    "T.TTT.T",
    "..TTT..",
    "..P.P..",
    "..P.P..",
    ".PP.PP.",
], [
    "..HHH..",
    ".HHHHH.",
    ".HSSSH.",
    "..SSS..",
    "..TTT..",
    ".TTTTT.",
    ".TTTTT.",
    "..TTT..",
    "..PP...",
    ".P..P..",
    "PP...P.",
]]
SHIRTS = ['4C7DEB', 'E85D75', '2BB673', 'F2A23B', '9B5DE5']
HAIRS = ['2A1B14', '8A5A2B', '1E1410', 'C9A05A', '5A3420']
SKINS = ['F1C9A5', 'C68A62', 'E0AC84', '8D5A3B', 'F1C9A5']

def person_pal(k):
    return {'H': HAIRS[k % 5], 'S': SKINS[k % 5], 'T': SHIRTS[k % 5], 'P': '2D3142'}

HEART = [".RR.RR.", "RRRRRRR", "RRRRRRR", ".RRRRR.", "..RRR..", "...R..."]
HEART_BROKEN = [".RR.RR.", "RRR.RRR", "RR.RRRR", ".RR.RR.", "..R.R..", "...R..."]
STAR = ["...Y...", "...Y...", "YYYYYYY", ".YYYYY.", "..YYY..", ".YY.YY.", "Y.....Y"]

ICONS = {
    'moon':  (["..MMM...", ".MMM....", "MMM.....", "MMM.....", "MMM.....", "MMMM...M", ".MMMMMMM", "..MMMMM."], {'M': '5B5FC7'}),
    'spark': (["...Y....", "...Y....", "..YYY...", "YYYYYYY.", "..YYY...", "...Y..Y.", "...Y.YYY", "......Y."], {'Y': 'F2B705'}),
    'plug':  ([".G..G...", ".G..G...", "GGGGGG..", "GGGGGG..", ".GGGG...", "..GG....", "..G.....", "..GGGG.."], {'G': '2BB673'}),
    'chart': (["......B.", ".....BB.", "..O..BB.", "..O..BB.", "R.O..BB.", "R.O..BB.", "R.O..BB.", "KKKKKKKK"], {'B': '4C7DEB', 'O': 'F2A23B', 'R': 'E85D75', 'K': '444444'}),
    'bell':  (["...Y....", "..YYY...", ".YYYYY..", ".YYYYY..", ".YYYYY..", "YYYYYYY.", "........", "...Y...."], {'Y': 'F7C948'}),
    'chat':  (["CCCCCCC.", "CWWWWWC.", "CWCCCWC.", "CWWWWWC.", "CCCCCCC.", ".CC.....", ".C......", "........"], {'C': '00A6A6', 'W': 'FFFFFF'}),
    'cal':   (["R.R..R.R", "RRRRRRRR", "WWWWWWWW", "WKWKWKWW", "WWWWWWWW", "WKWKWKWW", "WWWWWWWW", "WWWWWWWW"], {'R': 'E8565A', 'W': 'FFFFFF', 'K': '555555'}),
    'gear':  (["...GG...", ".G.GG.G.", "..GGGG..", "GGG..GGG", "GGG..GGG", "..GGGG..", ".G.GG.G.", "...GG..."], {'G': '7A7F8A'}),
    'lock':  (["..KKK...", ".K...K..", ".K...K..", "YYYYYYY.", "YYYKYYY.", "YYYKYYY.", "YYYYYYY.", "........"], {'K': '666666', 'Y': 'F2B705'}),
    'mail':  (["BBBBBBBB", "BWBBBBWB", "BBWBBWBB", "BBBWWBBB", "BBBBBBBB", "BBBBBBBB", "........", "........"], {'B': '4C7DEB', 'W': 'FFFFFF'}),
    'puzz':  (["..PP....", "PPPPPP..", "PPPPPPP.", "PPPPPP..", ".PPPP...", "PPPPPPP.", "PPPPPP..", "..PP...."], {'P': 'C26DD1'}),
    'cloud': (["........", "..WWW...", ".WWWWW..", "WWWWWWWW", "WWWWWWWW", ".WWWWWW.", "........", "........"], {'W': '9FD3F5'}),
}
ICON_ORDER = ['moon', 'spark', 'plug', 'chart', 'bell', 'chat', 'cal', 'gear', 'lock', 'mail', 'puzz', 'cloud']

CHEST = [["..KKKKKK..", ".KBBBBBBK.", "KBBBBBBBBK", "KYYYYYYYYK", "KBBBYYBBBK", "KBBBYYBBBK", "KBBBBBBBBK", "KKKKKKKKKK"],
         [".KBBBBBBK.", "KBBBBBBBBK", "KKKKKKKKKK", "..........", "KYYYYYYYYK", "KBBBYYBBBK", "KBBBBBBBBK", "KKKKKKKKKK"]]
CHEST_PAL = {'K': '5A3A1E', 'B': 'B9783A', 'Y': 'F2C94C'}

# ---------- 5x7 pixel font ----------
F = {
 'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
 'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
 'C': ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
 'D': ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
 'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
 'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
 'G': ["01111", "10000", "10000", "10111", "10001", "10001", "01111"],
 'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
 'I': ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
 'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
 'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
 'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
 'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
 'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
 'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
 'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
 'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
 'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
 'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
 'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
 'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
 'X': ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
 'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
 '0': ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
 '1': ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
 '2': ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
 '3': ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
 '4': ["10010", "10010", "10010", "11111", "00010", "00010", "00010"],
 '5': ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
 '6': ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
 '7': ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
 '8': ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
 '9': ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
 '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
 '?': ["01110", "10001", "00001", "00110", "00100", "00000", "00100"],
 '+': ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
 '-': ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
 ':': ["00000", "00100", "00000", "00000", "00000", "00100", "00000"],
 ' ': ["00000"] * 7,
}

def ptext(cr, s, x, y, cell, col, align='l', alpha=1.0, shadow=True):
    """pixel text; (x, y) = top-left (align l), top-centre (c) or top-right (r)."""
    w = len(s) * 6 * cell - cell
    if align == 'c': x -= w / 2
    elif align == 'r': x -= w
    for pas in ((1, INKP) if shadow else ()), ((0, col),):
        pass
    layers = ([(cell * 0.6, (0.12, 0.12, 0.13), 0.25)] if shadow else []) + [(0, col, 1.0)]
    for off, c, a in layers:
        cr.set_source_rgba(*c, alpha * a)
        for k, ch in enumerate(s.upper()):
            g = F.get(ch, F[' '])
            for j, row in enumerate(g):
                for i, b in enumerate(row):
                    if b == '1': cr.rectangle(x + off + (k * 6 + i) * cell, y + off + j * cell, cell + 0.5, cell + 0.5)
        cr.fill()
    return w

# ---------- maze ----------
def make_maze(cw, ch, seed=7):
    r = random.Random(seed); walls = {}
    vis = [[False] * ch for _ in range(cw)]
    E = set()  # open edges between cells
    stack = [(0, 0)]; vis[0][0] = True
    while stack:
        x, y = stack[-1]
        nb = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + dx < cw and 0 <= y + dy < ch and not vis[x + dx][y + dy]]
        if not nb: stack.pop(); continue
        n = r.choice(nb); vis[n[0]][n[1]] = True; E.add(frozenset(((x, y), n))); stack.append(n)
    return E

def maze_bfs(E, cw, ch, a, b):
    from collections import deque
    prev = {a: None}; q = deque([a])
    while q:
        c = q.popleft()
        if c == b: break
        x, y = c
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in prev and frozenset((c, n)) in E: prev[n] = c; q.append(n)
    path = []; c = b
    while c is not None: path.append(c); c = prev[c]
    return path[::-1]

def dead_ends(E, cw, ch):
    deg = {}
    for e in E:
        for c in e: deg[c] = deg.get(c, 0) + 1
    return [c for c, d in deg.items() if d == 1]
