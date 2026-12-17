"""Template scene: a wrecking ball against a four-floor tower (38 s).

Copy this file and replace CONFIG, the simulation, the drawing and the text.
    python3 example_wrecking_ball.py --stills 0,7,11,15,25,33
    python3 example_wrecking_ball.py --scale 0.5 --out preview.mp4
    python3 example_wrecking_ball.py --out reel.mp4
"""
import math
from multiprocessing import Pool

import numpy as np
import pymunk

from engine import *

# ------------------------------------------------------------ CONFIG
G = 9.81
ANCHOR = (0.0, 8.0)
LENGTH = 6.0                       # cable, m
THETA0 = math.radians(65)          # pull-back angle
THETA_START = math.radians(20)     # open mid-action, not from a dead hang
MASS, RADIUS = 500.0, 0.5          # ball, kg / m
DT, REC = 1 / 2400, 5              # physics step; keep every 5th state
SIM_END = 5.0
WINDOW = 20                        # steps (8 ms) over which contact force is averaged
LOAD = 4.5                         # seconds of winching before release
FLOORS, FLOOR_H = 4, 0.95
MATS = {  # density kg/m3, break force N (design values), colour, text colour, sound
    "glass": (900, 45e3, ICE, ICE_TXT, "glass"),
    "wood": (600, 130e3, WOOD, WOOD_TXT, "wood"),
    "stone": (1400, 260e3, STONE, STONE_TXT, "stone"),
}


# ------------------------------------------------------------ SIMULATION
def box(w, h):
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]


def shards(w, h, rng):
    """Cut a box into three convex pieces across its long side."""
    tall = h > w
    L, S = (h, w) if tall else (w, h)
    c1, c2 = sorted(rng.uniform(-.28, .28, 2) * L)
    c1, c2 = min(c1, -.08 * L), max(c2, .08 * L)
    k1, k2 = rng.uniform(-.06, .06, 2) * L
    cuts = [(-L / 2, -L / 2), (c1 - k1, c1 + k1), (c2 - k2, c2 + k2), (L / 2, L / 2)]
    out = []
    for (a0, a1), (b0, b1) in zip(cuts, cuts[1:]):
        pts = [(a0, -S / 2), (b0, -S / 2), (b1, S / 2), (a1, S / 2)]
        out.append([(y, x) for x, y in pts][::-1] if tall else pts)
    return out


def layout():
    mats = ["stone", "wood", "glass", "wood"]
    parts = []
    for i, m in enumerate(mats[:FLOORS]):
        y = i * FLOOR_H
        for x in (.9, 2.4):
            parts.append((m, x, y + .4, .17, .8, None))
        parts.append(("wood" if i < 3 else "stone", 1.65, y + .875, 1.9, .15, i))
    parts.append(("stone", 1.65, FLOORS * FLOOR_H + .2, .5, .4, None))
    return parts


