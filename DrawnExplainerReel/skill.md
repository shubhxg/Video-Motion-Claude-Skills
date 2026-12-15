---
name: drawn-explainer-reel
description: "Make a 30-45 s vertical Instagram explainer reel in Shubh's drawn-motion style: white paper, floating cards, typewriter index cards, pixel art and hand-drawn marks, with narration and a follow end card. Use for 'make a reel about X'."
---

# Drawn explainer reel

A 1080x1920, 30 fps MP4 that explains one idea (a Law of UX, a design or dev concept) in 30-45 s.
Everything is drawn in code with cairo, so a full render takes about a minute and changes are cheap.
The reference build is `scripts/render_example.py` (the Aesthetic-Usability Effect reel). Copy it and
rewrite only the scene functions; keep the toolkit parts as they are.

## The style (do not drift from it)

- **Background:** off-white paper (`WHITE_BG`) in every scene. Never black or dark.
- **Three scene types**, mixed through the film:
  1. **Floating collage:** rounded illustrated cards and phone mockups drifting slowly, with soft shadows. A black camera viewfinder (`brackets`) snaps onto one card with a shutter sound.
  2. **Typewriter index cards:** a stack of coloured cards. A new card flies onto the pile and types its text in Courier Prime as the narrator speaks. The key word then gets a red circle, double wavy underline or starburst, and optionally an arrow plus a handwritten Caveat note.
  3. **Pixel art:** a pixel illustration builds pixel by pixel (stem up, or from the centre out) beside a large Instrument Serif headline with italic key words.
- **Headlines:** dark ink Poppins (or Instrument Serif in pixel scenes), appearing word by word with the narration.
- **Drawn marks on everything:** pink-to-orange gradient circles, wavy underlines, arrows, doodled bugs and "=" signs, drawn on stroke by stroke (`partial()` with an eased progress). Every scene needs at least one.
- **Imagery is original:** illustrate with shapes. No real photos, logos or people other than the creator's own avatar.
- **Branding:** the top-left badge (avatar in a gradient ring, `IG @shubhsig`, `X @shubhstwt`) on every scene, and a 3.4 s end card: big avatar, "Follow me for more such informative content." with "Follow" circled, and pills for `instagram.com/shubhsig` and `twitter.com/shubhstwt`. Keep content below y≈200 so it clears the badge.
- **Sound:** narration plus quiet effects only: pencil scratch under each drawn mark, shutter on viewfinder snaps, swoosh on card entrances, soft sparkle on pixel builds. **No music. No typing clicks** (the creator found them annoying).
- Narrator: Kokoro `af_heart` at speed 0.95 by default (warm female). `bm_george` works for a calmer British voice.

## Workflow

1. **Setup (once per machine):** `bash scripts/setup.sh ~/models`. Needs Node (for `npm pack`) and ffmpeg.
2. **Work folder:** make a fresh folder and copy in `scripts/render_example.py` as `render.py`, `scripts/mix_example.py` as `mix.py`, `scripts/voice.py`, `scripts/build.sh` and `assets/avatar.png`. If the creator sends a new photo, make a 400x400 `avatar.png` from it.
3. **Script:** write `script.json`, a list of `{"say": ..., "scene": ...}` (see `assets/script_example.json`). Aim for 8-10 lines and about 85-110 words for 40 s.
   - **Structure:** hook (a question or a surprising comparison), name the concept, one fact or source, why it works, the catch, the fix, then a closing line.
   - Write numbers as words in `say` ("nineteen ninety five").
   - Check pronunciation with `kokoro_onnx.tokenizer.Tokenizer().phonemize(text, 'en-us')`. Acronyms often read badly ("UX" before a full stop sounds like "ucks"), so reword them.
   - If the user wants approval first, show the script before building. Otherwise go ahead and include the script in the hand-off.
4. **Voice:** `python voice.py ~/models`. This writes `audio/` and `timing.json`. Adjust lines until the length fits.
5. **Scenes:** in `render.py`, write one `scene_*` function per scene name and route it in `draw_scene`. Each scene:
   - repeats its line as on-screen text with `headline(...)` so the words appear in time with the narration, using the same word split `mix.py` uses;
   - uses `boxes[k]` (x0, y0, x1, y1, time) to place a drawn mark under or around a key word, starting just after that word appears;
   - for card scenes, needs an entry in `FRONTS` (`col`, `rot`, `label`, `body`, `mark`, `kind`: `ellipse`, `underline` or `burst`, plus an optional `note`) and its name in the `order` list inside `scene_cards`.
   Keep the toolkit unchanged: `headline`, `partial`, `stroke`, `ellipse_pts`, `squiggle_pts`, `burst_pts`, `arrow`, `photo_card`, `phone`, `brackets`, `draw_pixels`, `draw_index_card`, `badge`, `scene_end`, crossfades and the end-card setup.
6. **Check stills before the full render:** `python render.py --still <t1> <t2> ...` at the busiest moment of each scene (about each line's start + dur + 0.25). Join them into a contact sheet and look for clipped text, marks in the wrong place, overlaps with the badge, and anything hard to see on white.
7. **Sound:** in `mix.py`, rewrite the `P` list (pencil sounds) so each drawn mark's timing matches `render.py`. The `wt(i, text)` word split must match the headline text exactly. Keep typing clicks off.
8. **Build:** `bash build.sh <slug>`. Expect -15 LUFS and peak ≤ -1.5 dBTP. Look at 6-8 frames from the finished MP4, including the end card.
9. **Hand-off:** send the MP4, list the script lines briefly, and write a caption:
   - a hook first line;
   - 2-3 short lines with emoji bullets;
   - "💾 Save this…" plus a comment question;
   - "Follow @shubhsig for more…";
   - about 10 hashtags (#lawsofux #uxdesign #uidesign #productdesign …).
   Say honestly that nobody has listened to the audio yet.

## Gotchas

- In cairo, call `cr.new_path()` before `cr.arc` on a standalone circle. Otherwise a stray line joins it to the last text position.
- Wrap long card text with `CHARS` (27 characters per line at 50 px). Shorten the text rather than shrinking the type.
- On light phone screens, draw doodles in dark ink, not cream.
- `add()` in `mix.py` clips at the buffer end. Keep that guard.
- Scene files are written to `.tmp.mp4` and renamed only on success, and joined with `-c copy`. If only the audio changes, remux `video_only.mp4` with the new audio instead of re-rendering.
