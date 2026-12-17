"""Reusable drawing, timing and encoding engine for physics-sim reels.

A scene script builds a Simulation however it likes, then hands `render()` a
function draw(c, vt) that paints one frame. Everything is in 1080x1920 design
pixels; --scale only changes the output size.
"""
import argparse, math, os, subprocess, sys, tempfile, wave
from functools import lru_cache
from multiprocessing import Process

import cairocffi as cairo
import numpy as np
from matplotlib import rcParams
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath

W, H, FPS = 1080, 1920, 30
rcParams["mathtext.fontset"] = "cm"


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


# Palette sampled from the reference reel
SKY, GROUND, INK = rgb("#FAFBF6"), rgb("#F5F5EC"), rgb("#1A1512")
RED, GREEN, GREEN_TXT = rgb("#9D2E3E"), rgb("#7AC140"), rgb("#5E8F35")
BALL = rgb("#B32D2E")
GREY, FAINT = rgb("#8A8A84"), rgb("#C9C9C0")
ICE, ICE_TXT = rgb("#D8ECF2"), rgb("#3C7FA6")
WOOD, WOOD_TXT = rgb("#EAD9B4"), rgb("#8A6D3B")
STONE, STONE_TXT = rgb("#D4D4CC"), rgb("#6E6F68")


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- time & camera
class TimeWarp:
    """Video time -> simulation time, from [(video_s, sim_s), ...] keys.

    Playback speed is smoothed so slow motion ramps in and out. A segment where
    sim time runs backwards is the rewind, which stays sharp.
    """

    def __init__(self, keys, ramp=0.6):
        vt, st = map(np.array, zip(*keys))
        self.duration = float(vt[-1])
        n = int(round(self.duration * FPS)) + 1
        self.vt = np.arange(n) / FPS
        raw = np.interp(self.vt, vt, st)
        rate = np.diff(raw, prepend=raw[0]) * FPS
        rate[0] = rate[1]
        back = int(np.argmax(rate < 0)) if (rate < 0).any() else n
        k = max(1, int(ramp * FPS) | 1)
        fwd = rate[:back]
        padded = np.pad(fwd, k // 2, mode="edge")
        rate[:back] = np.convolve(padded, np.ones(k) / k, "valid")
        sim = raw.copy()
        sim[1:back] = raw[0] + np.cumsum(rate[1:back]) / FPS
        if back < n:  # rewind from wherever the smoothing ended, back to start
            u = np.linspace(0, 1, n - back + 1)[1:]
            sim[back:] = sim[back - 1] + (raw[-1] - sim[back - 1]) * (u * u * (3 - 2 * u))
        self.sim = sim
        self.rate = np.diff(sim, prepend=sim[0]) * FPS
        self.rate[0] = self.rate[1]
        self.back = back

    def __call__(self, vt):
        i = min(int(round(vt * FPS)), len(self.sim) - 1)
        return float(self.sim[i]), float(self.rate[i])

    def video_time_of(self, sim_t):
        """First forward-playing video time that shows sim_t (for sound cues)."""
        i = int(np.searchsorted(self.sim[:self.back], sim_t))
        return None if i >= self.back else i / FPS


def keyframes(keys, t):
    """Smoothstep interpolation of [(t, (v1, v2, ...)), ...]."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            u = smooth((t - t0) / (t1 - t0))
            return tuple(x + (y - x) * u for x, y in zip(a, b))
    return keys[-1][1]


class Camera:
    """Pinhole camera over a 2D simulation. z is depth away from the viewer."""

    def __init__(self, cx, cy, ppm, eye=3.2, dist=16.0, screen_y=0.47):
        self.cx, self.cy, self.ppm, self.eye, self.dist = cx, cy, ppm, eye, dist
        self.yc = H * screen_y
        self.horizon = self.yc - eye * ppm

    def p(self, x, y, z=0.0):
        s = self.dist / (self.dist + z)
        return (W / 2 + (x - self.cx) * self.ppm * s,
                self.horizon + (self.cy + self.eye - y) * self.ppm * s)


# ---------------------------------------------------------------- text
@lru_cache(maxsize=4096)
def _glyphs(s, size, bold):
    prop = FontProperties(family="cmb10" if bold else "cmr10", size=size)
    path = TextPath((0, 0), s, prop=prop)
    ops, ext = [], path.get_extents()
    for verts, code in path.iter_segments(curves=True, simplify=False):
        ops.append((int(code), tuple(float(v) for v in verts)))
    return ops, float(ext.x0), float(ext.x1)


class Canvas:
    def __init__(self, ctx):
        self.ctx = ctx
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)

    # text: s may contain $mathtext$. align: 0 left, .5 centre, 1 right
    def text(self, x, y, s, size=30, color=INK, align=0.5, alpha=1.0, bold=False, halo=0):
        if alpha <= 0.01:
            return
        ops, x0, x1 = _glyphs(s, size, bold)
        c = self.ctx
        c.save()
        c.translate(x - (x1 - x0) * align - x0, y)
        c.scale(1, -1)
        c.new_path()
        cur = (0, 0)
        for code, v in ops:
            if code == 1:
                c.move_to(*v)
                cur = v[-2:]
            elif code == 2:
                c.line_to(*v)
                cur = v[-2:]
            elif code == 3:  # quadratic -> cubic
                (qx, qy, ex, ey), (px, py) = v, cur
                c.curve_to(px + 2 / 3 * (qx - px), py + 2 / 3 * (qy - py),
                           ex + 2 / 3 * (qx - ex), ey + 2 / 3 * (qy - ey), ex, ey)
                cur = (ex, ey)
            elif code == 4:
                c.curve_to(*v)
                cur = v[-2:]
            elif code == 79:
                c.close_path()
        if halo:
            c.set_source_rgba(*SKY, 0.85 * alpha)
            c.set_line_width(halo)
            c.stroke_preserve()
        c.set_source_rgba(*color, alpha)
        c.fill()
        c.restore()

    def poly(self, pts, fill=None, stroke=INK, width=2.2, alpha=1.0, close=True):
        c = self.ctx
        c.new_path()
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        if close:
            c.close_path()
        if fill:
            c.set_source_rgba(*fill, alpha)
            c.fill_preserve() if stroke else c.fill()
        if stroke:
            c.set_source_rgba(*stroke, alpha)
            c.set_line_width(width)
            c.stroke()

    def line(self, a, b, color=INK, width=2.2, alpha=1.0, dash=None):
        c = self.ctx
        c.save()
        if dash:
            c.set_dash(dash)
        self.poly([a, b], stroke=color, width=width, alpha=alpha, close=False)
        c.restore()

    def circle(self, x, y, r, fill=None, stroke=INK, width=2.2, alpha=1.0):
        c = self.ctx
        c.new_path()
        c.arc(x, y, r, 0, 2 * math.pi)
        if fill:
            c.set_source_rgba(*fill, alpha)
            c.fill_preserve() if stroke else c.fill()
        if stroke:
            c.set_source_rgba(*stroke, alpha)
            c.set_line_width(width)
            c.stroke()

    def arrow(self, a, b, color=RED, width=3.5, alpha=1.0):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        if n < 6:
            return
        ux, uy = dx / n, dy / n
        h = min(18, n * 0.4)
        base = (b[0] - ux * h, b[1] - uy * h)
        self.line(a, base, color, width, alpha)
        self.poly([b, (base[0] - uy * h * .42, base[1] + ux * h * .42),
                   (base[0] + uy * h * .42, base[1] - ux * h * .42)],
                  fill=color, stroke=None, alpha=alpha)

    def extrude(self, cam, pts, depth, face, z=0.0, alpha=1.0):
        """Draw a convex world polygon [(x, y)] as a solid of the given depth."""
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        if area < 0:
            pts = pts[::-1]
        front = [cam.p(x, y, z - depth / 2) for x, y in pts]
        back = [cam.p(x, y, z + depth / 2) for x, y in pts]
        side = tuple(v * 0.88 for v in face)
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            q = [front[i], back[i], back[j], front[j]]
            a = sum(u[0] * v[1] - v[0] * u[1] for u, v in zip(q, q[1:] + q[:1]))
            if a < 0:  # visible side only
                self.poly(q, fill=side, width=1.8, alpha=alpha)
        self.poly(front, fill=face, alpha=alpha)


# ---------------------------------------------------------------- scenery & HUD
_rng = np.random.default_rng(7)
_TUFTS = np.column_stack([_rng.uniform(-60, 80, 1500), _rng.uniform(-6, 70, 1500),
                          _rng.uniform(.07, .2, 1500)])
_CLOUDS = [(_rng.uniform(-200, 1300), _rng.uniform(150, 520), _rng.uniform(.6, 1.2))
           for _ in range(9)]


def scenery(c, cam, ground_y=0.0):
    ctx = c.ctx
    ctx.set_source_rgb(*SKY)
    ctx.paint()
    hz = cam.horizon
    for x, y, s in _CLOUDS:
        x = (x - cam.cx * 14) % 1500 - 200
        y = y + (hz - 600) * .3
        for dx, dy, r in ((-24, 4, 17), (0, -5, 25), (26, 3, 18)):
            c.circle(x + dx * s, y + dy * s, r * s, fill=SKY, stroke=FAINT, width=2)
        ctx.rectangle(x - 30 * s, y, 60 * s, 19 * s)
        ctx.set_source_rgb(*SKY)
        ctx.fill()
    ctx.rectangle(0, hz, W, H - hz)
    ctx.set_source_rgb(*GROUND)
    ctx.fill()
    for k, (amp, off) in enumerate(((7, 0), (11, 34))):
        pts = [(x, hz + off + amp * math.sin(x / 190 + k * 2 + cam.cx * .12)) for x in range(-20, 1120, 40)]
        c.poly(pts, stroke=FAINT, width=2, close=False)
    for x, z, h in _TUFTS:
        sx, sy = cam.p(x, ground_y, z)
        if -20 < sx < W + 20 and hz < sy < H + 20:
            L = h * cam.ppm * cam.dist / (cam.dist + z)
            if L > 2:
                for d in (-.35, 0, .35):
                    c.line((sx + d * L * .5, sy), (sx + d * L, sy - L * (1 - abs(d) * .5)),
                           GREY, 1.6, .55)


def hud(c, sim_story_t, rate, mid, mid_sub, right, mid_color=RED, gravity=True, dots=None):
    """Top bar: clock + speed badge, one headline quantity, one secondary."""
    c.ctx.rectangle(0, 0, W, 112)          # keeps numbers legible over scenery
    c.ctx.set_source_rgba(*SKY, .9)
    c.ctx.fill()
    c.text(36, 70, r"$t = %.3f\ \mathrm{s}$" % sim_story_t, 32, align=0)
    badge = None
    if rate <= -1.5:
        badge = r"$\blacktriangleleft\blacktriangleleft\ \times %d$" % max(1, round(-rate))
    elif rate < 0.75:
        badge = r"$\times 1/%d$" % round(1 / max(rate, 1e-3))
    if badge:
        c.poly([(34, 92), (154, 92), (154, 132), (34, 132)], stroke=INK, width=1.8)
        c.text(94, 122, badge, 24)
    c.text(W / 2, 70, mid, 36, mid_color)
    c.text(W / 2, 100, mid_sub, 20, GREY)
    c.text(W - 110, 70, right, 30, align=1)
    if dots:  # (still standing, total): a game-style counter under the right quantity
        up, total = dots
        for i in range(total):
            c.circle(W - 40 - 44 * (total - 1 - i), 126, 16, fill=GREEN if i < up else SKY, width=2)
    if gravity:
        c.text(W - 62, 70, r"$g$", 32)
        c.arrow((W - 36, 42), (W - 36, 84), INK, 2.5)


def label(c, x, y, title, detail, color, age, life=2.2):
    """Event callout that pops in, floats up slightly and fades."""
    if not 0 <= age < life:
        return
    a = min(1, age / .08) * min(1, (life - age) / .3)
    y -= 26 * smooth(age / life)
    c.text(x, y, title, 38, color, alpha=a, bold=True, halo=7)
    c.text(x, y + 30, detail, 24, color, alpha=a, halo=6)


# ---------------------------------------------------------------- sound
SR = 44100


def _noise(n, lo, hi, seed):
    x = np.random.default_rng(seed).standard_normal(n)
    f = np.fft.rfft(x)
    fr = np.fft.rfftfreq(n, 1 / SR)
    f[(fr < lo) | (fr > hi)] = 0
    y = np.fft.irfft(f, n)
    return y / (np.abs(y).max() + 1e-9)


def sfx(kind, seed=0):
    def env(dur, decay):
        n = int(dur * SR)
        t = np.arange(n) / SR
        return n, t, np.exp(-t / decay) * np.minimum(1, t / .002)

    if kind == "tick":
        n, t, e = env(.05, .008)
        return .25 * _noise(n, 1500, 6000, seed) * e
    if kind == "thud":
        n, t, e = env(.9, .22)
        return (np.sin(2 * np.pi * (70 - 25 * t) * t) + .5 * _noise(n, 40, 400, seed)) * e * .8
    if kind == "wood":
        n, t, e = env(.35, .06)
        return (.7 * _noise(n, 200, 2200, seed) + .4 * np.sin(2 * np.pi * 180 * t)) * e * .6
    if kind == "glass":
        n, t, e = env(.6, .13)
        tones = sum(np.sin(2 * np.pi * f * t) for f in (2350, 3710, 5120)) / 3
        return (.6 * _noise(n, 3000, 12000, seed) + .4 * tones) * e * .45
    if kind == "stone":
        n, t, e = env(.45, .09)
        return _noise(n, 80, 900, seed) * e * .7
    if kind == "chime":
        n, t, e = env(1.6, .5)
        return sum(np.sin(2 * np.pi * f * t) for f in (523.25, 659.25, 783.99)) / 3 * e * .45
    if kind == "whoosh":
        n = int(2.2 * SR)
        return _noise(n, 150, 1400, seed) * np.sin(np.linspace(0, math.pi, n)) ** 2 * .35
    raise ValueError(kind)


def write_wav(path, duration, cues):
    """cues: [(video_s, kind, gain)]"""
    out = np.zeros(int(duration * SR))
    for i, (t, kind, gain) in enumerate(cues):
        if t is None:
            continue
        s = sfx(kind, i % 12) * gain
        a = int(t * SR)
        b = min(len(out), a + len(s))
        if a < len(out):
            out[a:b] += s[:b - a]
    out = np.tanh(out * .9)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 30000).astype("<i2").tobytes())


# ---------------------------------------------------------------- render
def _frame(draw, vt, scale):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(W * scale), int(H * scale))
    ctx = cairo.Context(surf)
    ctx.scale(scale, scale)
    draw(Canvas(ctx), vt)
    surf.flush()
    return surf


def _chunk(draw, a, b, scale, path):
    size = f"{int(W * scale)}x{int(H * scale)}"
    p = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", size,
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
         "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(bytes(_frame(draw, i / FPS, scale).get_data()))
    p.stdin.close()
    if p.wait():
        sys.exit(1)


def render(draw, duration, cues=()):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reel.mp4")
    ap.add_argument("--stills", help="comma separated video times; writes PNGs and stops")
    ap.add_argument("--scale", type=float, default=1.0, help="0.5 for a quick preview")
    args = ap.parse_args()
    if args.stills:
        for t in args.stills.split(","):
            name = f"still_{float(t):05.2f}.png"
            _frame(draw, float(t), args.scale).write_to_png(name)
            print(name)
        return
    if not 30 <= duration <= 45:
        sys.exit(f"duration is {duration:.1f}s; this format must be 30-45s")
    n = int(round(duration * FPS))
    jobs = max(1, min(8, os.cpu_count() or 1))
    with tempfile.TemporaryDirectory() as tmp:
        parts = [os.path.join(tmp, f"p{i}.mp4") for i in range(jobs)]
        ps = [Process(target=_chunk, args=(draw, n * i // jobs, n * (i + 1) // jobs, args.scale, parts[i]))
              for i in range(jobs)]
        [p.start() for p in ps]
        [p.join() for p in ps]
        if any(p.exitcode for p in ps):
            sys.exit("a render worker failed")
        lst = os.path.join(tmp, "list.txt")
        with open(lst, "w") as f:
            f.writelines(f"file '{p}'\n" for p in parts)
        wav = os.path.join(tmp, "a.wav")
        write_wav(wav, n / FPS, cues)
        partial = args.out + ".part.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                        "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                        "-movflags", "+faststart", partial], check=True)
        os.replace(partial, args.out)
    print(f"wrote {args.out} ({n / FPS:.1f}s)")
