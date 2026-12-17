# Video Motion Claude Skills

Skills that teach Claude to make short vertical videos: the look, the pacing, the sound and the code that renders them.

## Skills

| Skill | What you get | Length | Try asking |
|---|---|---|---|
| [Drawn Explainer Reel](DrawnExplainerReel) | Hand-drawn marks, floating cards, typewriter cards and pixel art, with narration | 30-45 s | "make a reel about Hick's Law" |
| [Physics Sim Reel](PhysicsSimReel) | A textbook-style physics simulation with live equations, slow motion and things that break | 30-45 s | "make a trebuchet vs castle wall reel" |
| [Animated Explainer Short](RobotAskingQuestions) | A developer and a curious robot explain a topic in a 3D animated scene | 45-60 s | "make an explainer short about why Docker fills up my memory" |
| [Narrated Story Reel](SimpleNarratedStory) | A cartoon storyteller tells your story with lip-sync, captions and music, ending on a lesson | 45-75 s | "turn my dream about a game into a reel" |

## How to use a skill

1. Open the skill's folder.
2. Add its `.skill` file to Claude. If the folder has no `.skill` file, give Claude its `skill.md`.
3. Ask for a video in plain words, like the examples above.

The videos are drawn and rendered with code. Each skill's instructions list the tools it needs, such as Python, Node.js, ffmpeg or Chrome.

## Folder layout

A skill folder can hold:

- `.skill`: the packaged skill
- `skill.md`: the instructions, readable on GitHub
- `readme.md`: what the skill makes
- `scripts/`, `assets/`, `references/`: the code and material it works from

## Credits

- Animated Explainer Short uses the [animated-explainer-short](https://github.com/DevloperHS/animated-explainer-short) toolkit.
- Physics Sim Reel follows the visual style of a [reel by @engineering_magic0](https://www.instagram.com/reel/DfXsbRLROcD/).
