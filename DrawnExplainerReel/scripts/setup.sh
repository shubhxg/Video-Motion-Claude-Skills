#!/bin/bash
# One-time setup: Python libs, fonts (Poppins, Courier Prime, Instrument Serif, Caveat), Kokoro voice model.
# usage: bash setup.sh <models_dir>
set -e
M=${1:-$HOME/models}; mkdir -p "$M" ~/.fonts /tmp/fnt
pip install -q --break-system-packages cairocffi kokoro-onnx soundfile scipy numpy fonttools brotli
cd /tmp/fnt
for p in poppins courier-prime instrument-serif caveat; do npm pack -q @fontsource/$p >/dev/null 2>&1; done
for f in fontsource-*.tgz; do d=${f%.tgz}; mkdir -p $d && tar xzf $f -C $d --strip-components=1; done
python3 - <<'PY'
from fontTools.ttLib import TTFont
import glob, os
for w in ["poppins-latin-400-normal","poppins-latin-500-normal","poppins-latin-600-normal","courier-prime-latin-400-normal",
          "courier-prime-latin-700-normal","instrument-serif-latin-400-normal","instrument-serif-latin-400-italic","caveat-latin-700-normal"]:
    f = glob.glob(f"*/files/{w}.woff2")
    if f: t = TTFont(f[0]); t.flavor = None; t.save(os.path.expanduser(f"~/.fonts/{w}.ttf"))
PY
fc-cache -f >/dev/null
[ -f "$M/kokoro-v1.0.onnx" ] || curl -sL -o "$M/kokoro-v1.0.onnx" https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f "$M/voices-v1.0.bin" ] || curl -sL -o "$M/voices-v1.0.bin" https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
fc-list : family | grep -i -E "poppins|courier prime|instrument|caveat"; ls -la "$M"
