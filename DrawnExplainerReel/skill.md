---
name: drawn-explainer-reel
description: "Make a 30-50 s vertical Instagram explainer reel in Shubh's drawn-motion style: white paper, floating cards, typewriter index cards, pixel art and game HUDs, hand-drawn marks, narration and a follow end card. Use for 'make a reel about X'."
---

# Drawn explainer reel

A 1080x1920, 30 fps MP4 that explains one idea (a Law of UX, a product or design concept) in 30-50 s.
Everything is drawn in code with cairo, so a full render takes about a minute and changes are cheap.
The reference build is `scripts/render_example.py` (the "feature creep" reel, an 8-bit story with a rocket, a maze and a level-up).
It already follows every layout rule below. Copy it and rewrite only the scene functions; keep the toolkit parts as they are.

## Layout rules (mandatory: check them on every reel)

Instagram draws its own interface over the reel: the clock, back arrow and "+" along the top, the like/comment/share/save buttons down the right side, and the profile, remix avatar and caption along the bottom. Phones that are taller than 9:16 also crop about 50 px off each side. Anything placed there gets covered or cut off.

1. **Safe zone.** All text and every key visual (characters, phones, cards, charts, HUD) stays inside
   `SAFE_L, SAFE_T, SAFE_R, SAFE_B = 100, 270, 900, 1480` (x 100-900, y 270-1480 on the 1080x1920 frame).
   Centre layouts on `CX = 500`, the middle of the safe zone, not on `W / 2`: the right edge is reserved for Instagram's buttons.
   Only background texture (the paper, grain, falling particles, stack cards behind the main card) may bleed past it.
2. **No name pill or badge on screen.** Do not draw the avatar, handles or any branding pill during the film. Branding appears only on the end card.
3. **No overlapping text.** No two visible text items may overlap, and no sprite may overlap text. That includes headlines, labels, handwritten notes, pixel-font banners, HUD numbers and equations. Watch for these in particular:
   - closing tags or credits placed under a headline whose line count you didn't check (drop the tag instead);
   - notes placed relative to a word that sits at the start of a line (they run off the left edge);
   - two characters' speech or "?" bubbles when one walks past another;
   - objects that fly in across a headline (bring them in from the sides instead);
   - a split or clipped object drawn twice with the same label.
4. **Headlines are anchored, not guessed.** Use `headline(..., x=SAFE_L, maxw=SAFE_R - SAFE_L)`. A headline at the bottom of the frame uses `bottom=SAFE_B - 20`: it grows upward as lines wrap, so the scene's visuals must end above its top. Budget about 4 lines × 90 px = 360 px at size 76. A headline at the top starts at y ≥ 450, below the HUD row.
5. **HUD row** (game counters, hearts, timers): one row at y 270-340 inside the safe zone. Nothing else goes there.
6. **Run the layout checker before every full render:**
   `python lint_layout.py 0.1` hooks every text, headline, maths and pixel-font call plus every pixel sprite. It samples the whole film and lists anything outside the safe zone, any text overlapping text, and any sprite overlapping text. It skips crossfades and the first 0.6 s of each scene, while things are still flying in. **Fix every problem until it reports `0 problem(s)`**, then render. Never hide a real overlap from the checker; the only exception is an exact clipped duplicate (see `_PTEXT_RAW`).
7. **Look as well.** After the checker passes, render one still per scene with the unsafe areas shaded (top 250 px, bottom 420 px, and the right strip x > 930 between y 1000 and 1500). Check pictures that the checker can't see, such as an arrow crossing a word or a ground line through a headline.

## The style (do not drift from it)

- **Background:** off-white paper (`WHITE_BG`) in every scene. Never black or dark.
- **Scene types**, mixed through the film:
  1. **Floating collage:** rounded illustrated cards and phone mockups drifting slowly, with soft shadows. A black camera viewfinder (`brackets`) snaps onto one card with a shutter sound.
  2. **Typewriter index cards:** a stack of coloured cards (unlabelled background cards). A new 800 px card flies onto the pile and types its text in Courier Prime as the narrator speaks. The key word gets a red circle, double wavy underline or starburst, with an optional arrow and handwritten Caveat note *to the right of the word*.
  3. **Pixel art:** pixel illustrations that build pixel by pixel, beside a large Instrument Serif headline with italic key words.
  4. **8-bit game layer** (`scripts/pixel.py`): pixel sprites (a rocket with flames, walking people, hearts, stars, 12 feature icons, a chest), a 5x7 pixel font for banners such as "MISSION FAILED" or "LEVEL UP!", a maze generator, and a HUD (a counter plus hearts) that carries one state across the whole story.
