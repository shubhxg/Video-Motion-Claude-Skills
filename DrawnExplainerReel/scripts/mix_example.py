import json, numpy as np, soundfile as sf, math
from scipy.signal import resample_poly, butter, lfilter
import render as R

SR = 48000; L = R.L; TOT = R.TOTAL; N = int(TOT * SR); rng = np.random.default_rng(2)

def add(buf, t, x, g=1.0):
    s = int(t * SR)
    if s < 0 or s >= len(buf): return
    n = min(len(x), len(buf) - s); buf[s:s + n] += g * x[:n]

def bp(x, lo, hi):
    b, a = butter(2, [lo / (SR / 2), hi / (SR / 2)], 'band'); return lfilter(b, a, x)

def pencil(dur):
    n = int(dur * SR); x = bp(rng.standard_normal(n), 2500, 7000)
    t = np.arange(n) / SR; grain = 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * (9 + 3 * rng.random()) * t))
    return x * grain * np.minimum(1, t / 0.03) * np.minimum(1, (dur - t) / 0.06)

def click():
    n = int(0.035 * SR); t = np.arange(n) / SR
    return bp(rng.standard_normal(n), 1500, 6000) * np.exp(-t * 160) + 0.5 * np.sin(2 * np.pi * 900 * t) * np.exp(-t * 220)

def shutter(): return np.concatenate([click() * 1.4, np.zeros(int(0.06 * SR)), click()])

def swoosh(d=0.4):
    n = int(d * SR); t = np.arange(n) / SR; return bp(rng.standard_normal(n), 300, 2500) * np.sin(np.pi * t / d) ** 2

voice = np.zeros(N)
for l in L:
    if l['i'] >= len(json.load(open('script.json'))): continue
    a, sr = sf.read(f"audio/l{l['i']:02d}.wav"); add(voice, l['start'], resample_poly(a, 2, 1))

sfx = np.zeros(N)
wt = lambda i, txt: R.word_times(i, txt.split())
st = lambda i: R.scene_span(i)[0]
P = []
w = wt(0, 'Two apps. Same features. Same bugs.'); P += [(w[2], .45), (w[5] + .1, .5)]
w = wt(1, 'Yet people swear the beautiful one is easier to use.'); P += [(w[4] + .25, .6)]
w = wt(2, 'That’s the aesthetic- usability effect.'); P += [(w[3] + .2, .5)]
w = wt(5, 'But here’s the catch. Beauty can hide real problems.'); P += [(w[8] - .3, .8), (w[8] + .15, .5), (w[8] + .5, .6)]
w = wt(7, 'So watch what people do, not just what they say.'); P += [(w[4] + .15, .55), (w[9] + .1, .3)]
w = wt(8, 'Make it beautiful. Then make sure it works.'); P += [(w[2] + .1, .45), (w[7] + .2, .6)]
for i in (3, 4, 6):
    me = R.S[i]['scene']; sp = R.FRONTS[me]; body = sp['body']; n = len(body)
    span = L[i]['dur'] * (0.35 if me == 'card_test' else 0.92)
    pos = body.find(sp['mark']) + len(sp['mark']); tm = L[i]['start'] + span * pos / n + 0.1
    P += [(tm, .55)] + ([(tm + .9, .4)] if me == 'card_test' else [])
    for k, ch in enumerate(body):
        pass  # typing clicks removed
    add(sfx, st(i) + 0.05, swoosh(0.45), 0.12)
for t0, d in P: add(sfx, t0, pencil(d), 0.05)
add(sfx, st(1) + 1.0, shutter(), 0.22); add(sfx, st(8) + 0.8, shutter(), 0.22)
for i in (2, 5, 7, 8, 9): add(sfx, st(i), swoosh(0.35), 0.08)
w = wt(9, 'Follow me for more such informative content.'); add(sfx, w[0] + .35, pencil(.6), 0.05)
for i, durb in ((2, 1.9), (7, 1.4)):
    for k in range(40):
        f = 1200 + rng.random() * 1800; n = int(0.05 * SR); t = np.arange(n) / SR
        add(sfx, st(i) + 0.15 + durb * k / 40, np.sin(2 * np.pi * f * t) * np.exp(-t * 70), 0.02)

# music: warm e-piano, 92 bpm, Dmaj9 - Bm7 - Gmaj7 - A6
beat = 60 / 92; m = lambda n: 440 * 2 ** ((n - 69) / 12)
def ep(f, d, a):
    n = int(d * SR); t = np.arange(n) / SR; env = np.exp(-t * 1.8) * (1 - np.exp(-t * 300))
    return a * env * np.sin(2 * np.pi * f * t + 0.8 * np.sin(2 * np.pi * f * t) * np.exp(-t * 3))
music = np.zeros(N); chords = [[50, 57, 61, 64, 66], [47, 54, 57, 62], [43, 54, 59, 62, 66], [45, 52, 57, 61, 64]]
pos = 0.0; k = 0
while pos < TOT:
    c = chords[k % 4]; add(music, pos, ep(m(c[0] - 12), 3.2, 0.5))
    for b in (0, 1.5, 2, 3):
        for j, nn in enumerate(c[1:]): add(music, pos + b * beat + j * 0.012, ep(m(nn), 1.4, 0.09 if b else 0.12))
    for b in range(8):
        n = int(0.04 * SR); t = np.arange(n) / SR
        add(music, pos + b * beat / 2, bp(rng.standard_normal(n), 6000, 12000) * np.exp(-t * 90), 0.05 if b % 2 else 0.025)
    pos += 4 * beat; k += 1
t = np.arange(N) / SR; music *= np.minimum(1, np.minimum(t / 0.8, (TOT - t) / 1.5))
envv = np.convolve(np.abs(voice), np.ones(4800) / 4800, 'same'); music *= 1 - 0.5 * np.clip(envv / 0.05, 0, 1)
mix = voice + sfx; mix /= np.max(np.abs(mix)) * 1.05
sf.write('audio/mix_raw.wav', np.stack([mix, mix], 1), SR)
print('ok', len(P), 'pencil marks')