def simulate(seed=0, dtheta=0.0, jitter=0.0, record=True):
    rng = np.random.default_rng(seed)
    space = pymunk.Space()
    space.gravity = (0, -G)
    space.iterations = 30
    space.collision_slop = .002
    floor = pymunk.Segment(space.static_body, (-30, -.5), (40, -.5), .5)
    floor.friction = .9
    space.add(floor)

    bodies, geo, slabs = {}, {}, {}

    def add(mat, pts, pos, angle=0.0, vel=(0, 0), w=0.0, birth=0.0, size=None):
        b = pymunk.Body()
        b.position, b.angle = pos, angle
        s = pymunk.Poly(b, pts)
        s.density = MATS[mat][0] * (1.0 if not size or size[0] < 1 else .6)
        s.friction, s.elasticity = .7, .05
        space.add(b, s)
        b.velocity, b.angular_velocity = vel, w
        i = len(geo)
        s.part = i
        bodies[i] = (b, s)
        geo[i] = dict(mat=mat, pts=pts, birth=birth, death=1e9, mass=b.mass, size=size, y0=b.position.y)
        return i

    for mat, x, y, w, h, slab in layout():
        x += rng.normal(0, jitter) if jitter else 0
        i = add(mat, box(w, h), (x, y + .001), size=(w, h))
        if slab is not None:
            slabs[slab] = i

    theta = THETA0 + dtheta
    ball = pymunk.Body(MASS, pymunk.moment_for_circle(MASS, 0, RADIUS))
    start = (ANCHOR[0] - LENGTH * math.sin(theta), ANCHOR[1] - LENGTH * math.cos(theta))
    ball.position = start
    bs = pymunk.Circle(ball, RADIUS)
    bs.friction, bs.elasticity, bs.part = .5, .2, -1
    space.add(ball, bs, pymunk.PinJoint(space.static_body, ball, ANCHOR, (0, 0)))

    now, broken, forces, armed = [0.0], {}, [], [False]

    pairs = {}      # (part, part) -> [impulse summed over the window, contact point]

    def post_solve(arb, sp, data):
        imp = arb.total_impulse.length
        key = tuple(sorted(getattr(q, "part", -2) for q in arb.shapes))
        hit = pairs.setdefault(key, [0.0, arb.contact_point_set.points[0].point_a])
        hit[0] += imp

    def judge():
        # Single-step impulses jitter wildly in a resting stack, so strength is
        # tested against the force averaged over a short window.
        ball_f = 0.0
        for key, (imp, pt) in pairs.items():
            f = imp / (WINDOW * DT)
            for i in key:
                if i == -1:
                    ball_f = max(ball_f, f)
                elif (armed[0] and i in geo and geo[i]["size"] and i not in broken
                      and f > MATS[geo[i]["mat"]][1]):
                    broken[i] = (now[0], pt.x, pt.y, f)
        pairs.clear()
        if armed[0]:
            forces.append((now[0], ball_f))

    space.on_collision(post_solve=post_solve)
    for _ in range(int(1.0 / DT)):          # settle first: breaking is off, ball held
        ball.velocity = (0, 0)
        ball.position = start
        space.step(DT)
    pairs.clear()
    armed[0] = True
    for i, (b, _) in bodies.items():
        geo[i]["y0"] = b.position.y

    states, events, downs = [], [], {}
    for step in range(int(SIM_END / DT)):
        now[0] = step * DT
        if step % REC == 0:
            for k, i in slabs.items():
                gone = geo[i]["death"] < 1e9 or bodies[i][0].position.y < geo[i]["y0"] - .45
                if gone and k not in downs:
                    downs[k] = now[0]
            if record:
                egrav = sum(g["mass"] * G * (g["y0"] - bodies[i][0].position.y)
                            for i, g in geo.items() if i in bodies and g["birth"] <= now[0])
                states.append(dict(
                    ball=tuple(ball.position), vel=tuple(ball.velocity), egrav=egrav,
                    parts=[(i, b.position.x, b.position.y, b.angle) for i, (b, _) in bodies.items()]))
        space.step(DT)
        if step % WINDOW == WINDOW - 1:
            judge()
        for i, (t, x, y, f) in list(broken.items()):
            if i not in bodies:
                continue
            b, s = bodies.pop(i)
            space.remove(b, s)
            g = geo[i]
            g["death"] = t
            events.append((t, x, y, g["mat"], f))
            for pts in shards(*g["size"], rng):
                cx = sum(p[0] for p in pts) / len(pts)
                cy = sum(p[1] for p in pts) / len(pts)
                local = [(px - cx, py - cy) for px, py in pts]
                j = add(g["mat"], local, b.local_to_world((cx, cy)), b.angle,
                        b.velocity + (rng.normal(0, .5), rng.normal(.3, .4)),
                        b.angular_velocity + rng.normal(0, 3), birth=t)
                geo[j]["y0"] = g["y0"] + cy
    return dict(states=states, geo=geo, events=events, downs=downs, forces=forces)


def trial(degrees):
    r = simulate(dtheta=math.radians(degrees) - THETA0, record=False)
    return degrees, len(r["downs"])


SIM = simulate()
RUNS = []      # filled by monte_carlo() before any frame is drawn


def monte_carlo(angles=(8, 11, 14, 17, 20, 65)):
    """Re-run the real simulation with one input changed, for the end card.
    Call from __main__ only: a Pool started while a module is importing deadlocks."""
    with Pool() as pool:
        RUNS[:] = pool.map(trial, angles)


T_HIT = min(t for t, f in SIM["forces"] if f > 500)
WARP = TimeWarp([(0, -LOAD), (4.5, 0), (8, .28), (13, T_HIT - .06), (22, T_HIT + .34),
                 (29, T_HIT + 1.8), (35.5, T_HIT + 3.0), (38, -LOAD)])
