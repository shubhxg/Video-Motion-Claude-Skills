<div align="left">

# Physics Sim Reel Skill

**Turn a "what if" into a 30 to 45-second vertical physics-simulation reel, made with Claude.**

</div>

| Setup | Swing | Impact | Collapse | Result |
|---|---|---|---|---|
| <img src="screenshots/1-setup.png" alt="Title, crane, tower and live energy graph"> | <img src="screenshots/2-swing.png" alt="Ball in mid-swing with velocity and gravity arrows"> | <img src="screenshots/3-impact.png" alt="Impact with material strength callouts"> | <img src="screenshots/4-collapse.png" alt="Tower breaking apart in slow motion"> | <img src="screenshots/5-result.png" alt="Result card with re-simulated angles"> |

Watch the 38-second sample: [`demo.mp4`](demo.mp4)

## What it makes

- A textbook-style drawing: off-white paper, thin outlines, LaTeX fonts and live equations
- A real simulation, with things that break when the force passes their strength
- One continuous camera shot with slow motion, a result card and a rewind that loops
- Sound effects generated from the simulation (no voice-over)

## How to use

Add `physics-sim-reel.skill` to Claude, then ask **"make a trebuchet vs castle wall reel"**

To run the sample yourself:

```bash
pip install pymunk cairocffi numpy matplotlib   # also needs ffmpeg and the cairo library
cd scripts
python3 example_wrecking_ball.py --stills 0,11,15,33   # quick frames
python3 example_wrecking_ball.py --out reel.mp4        # full video, about a minute on 2 cores
```

## Files

- `physics-sim-reel.skill`: the full skill package. Upload this to Claude.
- `skill.md`: the skill's instructions, for reading on GitHub.
- `references/style-guide.md`: colours, layout, camera, timing and story beats.
- `scripts/`:
  - `engine.py`: drawing, camera, slow motion, top bar, sound and video encoding
  - `example_wrecking_ball.py`: the sample scene; copy it for each new topic
- `screenshots/` and `demo.mp4`: output from the sample scene

## Good to know

- The sample is a 2D rigid-body simulation drawn to look 3D.
- Break strengths are design values, not measured material data, and the tower falls very easily.
- The visual style follows a [reel by @engineering_magic0](https://www.instagram.com/reel/DfXsbRLROcD/). The scene, code and sounds here are original.
