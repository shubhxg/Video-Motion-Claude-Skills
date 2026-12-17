---
name: physics-sim-reel
description: Makes 30-45 s vertical (9:16) physics-simulation reels in a clean textbook style with live equations, slow motion, things that break, and a seamless loop. Use for "game X with real physics", engineering or physics shorts, simulation Reels/TikToks/Shorts, or a video like the Angry Birds physics-engine reel, even if no style is named.
---

# Physics sim reel

A short where a mechanism really runs: load, release, fly, smash, verdict,
rewind. It looks like an animated textbook figure and every number is computed
from the simulation on screen.

Read `references/style-guide.md` first: palette, layout, camera and timing.

## Fixed specs
- 1080x1920, 30 fps, H.264 + AAC MP4.
- **30 to 45 seconds**, 38 by default. `render()` refuses anything else.
- One continuous shot, loops seamlessly, no voice-over, no presenter.

## Workflow

### 1. Pin down the idea
Take the subject from the request. If it is open, pick one and say so. A good
one has a mechanism that stores energy (cable, spring, ramp, piston), a path
you can write an equation for, something that fails at a threshold, and a
count the viewer can root for. Examples: trebuchet vs wall, bowling strike,
car vs barrier, domino chain reaching a bell, bridge loaded until it snaps.
Use original objects and titles rather than another company's characters.

### 2. Write the physics before the pictures
List masses, lengths, strengths and 3-4 governing equations, and estimate
speed and energy by hand so you can tell when the sim is wrong. Every figure
and caption has to be true of the run. Where a value is a design choice (break
strength) or a flourish (dust particles), do not present it as measured. Say
what the model leaves out (the demo is a 2D rigid-body sim drawn in 2.5D).

### 3. Build the scene
```bash
pip install pymunk cairocffi numpy matplotlib   # plus ffmpeg on PATH
cp <skill>/scripts/engine.py <skill>/scripts/example_wrecking_ball.py <workdir>/
```
Keep `engine.py`; rewrite the scene file. It shows the whole pattern:

1. **Simulate once** at 2400 Hz and record states. Rendering only reads them,
   which is what makes slow motion, rewind and sound cues easy.
2. **`TimeWarp`**: keys of (video s, sim s). Put the keys relative to the
   measured impact time, not a guessed one.
3. **`CAM`**: keys of (video s, (x, y, pixels per metre, follow weight)).
4. **`draw(canvas, vt)`**: scenery, objects, vectors and callouts, HUD, title,
   panel, result card.
5. **`monte_carlo()`**: re-run with one input changed for the closing twist.

For a mechanism pymunk cannot do (rope, fluid, soft body), write the
integrator in the scene file and record states in the same shape.

### 4. Check stills, then render
Run the simulation and read its events before drawing anything: what broke,
when, with what force. Then:
```bash
python3 scene.py --stills 0,7,11,15,25,33,37.9   # look at every one
python3 scene.py --out reel.mp4
```
In the stills, check that numbers agree with the hand estimate, labels do not
collide, nothing hides the top bar, the subject is framed in every beat, and
the first and last frames match. The demo renders in about a minute on 2 cores.

## Traps found while building this
- **Everything shatters at t=0 or all at once.** Single-step contact impulses
  in a resting stack are noisy. Settle first with breaking off, average force
  over about 8 ms, and set strengths from the printed peak forces.
- **Script hangs at start.** A multiprocessing Pool created at import time
  deadlocks; call `monte_carlo()` under `__main__`.
- **Result chart is one full bar.** Small nudges may not change the outcome.
  Sweep the input until the chart shows where the behaviour changes, and word
  the caption to match what was actually varied.
- **Impact goes by too fast.** Give the hit and collapse about 40% of the video.

## Delivering
Send the MP4 with one line on what was simulated and any simplification that
matters. Suggest a caption and hashtags only if asked.