DURATION = WARP.duration
CAM = [  # video time: cx, cy, pixels per metre, follow-ball weight
    (0, (-1.9, 3.7, 108, 0)), (4.5, (-2.2, 3.9, 112, 0)), (7.5, (-4.0, 4.3, 190, .6)),
    (10, (-3.2, 3.8, 170, 1)), (13.5, (.5, 2.3, 225, 0)), (22, (1.6, 1.9, 190, 0)),
    (29.5, (2.6, 1.3, 130, 0)), (35.3, (2.7, 1.3, 126, 0)), (38, (-1.9, 3.7, 108, 0)),
]

# thin out break events so callouts and cracks don't pile up
EVENTS = []
for e in sorted(SIM["events"]):
    if all(e[0] - o[0] > .05 or math.dist(e[1:3], o[1:3]) > .7 for o in EVENTS):
        EVENTS.append(e)
EVENTS = EVENTS[:9]

CALLOUTS = list({e[3]: e for e in reversed(EVENTS)}.values())

_r = np.random.default_rng(3)
DEBRIS = [(t, x, y, _r.normal(1.2, 1.8), _r.normal(1.8, 1.8), _r.uniform(.015, .05), mat)
          for t, x, y, mat, _ in SIM["events"] for _k in range(14)]


# ------------------------------------------------------------ DRAWING
def state_at(sim_t):
    s = SIM["states"]
    return s[min(max(int(sim_t / (DT * REC)), 0), len(s) - 1)]


def ball_now(sim_t):
    """Ball position and velocity, including the winching phase."""
    if sim_t >= 0:
        s = state_at(sim_t)
        return s["ball"], s["vel"]
    th = THETA_START + (THETA0 - THETA_START) * smooth((sim_t + LOAD) / LOAD)
    return (-LENGTH * math.sin(th), ANCHOR[1] - LENGTH * math.cos(th)), (0, 0)


def energy(theta):
    return MASS * G * LENGTH * (1 - math.cos(theta))


def crane(c, cam):
    z = .9
    mast = -7.4
    for x in (mast - .25, mast + .25):
        c.line(cam.p(x, 0, z), cam.p(x, 8.5, z), width=3.5)
    for k in range(11):
        y = k * .75
        c.line(cam.p(mast - .25, y, z), cam.p(mast + .25, y + .75, z), width=1.6)
    c.extrude(cam, [(mast - .3, 8.0), (.25, 8.0), (.25, 8.25), (mast - .3, 8.5)], .4, STONE, z=.3)
    c.extrude(cam, [(mast - .8, 0), (mast + .8, 0), (mast + .8, .3), (mast - .8, .3)], 1.6, STONE, z=z)
    c.circle(*cam.p(*ANCHOR), .12 * cam.ppm, fill=STONE)


def tower(c, cam, sim_t):
    s = state_at(max(sim_t, 0))
    items = []
    for i, x, y, a in s["parts"]:
        g = SIM["geo"][i]
        if g["birth"] <= max(sim_t, 0) < g["death"]:
            ca, sa = math.cos(a), math.sin(a)
            pts = [(x + px * ca - py * sa, y + px * sa + py * ca) for px, py in g["pts"]]
            items.append((abs(x - cam.cx), pts, g))
    for _, pts, g in sorted(items, key=lambda v: -v[0]):
        depth = 1.0 if g["size"] and g["size"][0] > 1 else .5
        c.extrude(cam, pts, depth, MATS[g["mat"]][2])


def debris(c, cam, sim_t):
    for t, x, y, vx, vy, r, mat in DEBRIS:
        a = sim_t - t
        if a <= 0:
            continue
        land = (vy + math.sqrt(vy * vy + 2 * G * max(y - r, 0))) / G
        a = min(a, land)
        px, py = x + vx * a, y + vy * a - .5 * G * a * a
        R = r * cam.ppm
        sx, sy = cam.p(px, py)
        ang = a * 9 + x * 7
        c.poly([(sx + R * math.cos(ang + k * 2.1), sy + R * math.sin(ang + k * 2.1)) for k in range(3)],
               fill=MATS[mat][2], width=1.2)


