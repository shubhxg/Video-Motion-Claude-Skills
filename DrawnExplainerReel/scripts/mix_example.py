import json, numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, lfilter
import render as R
SR = 48000; L = R.L; TOT = R.TOTAL; N = int(TOT * SR); rng = np.random.default_rng(4); S = R.S
def add(buf, t, x, g=1.0):
    s = int(t * SR)
    if s < 0 or s >= len(buf): return
    n = min(len(x), len(buf) - s); buf[s:s + n] += g * x[:n]
def bp(x, lo, hi): b, a = butter(2, [lo / (SR / 2), hi / (SR / 2)], 'band'); return lfilter(b, a, x)
def sq(f, d, duty=0.5, decay=6.0, f2=None):
    n = int(d * SR); t = np.arange(n) / SR
    ff = f if f2 is None else f * (f2 / f) ** (t / d)
    ph = np.cumsum(ff) / SR; w = np.where((ph % 1) < duty, 1.0, -1.0)
    return w * np.exp(-t * decay) * np.minimum(1, t / 0.004)
def noise(d, lo=200, hi=6000, decay=5.0):
    n = int(d * SR); t = np.arange(n) / SR; return bp(rng.standard_normal(n), lo, hi) * np.exp(-t * decay)
def pencil(d):
    n = int(d * SR); t = np.arange(n) / SR; x = bp(rng.standard_normal(n), 2500, 7000)
    return x * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 10 * t))) * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.06)
def swoosh(d=0.4):
    n = int(d * SR); t = np.arange(n) / SR; return bp(rng.standard_normal(n), 300, 2500) * np.sin(np.pi * t / d) ** 2
def arp(notes, step=0.07, d=0.12, g=1.0):
    out = np.zeros(int((len(notes) * step + d) * SR))
    for k, f in enumerate(notes):
        x = sq(f, d, 0.25, 10); s = int(k * step * SR); out[s:s + len(x)] += x
    return out * g
voice = np.zeros(N); sfx = np.zeros(N)
for l in L:
    if not S[l['i']]['say']: continue
    a, sr = sf.read(f"audio/l{l['i']:02d}.wav"); add(voice, l['start'], resample_poly(a, 2, 1))
B = 0.035   # chiptune level
# scene swooshes + pencil marks on headline words
for i, sc in enumerate(S):
    st = R.scene_span(i)[0]
    if i and sc['scene'] != S[i - 1]['scene']: add(sfx, st, swoosh(0.4), 0.08)
    if sc.get('head'):
        wt = R.word_times(i, sc['head'].split())
        for k, m in enumerate(sc.get('mk', [])):
            if m < len(wt): add(sfx, wt[m] + (0.2 if k == 0 else 0.1), pencil(0.5 if k == 0 else 0.4), 0.045)
# rocket: liftoff rumble, icon blips rising in pitch, stall slide-whistle, crash
add(sfx, R.T_LIFT - 0.1, noise(1.8, 60, 900, 1.4), 0.22)
add(sfx, R.T_LIFT, sq(220, 0.5, 0.5, 3, 660), B * 0.8)
for k, (ta, name, *_ ) in enumerate(R.ATTACH): add(sfx, ta, sq(440 * 2 ** (k / 14), 0.09, 0.25, 18), B)
add(sfx, R.T_STALL, sq(900, 0.85, 0.5, 1.0, 120), B * 1.1)
add(sfx, R.T_CRASH, noise(1.2, 60, 5000, 3.5), 0.6); add(sfx, R.T_CRASH, sq(110, 0.6, 0.5, 4, 40), B * 2)
for k in range(3): add(sfx, R.T_CRASH + 0.4 + k * 0.33, sq(392 / (1.26 ** k), 0.22, 0.5, 6), B * 1.4)  # sad trombone-ish blips
# card: tick per usage block
tm = None
sp = R.FRONTS['card_pendo']; body = sp['body']; i = 3; span = L[i]['dur'] * 0.92
tm = L[i]['start'] + span * (body.find(sp['mark']) + len(sp['mark'])) / len(body) + 0.1
add(sfx, tm, pencil(0.55), 0.05); add(sfx, tm + 0.9, pencil(0.4), 0.05)
for k in range(5): add(sfx, tm + 0.3 + k * 0.12, sq(660 if k == 0 else 220, 0.07, 0.25, 20), B)
# maze footsteps + "?" bonks
for k in range(int((R.MZ1 - R.MZ0) * 7)): add(sfx, R.MZ0 + 0.4 + k / 7, sq(180 + 40 * (k % 2), 0.03, 0.5, 40), B * 0.6)
for tg in R.MTARGETS:
    j = R.ROUTE.index(tg); tj = R.MZ0 + 0.4 + (R.MZ1 - R.MZ0 - 0.4) * j / (len(R.ROUTE) - 1)
    add(sfx, tj, sq(520, 0.12, 0.5, 10, 300), B)
# churn: "?" pops, heart breaks, game-over jingle
for t0, k in R.CUST:
    add(sfx, t0 + R.WALK, sq(700, 0.08, 0.25, 14, 900), B * 0.8)
    add(sfx, R.cust_exit(k) - 0.1, arp([523, 392], 0.09, 0.14), B * 1.2)
add(sfx, R.cust_exit(3) - 0.15, arp([392, 330, 262, 196], 0.14, 0.22), B * 1.4)
# knife: clunk, slice, ding
add(sfx, R.T_SWISS + 0.35, sq(140, 0.18, 0.5, 12), B * 2); add(sfx, R.T_SWISS + 0.35, noise(0.15, 200, 1500, 20), 0.15)
add(sfx, R.T_SLICE, noise(0.25, 2500, 9000, 8), 0.25); add(sfx, R.T_SLICE + 0.22, arp([1047, 1568], 0.06, 0.25), B * 1.2)
# level up: XP fills, chest, fanfare, hearts refill
for tk, f in ((R.T_SHIP, 523), (R.T_LISTEN, 659), (R.T_EARN, 784)): add(sfx, tk, arp([f, f * 1.25], 0.05, 0.1), B)
for k in range(4): add(sfx, L[7]['start'] + 0.3 + k * 0.35, sq(880, 0.06, 0.25, 20), B * 0.8)
add(sfx, R.T_EARN + 0.2, arp([988, 1319], 0.05, 0.16), B * 1.2)
add(sfx, R.T_LVL, arp([523, 659, 784, 1047, 784, 1047], 0.08, 0.16), B * 1.6)
# final launch whoosh
add(sfx, L[8]['start'] + 0.6, sq(200, 1.0, 0.5, 1.5, 1200), B); add(sfx, L[8]['start'] + 0.6, noise(1.3, 60, 1200, 1.5), 0.18)
w = R.word_times(9, 'Follow me for more such informative content.'.split()); add(sfx, w[0] + .35, pencil(.6), 0.05)
mix = voice + sfx; mix /= np.max(np.abs(mix)) * 1.05
sf.write('audio/mix_raw.wav', np.stack([mix, mix], 1), SR); print('ok')
