# Style guide

Measured from a reference reel: "Angry Birds through a physics engine" by
@engineering_magic0 (instagram.com/reel/DfXsbRLROcD), 20.9 s, 720x1280.
Sizes below are converted to 1080x1920. This skill stretches the same grammar
to 30-45 s. Borrow the grammar, not the content: use your own subject, title
and objects, never that creator's name or another franchise's characters.

## Look
A moving textbook figure: flat fills, thin dark outlines, serif maths type,
lots of empty paper. No gradients, glows, emoji, photos or presenter.

| Role | Hex |
|---|---|
| Sky / paper | #FAFBF6 |
| Ground | #F5F5EC |
| Outline / text | #1A1512 |
| Vectors, force, projectile | #9D2E3E / #B32D2E |
| Targets, success | #7AC140 (text #5E8F35) |
| Ice or glass | #D8ECF2 (text #3C7FA6) |
| Wood | #EAD9B4 (text #8A6D3B) |
| Stone | #D4D4CC |
| Inactive equations | #8A8A84 |

- Outlines about 2 px. Red is for motion and force, green for targets and the
  win, so colour always means something.
- Type: Computer Modern (LaTeX look) everywhere, including the title.
- Depth: a low pinhole camera, horizon in the upper third, faint double
  hill line, sparse grass tufts that shrink with distance, small outline clouds.
  Objects are extruded solids, so side faces show.

## Layout
- Top bar, all the time: clock `t = 2.290 s` at left with a boxed speed badge
  `x1/28` under it; the one headline quantity in the centre (red or green) with
  a tiny grey caption; a secondary quantity and `g` with a down arrow at right.
  A row of circles counts targets left.
- Title (bold, ~60 px) and a one-line grey subtitle at y 200-250, intro only.
- Setup only: live graph at y 1340-1530, then 3-4 equations at y 1600-1760.
  The equation in play is black, the rest grey. The panel leaves at release so
  the flight and impact get the whole screen.
- Labels sit on the thing they describe: `F = 131 N`, `T1 = 59 N`, joint
  names, `v = 21.2 m/s`, distance flags on the ground.
- Keep anything essential above y 1650; the app's caption covers the bottom.

## Camera
One continuous shot, no cuts. It eases between: wide setup, tight on the
release point, follow the moving body, close on impact, pull back over the
wreckage. A cut would break the sense that one real run is being watched.

## Time
The reference, then the 38 s version.

| Beat | Reference | 30-45 s | Speed | On screen |
|---|---|---|---|---|
| Load (hook) | 0-1.8 s | 0-5 s | about real time | title, mechanism already moving, graph filling |
| Release | 1.8-6 s | 5-10 s | x1/28 (demo x1/12) | zoom in, strain and energy numbers, launch speed |
| Flight | 6-10 s | 10-14 s | x1/3 to x1/5 | follow cam, force vectors, one equation, trail |
| First hit | 10-13 s | 14-22 s | x1/24 | peak force, material vs strength callouts |
| Collapse | 13-18 s | 22-29 s | x1/14 easing to x1/2 | counter drops, energy released by gravity |
| Result card | 18-19.7 s | 29-35 s | slow | verdict, two numbers, re-run statistic chart |
| Rewind | 19.7-20.9 s | 35-38 s | backwards, fast | rewind badge, ends on the first frame |

- Speed changes ramp; they do not step (the rewind is the exception).
- The first frame already shows motion or a loaded mechanism.
- The last frame equals the first, so the reel loops without a seam.

## Story devices that make it work
1. A familiar game or everyday question, answered with engineering.
2. Every number on screen changes live and comes from the run.
3. Threshold callouts: `ICE  sigma = 3.5 > 1.0 MPa`, `POP! F = 291 N > 130 N`.
   They say why something broke.
4. A twist at the end: the reference reports the bird brought 116 J while
   gravity released 346 J, then re-runs the shot 24 times with aim +-3 cm and
   shows all four pigs fall in only 3 runs.

## Sound
The reference is tagged "Original audio" and was **not listened to** during
analysis. The design here is a proposal: quiet ratchet ticks while loading,
a whoosh before impact, one deep thud, material-specific cracks, a soft chime
on the result card. No voice-over, since the figure explains itself. If the
person describes or supplies the real audio, follow that instead.