def panel(c, theta, active, alpha):
    """Live graph plus governing equations; the active equation is dark."""
    if alpha <= .01:
        return
    x0, x1, y0, y1 = 130, 950, 1530, 1390
    c.ctx.rectangle(0, 1318, W, H - 1318)
    c.ctx.set_source_rgba(*SKY, .9 * alpha)
    c.ctx.fill()
    top = energy(THETA0) * 1.15
    pt = lambda th: (x0 + (x1 - x0) * th / (THETA0 * 1.08), y0 - (y0 - y1) * energy(th) / top)
    curve = [pt(theta * i / 40) for i in range(41)]
    c.poly(curve + [(curve[-1][0], y0), (x0, y0)], fill=rgb("#E9E1D8"), stroke=None, alpha=alpha)
    c.poly(curve, stroke=rgb("#8A6D5B"), width=3, alpha=alpha, close=False)
    c.circle(*curve[-1], 7, fill=INK, alpha=alpha)
    c.arrow((x0, y0), (x1 + 30, y0), INK, 2, alpha)
    c.arrow((x0, y0), (x0, y1 - 30), INK, 2, alpha)
    c.text(x0 - 12, y1 - 30, r"$U\ (\mathrm{kJ})$", 24, align=1, alpha=alpha)
    c.text(x1 + 30, y0 + 34, r"$\theta$", 26, align=1, alpha=alpha)
    v = math.sqrt(2 * G * LENGTH * (1 - math.cos(THETA0)))
    lines = [
        r"$U = mgL(1-\cos\theta) = %.1f\ \mathrm{kJ}$" % (energy(theta) / 1000),
        r"$v_{max} = \sqrt{2gL(1-\cos\theta_0)} = %.1f\ \mathrm{m/s}$" % v,
        r"$\ddot{\theta} = -(g/L)\,\sin\theta \qquad L = %.1f\ \mathrm{m},\ m = %d\ \mathrm{kg}$" % (LENGTH, MASS),
    ]
    for i, s in enumerate(lines):
        c.text(W / 2, 1600 + i * 66, s, 32, INK if i == active else GREY, alpha=alpha)


def end_card(c, alpha):
    if alpha <= .01:
        return
    n = len(SIM["downs"])
    c.ctx.rectangle(0, 1240, W, H - 1240)
    c.ctx.set_source_rgba(*SKY, .93 * alpha)
    c.ctx.fill()
    released = state_at(T_HIT + 3.0)["egrav"]
    c.text(W / 2, 1325, ("TOWER DOWN" if n == FLOORS else "STILL STANDING") + r" $\cdot$ %d/%d floors" % (n, FLOORS),
           52, GREEN_TXT, bold=True, alpha=alpha)
    c.text(W / 2, 1385, r"ball brought %.1f kJ $\cdot$ gravity released %.1f kJ" % (energy(THETA0) / 1000, released / 1000),
           30, alpha=alpha)
    c.text(W / 2, 1455, "Same tower, pulled back less. Re-simulated:", 30, RED, alpha=alpha)
    for k, (deg, m) in enumerate(RUNS):
        x = 190 + k * 125
        h = 190 * m / FLOORS
        c.line((x, 1690), (x + 80, 1690), alpha=alpha)
        if m:
            c.poly([(x, 1690), (x + 80, 1690), (x + 80, 1690 - h), (x, 1690 - h)],
                   fill=GREEN if m == FLOORS else STONE, width=2, alpha=alpha)
        c.text(x + 40, 1676 - h, "%d/%d" % (m, FLOORS), 26, alpha=alpha)
        c.text(x + 40, 1728, r"$%d\!^\circ$" % deg, 26, GREY, alpha=alpha)
    c.text(W / 2, 1772, "floors down at each release angle", 22, GREY, alpha=alpha)


