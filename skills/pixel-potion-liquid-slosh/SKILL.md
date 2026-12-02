---
name: pixel-potion-liquid-slosh
description: Make pixel-art potion/bottle liquid slosh like real liquid — lean on acceleration, swing back and settle on stop, bounce when set down — while staying crisp whole-pixel art. Use when a game (inventory drag & drop, world items) has potions with liquid painted into the sprite that currently moves like a solid block. Ships Godot 4.x script, Unity port notes, tuning numbers, acceptance tests and a verified Python reference implementation.
---
# Pixel-art potion liquid slosh

Turn a painted-in potion liquid into simulated liquid: it leans away from sideways
acceleration, swings past level and settles when the bottle stops, bounces when set
down, and never blurs — every output decision is per whole pixel.

## Before you touch the art

1. **Look at the host project first**: engine/language, how potions are drawn and
   moved today (inventory slots, drag & drop, world items), sprite sizes, tick rate.
   Fit into the existing movement code — the potion reads the bottle's position each
   tick, so no drag/inventory code needs to change.
2. Every bottle needs **two inputs**: an *empty* sprite and an *interior mask*
   (every pixel where liquid can be, minus cork, eroded 1 px with 4-neighbour
   shrink so the glass wall stays visible). The bottle sprite never rotates.
3. **If the potions have liquid painted in, ASK the user before redrawing them
   empty or masking the liquid out.** Cheapest fix: repaint the liquid area with the
   empty-glass tone, then build the mask from that area shrunk by 1 px.
4. Keep the user's art, sizes and colors. Scale `LEAN_ACCEL` (and check the flat
   thresholds) if sprites are far from ~27×46 px.

## Core model (one paragraph)

Each bottle keeps its mask pixel centers and a target liquid pixel count
(`round(fill * mask_pixels)`). Per tick, acceleration is derived from the bottle's
position. A damped spring (1.55 Hz, ζ 0.11, 4 substeps) drives the surface lean
toward `acc.x / 2600`, soft-limited to 0.85 rad; a second spring (3.1 Hz, ζ 0.10)
bounces the surface middle from vertical acceleration (`-ay * 0.2`, cosine bump
across the mask width). The liquid is every mask pixel whose center is below the line
`slope * (x - mid_x) + bump(x)`; the line's height is binary-searched (24 halvings)
**every frame** so the pixel count never changes with lean. Tiny leans
(`|slope| * half_w < 0.55 px`) and bounces (`< 0.5 px`) are drawn flat to stop
sub-pixel flicker. Details and all numbers: `reference/algorithm.md`.

## Engine integration

- **Godot 4.x**: `scripts/potion_liquid.gd` on a `Sprite2D`; call
  `setup(bottle_img, mask_img, colors, fill)` once; it updates in
  `_physics_process` and repaints its own `ImageTexture`. Keep positions in 64-bit
  floats for the differences (pass position in *art pixels*, i.e. before camera
  zoom).
- **Unity**: same spring update in `FixedUpdate`, paint into a small point-filtered
  `Texture2D`, call `Apply()`.
- **Custom engine**: write into the sprite's pixel buffer directly.
- **Shader option**: pass lean/bounce/searched-height as uniforms and run the
  per-pixel test + shading in the fragment shader; the height search stays on CPU
  (it needs to count pixels).

## Painting order (all whole-pixel)

1. Empty bottle sprite.
2. Body color on every liquid pixel; **dark** band where no mask 1–2 px right or
   1 px below; **light** band where no mask 1 px left; **surface line** (brightest)
   on top liquid pixels with open glass above; **back face** (darker) on the open
   glass pixel right above a surface pixel.
3. Bubbles: 6 per potion, single pixels rising 7–12 px/s from the bottom, own loop
   of 2.5–5.5 s each, only on body pixels.
4. The bottle's white glass highlight back on top.
5. Glow (if any) stays on the shelf where the potion stands and fades in steps when
   picked up — never parent it to the bottle.

## Shelf feel

When something lands on a shelf, kick the other potions:
`kick(±2 rad/s tilt speed with random sign, 20 px/s bounce speed)` (about 2 and 20
for ~27 px bottles; less for potions on another shelf), plus a 1 px hop and a 1 px
rattle for a few frames.

## Verify before shipping

Run `scripts/liquid_sim.py` (dependency-free Python port, cross-checked against the
published Godot behavior) or the drag test in `reference/testing.md`. Hard acceptance
criteria: liquid pixel count within 1 px of target while the surface moves; the test
drag leans ≥ 40°; set-down bounces ≥ 1 px and settles flat ~1.5 s after landing;
holding still rocks ~10 times and settles ~3 s later; `enabled = false` freezes the
fill like the old painted sprite. Full test vectors: `reference/testing.md`.

## Pitfalls (the ones that actually bite)

Lean from **acceleration, not speed** · search the height **every frame** · decide
liquid per **whole pixel** (no anti-aliased surface) · draw sub-half-pixel leans
**flat** (else 1 px flicker for seconds) · keep damping near **0.10–0.11** (lower
wobbles forever).

---

## Integrated Skillset (sub-skills, scripts & tools)


**Bundled resources:** `reference/` · `scripts/`

Original skillset overview: [`SKILLSET-README.md`](SKILLSET-README.md). Read the matching sub-skill before running its tools; tool CLIs are relative to this skill folder.
