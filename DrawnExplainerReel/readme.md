<div align="left">

# Drawn Explainer Reel Skill

**Turn any topic into a 30 to 50-second vertical Instagram reel with hand-drawn motion and 8-bit game moments, made with Claude.**

<img width="1568" alt="Preview" src="preview.png" />

</div>

## What it makes

- White paper background with floating illustrated cards, typewriter index cards and pixel art
- An 8-bit game layer: pixel sprites, a pixel font, a maze, and a HUD with a counter and hearts
- Hand-drawn circles, underlines, arrows and doodles that draw themselves on
- Calm narration with pencil, swoosh and chiptune sound effects (no music)
- A "follow me" end card with your photo and handles
- A ready-to-post caption

## Built for Instagram's interface

Instagram covers the top, bottom and right edge of a reel with its own buttons and caption, and crops the sides on tall phones. The skill keeps all text and key visuals inside a safe zone (x 100-900, y 270-1480 on the 1080x1920 frame) and puts no name pill on screen. Before every render, it runs `lint_layout.py` to check for:
- text outside the safe zone
- text overlapping other text
- pixel sprites overlapping text

The render only goes ahead once the checker reports zero problems.

## How to use

Ask Claude **"make a reel about Hick's Law"**

To brand it as your own, replace `assets/avatar.png` inside the `.skill` file and change the handles on the end card (`scene_end` in `scripts/render_example.py`) and in `SKILL.md`.

## Files

- `drawn-explainer-reel.skill`: the full skill package (instructions, render and sound scripts, avatar). Upload this to Claude.
- `skill.md`: the skill's instructions, for reading on GitHub.
- `scripts/`: the same scripts that are inside the package:
  - `setup.sh`: one-time install of Python packages, fonts and the voice model
  - `voice.py`: narrates `script.json` and writes the line timings
  - `render_example.py`: draws every frame with cairo (the feature-creep reel); copy it and rewrite the scene functions for each new topic
  - `pixel.py`: pixel sprites, a 5x7 pixel font and a maze generator for the 8-bit moments
  - `lint_layout.py`: checks the safe zone, text overlaps and sprite overlaps across the whole film; run it before every render
  - `mix_example.py`: mixes the narration with pencil, swoosh and 8-bit sound effects
  - `build.sh`: renders the scenes, mixes the audio and joins the final MP4
- `assets/`: `avatar.png` (the corner badge photo) and `script_example.json` (a sample script)

## Requirements for Claude (installed automatically on first run)

- Python 3.10+, Node.js and ffmpeg
- Python packages: cairocffi, kokoro-onnx, soundfile, scipy, numpy
- Fonts: Poppins, Courier Prime, Instrument Serif, Caveat
- Kokoro voice model (about 340 MB, downloaded once)