def draw(c, vt):
    sim_t, rate = WARP(vt)
    rewinding = rate < -.01
    bpos, bvel = ball_now(sim_t)
    cx, cy, ppm, follow = keyframes(CAM, vt)
    cx += (bpos[0] - cx) * follow
    cy += (bpos[1] - cy) * follow
    cam = Camera(cx, cy, ppm)

    scenery(c, cam)
    crane(c, cam)
    tower(c, cam, sim_t)

    theta = math.atan2(-bpos[0], ANCHOR[1] - bpos[1])
    b = cam.p(*bpos)
    if 0 <= sim_t and not rewinding:       # path so far
        for k in range(int(sim_t / .07)):
            c.circle(*cam.p(*state_at(k * .07)["ball"]), 4, fill=RED, stroke=None, alpha=.45)
    if sim_t < 0:                          # winch rope
        c.line(cam.p(-7.4, 3.0, .6), cam.p(*bpos), GREY, 2)
    c.line(cam.p(*ANCHOR), b, width=4)
    R = RADIUS * ppm
    c.circle(*b, R, fill=BALL, width=3)
    c.circle(b[0] - R * .35, b[1] - R * .35, R * .18, fill=rgb("#D9787A"), stroke=None)
    debris(c, cam, sim_t)

    speed = math.hypot(*bvel)
    if 0 <= sim_t < T_HIT and not rewinding:       # force and velocity vectors
        tip = cam.p(bpos[0] + bvel[0] * .18, bpos[1] + bvel[1] * .18)
        c.arrow(b, tip)
        ly = tip[1] - 14 if math.dist(b, tip) > R + 70 else b[1] - R - 24
        c.text(tip[0], ly, r"$v = %.1f\ \mathrm{m/s}$" % speed, 28, RED, halo=6)
        c.arrow(b, (b[0], b[1] + R + 60), INK, 2.5)
        c.text(b[0], b[1] + R + 90, r"$mg$", 28, halo=6)
        c.text(W / 2, 260, r"$m\,\dot{\mathbf{v}} = m\mathbf{g} + \mathbf{T}$", 40,
               alpha=clamp((vt - 8) / .5))

    if not rewinding:
        for t, x, y, mat, f in CALLOUTS:
            tv = WARP.video_time_of(t)
            if tv is not None:
                sx, sy = cam.p(x, y)
                label(c, clamp(sx, 150, W - 150), sy - 40, mat.upper(),
                      r"$F = %.0f\ \mathrm{kN} > %.0f\ \mathrm{kN}$" % (f / 1000, MATS[mat][1] / 1000),
                      MATS[mat][3], vt - tv)

    # HUD: the headline number changes with the story
    s = state_at(max(sim_t, 0))
    standing = FLOORS - sum(t <= sim_t for t in SIM["downs"].values())
    right = r"$\mathrm{KE} = %.1f\ \mathrm{kJ}$" % (.5 * MASS * speed * speed / 1000)
    color = RED
    if sim_t < 0:
        mid, sub = r"$U = %.1f\ \mathrm{kJ}$" % (energy(theta) / 1000), "stored by the winch"
        right = r"$\theta = %d\!^\circ$" % round(math.degrees(theta))
    elif sim_t < T_HIT:
        mid, sub = r"$v = %.1f\ \mathrm{m/s}$" % speed, "ball speed"
    elif sim_t < T_HIT + .3:
        f = max([f for t, f in SIM["forces"] if t <= sim_t] or [0])
        mid, sub = r"$F = %.0f\ \mathrm{kN}$" % (f / 1000), "peak force on the ball"
        right = "floors"
    else:
        mid, sub, color = r"$E_{grav} = %.1f\ \mathrm{kJ}$" % (s["egrav"] / 1000), "released by gravity", GREEN_TXT
        right = "floors"
    hud(c, sim_t + LOAD, rate, mid, sub, right, color,
        dots=(standing, FLOORS) if sim_t >= T_HIT else None)

    intro = max(1 - smooth((vt - 5.0) / .8), smooth((vt - (DURATION - .8)) / .7))
    c.text(W / 2, 200, "Wrecking ball, real physics", 62, bold=True, alpha=intro, halo=12)
    c.text(W / 2, 250, r"500 kg on a 6 m cable $\cdot$ wood, glass, stone that really break", 28, GREY, alpha=intro, halo=9)
    panel(c, theta if sim_t < 0 else THETA0, 0 if sim_t < 0 else 1,
          max(1 - smooth((vt - 5.6) / .8), smooth((vt - (DURATION - 1.0)) / .8)))
    end_card(c, smooth((vt - 29.5) / .6) * (1 - smooth((vt - 35.3) / .4)))


def cues():
    out = [(t, "tick", 1.0) for t in np.arange(.2, 4.4, .22)]
    out.append((WARP.video_time_of(T_HIT) - 2.2, "whoosh", 1.0))
    out.append((WARP.video_time_of(T_HIT), "thud", 1.0))
    out += [(WARP.video_time_of(t), MATS[m][4], .9) for t, _, _, m, _ in EVENTS]
    out += [(29.6, "chime", 1.0), (35.6, "whoosh", .8)]
    return out


if __name__ == "__main__":
    monte_carlo()
    print("impact at sim %.2fs, floors down %d, sweep %s" % (T_HIT, len(SIM["downs"]), RUNS))
    render(draw, DURATION, cues())