- **Headlines:** dark ink Poppins (or Instrument Serif in pixel scenes), appearing word by word with the narration.
- **Drawn marks on everything:** pink-to-orange gradient circles, wavy underlines, arrows, check marks and doodles, drawn on stroke by stroke (`partial()` with eased progress). Every scene needs at least one. Set which headline words they mark with `mk` in `script.json` (word indices of `head`: the first gets a circle, the rest an underline). Check that each index points at the intended word.
- **Imagery is original:** illustrate with shapes and pixels. No real photos, logos or people other than the creator's own avatar on the end card.
- **End card (the only branding):** 3.4 s with a big avatar, "Follow me for more such informative content." with "Follow" circled, and pills for `instagram.com/shubhsig` and `twitter.com/shubhstwt`, all inside the safe zone.
- **Sound:** narration plus quiet effects: pencil scratch under each drawn mark, swoosh on scene changes, and in game scenes 8-bit square-wave blips (pickups, a fall whistle, a crash, a game-over jingle, a level-up arpeggio). **No music. No typing clicks.**
- Narrator: Kokoro `af_heart` at speed 0.95 by default (warm female). `bm_george` works for a calmer British voice.

## Workflow

1. **Setup (once per machine):** `bash scripts/setup.sh ~/models`. Needs Node (for `npm pack`) and ffmpeg.
2. **Work folder:** make a fresh folder and copy in `scripts/render_example.py` as `render.py`, `scripts/mix_example.py` as `mix.py`, plus `scripts/pixel.py`, `scripts/lint_layout.py`, `scripts/voice.py`, `scripts/build.sh` and `assets/avatar.png`. If the creator sends a new photo, make a 400x400 `avatar.png` from it.
3. **Script:** write `script.json`, a list of `{"say", "head", "mk", "scene"}` (see `assets/script_example.json`). Lines that share a `scene` name are one continuous scene with no crossfade. Aim for 8-10 lines and about 100-120 words.
   - **Structure:** hook (a metaphor or a surprising comparison), name the concept, one sourced fact, why it hurts, the fix, then a closing line.
   - **Facts:** search for and cite any statistic, and name the source in the hand-off.
   - Write numbers as words in `say`. Check pronunciation with `kokoro_onnx.tokenizer.Tokenizer().phonemize(text, 'en-us')`.
4. **Voice:** `python voice.py ~/models`. Then add pauses after the big visual moments (a crash, a game over, a level-up) by shifting the later `start` times in `timing.json`.
5. **Scenes:** write one `scene_<name>(cr, i, t, lt)` per scene. Keep shared timing (when things land, break or level up) as module-level values so `mix.py` can sync sound to them.
6. **Lint:** `python lint_layout.py 0.1` until it reports `0 problem(s)` (rule 6).
7. **Stills:** `python render.py --still t1 t2 …` at the busiest moment of each scene, shaded as in rule 7. Check them.
8. **Build:** `bash build.sh <slug>`. Expect -15 LUFS and peak ≤ -1.5 dBTP. Look at 8-10 frames of the finished MP4, including the end card.
9. **Hand-off:** send the MP4, give a short scene-by-scene summary and the source for any fact, and write a caption: a hook, short emoji lines, "💾 Save this…" plus a question, and "Follow @shubhsig…". Use hashtags only if the creator wants them. Say honestly that nobody has listened to the audio yet.

## Gotchas

- In cairo, call `cr.new_path()` before `cr.arc` on a standalone circle. Otherwise a stray line joins it to the last text position.
- Wrap index-card text with `CHARS` (26 characters per line at 46 px on an 800 px card). Shorten the text rather than shrinking the type.
- `headline()` returns boxes keyed by word index. A mark spanning two words (`k2`) must use two words on the same line, or the shape collapses.
- `add()` in `mix.py` clips at the buffer end. Keep that guard.
- Scene files are written to `.tmp.mp4` and renamed only on success, and joined with `-c copy`. If only the audio changes, remux `video_only.mp4` with the new audio instead of re-rendering.
