<div align="left">

# Drawn Explainer Reel Skill

**Turn any topic into a 30 to 45-second vertical Instagram reel with hand-drawn motion, made with Claude.**

<img width="1568" alt="Preview" src="preview.png" />

</div>

## What it makes

- White paper background with floating illustrated cards, typewriter index cards and pixel art
- Hand-drawn circles, underlines, arrows and doodles that draw themselves on
- Calm narration with pencil, shutter and swoosh sound effects (no music)
- A corner badge with your photo and handles, plus a "follow me" end card
- A ready-to-post caption

## How to use

Ask Claude **"make a reel about Hick's Law"**

To brand it as your own, replace `assets/avatar.png` inside the `.skill` file and change the handles in `SKILL.md` and `scripts/render_example.py`.

## Files

- `drawn-explainer-reel.skill`: the full skill package (instructions, render and sound scripts, avatar). Upload this to Claude.
- `skill.md`: the skill's instructions, for reading on GitHub.
- `scripts/`: the same scripts that are inside the package:
  - `setup.sh`: one-time install of Python packages, fonts and the voice model
  - `voice.py`: narrates `script.json` and writes the line timings
  - `render_example.py`: draws every frame with cairo; copy it and rewrite the scene functions for each new topic
  - `mix_example.py`: mixes narration with pencil, shutter and swoosh sounds
  - `build.sh`: renders the scenes, mixes the audio and joins the final MP4
- `assets/`: `avatar.png` (the corner badge photo) and `script_example.json` (a sample script)

## Requirements for Claude (installed automatically on first run)

- Python 3.10+, Node.js and ffmpeg
- Python packages: cairocffi, kokoro-onnx, soundfile, scipy, numpy
- Fonts: Poppins, Courier Prime, Instrument Serif, Caveat
- Kokoro voice model (about 340 MB, downloaded once)
