"""Narrate script.json line by line with Kokoro, write audio/lNN.wav and timing.json.
usage: python voice.py <models_dir> [voice=af_heart] [speed=0.95]
"""
import json, os, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
M = sys.argv[1]; V = sys.argv[2] if len(sys.argv) > 2 else 'af_heart'; SP = float(sys.argv[3]) if len(sys.argv) > 3 else 0.95
k = Kokoro(f'{M}/kokoro-v1.0.onnx', f'{M}/voices-v1.0.bin'); os.makedirs('audio', exist_ok=True)
S = json.load(open('script.json')); out = []; t = 0.6
for i, l in enumerate(S):
    a, sr = k.create(l['say'], voice=V, speed=SP, lang='en-gb' if V.startswith('b') else 'en-us')
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 240):idx[-1] + 480]
    sf.write(f'audio/l{i:02d}.wav', a, sr); d = len(a) / sr
    out.append(dict(i=i, start=round(t, 3), dur=round(d, 3))); t += d + 0.75
json.dump(dict(lines=out, total=round(t + 1.4, 3)), open('timing.json', 'w'), indent=1)
print('narration', round(t, 2), 's; with end card about', round(t + 1.4 + 3.4, 2), 's')
