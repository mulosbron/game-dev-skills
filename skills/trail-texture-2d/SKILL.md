---
name: trail-texture-2d
description: Implement a unified 2D ping-pong trail render texture that follows the player and drives snow footprints, trampled tall grass, and shallow water ripples. Use when adding persistent 2D ground interaction effects in Godot, Unity, or custom 2D engines.
---
# 2D Trail Render Texture (Snow, Grass, Water)

Build one single-channel 8-bit render texture that follows the player, painted by a soft brush and faded every frame. Every ground effect reads this shared texture—no per-effect trail history required.

## Phase 1: Project Discovery (Before Writing Code)

Inspect the user's project first and adapt to their existing art and architecture:
1. **Engine & Renderer:** Godot 4 (Compatibility vs Forward+), Unity (URP/Built-in), or custom engine.
2. **Resolution, Camera & FPS:** Pixel scale, vertical scrolling needs, and target frame rate (reference numbers are tuned for 30 fps and a 33 px tall sprite).
3. **Ground Representation:** How snow, grass, and water are drawn (TileMap, sprite, mask texture).
4. **Player Walk Animation:** Frame count, playback FPS, sprite height, and exact contact frames where the near/far boots touch down.

**Rollout Rule:** Start by implementing the **ping-pong trail canvas** + **one reader** for the user's most common ground type. Ask the user before adding the remaining ground readers or the optional snow-on-boots extra.

## Phase 2: Core Architecture

- **Canvas:** Single-channel 8-bit texture (`160 x 104 px` baseline), 1 pixel per world pixel, initialized black. Follows the player at `(feet.x - 120, 0)` (120 px behind, 40 px ahead; also track `y` if the level scrolls vertically).
- **Ping-Pong Pass (Every Frame):**
  1. Read previous frame's canvas shifted by `scroll = origin - last_origin` (whole pixels only). Pixels outside bounds read `0`.
  2. Subtract a fixed integer fade (`3 / 255` per frame at 30 fps -> full white fades to black in 85 frames / 2.83 s).
  3. Paint soft Gaussian dots taking `max(current, dot)`:
     `value = min(1.0, peak * exp(-(dx / sx)^2 - (dy / sy)^2))`
  4. Optionally compute `new_paint = write - faded` (only needed for water).
  5. Swap `read` and `write` buffers and pass `read`, `origin`, and `size` to all ground materials.
- **Brush Dots:**
  - **Body dab (every frame):** `feet + (1, 3)`, `sx=4.5, sy=4.2, peak=0.30` (level 76 — presses grass, stays below snow's level 90).
  - **Boot dot (on contact frame transition only):** `feet + (3, 0)` near boot, `(3, -1)` far boot; `sx=2.7, sy=1.8, peak=1.3` (flat white center). Mirror X offsets when walking left.

## Phase 3: Ground Readers

Read `references/parameters_and_math.md` for exact formulas, colors, and PDE constants.

- **Snow (Shader):** Two thresholds with half-level margin (`canvas * 255 > level - 0.5`): shallow dent `90`, deep dent `166`. Top-left lighting creates top shadow wall, darker left edge, and bright bottom lip.
- **Tall Grass (CPU/Shader per tuft):** Max sample over `11 x 8 px` around base. Smoothstep press (`level 5` standing -> `level 44` flat at 55% height). Lean follows horizontal slope of a `3 x 7` blurred canvas. Recovers on a `1.6 Hz`, `0.28` damping spring.
- **Water (Wave Sim):** Triggered only by `new_paint >= 64/255`. Runs 2 substeps/frame of an anisotropic 2D wave equation (`0.30` X, `0.12` Y) with shore soak (`0.92 -> 1.0` over 4 px). Draws 1 px crest (`> 0.035`) and trough (`< -0.035`) lines, dropping fragments `< 3 px`.
- **Snow on Boots (Optional):** Separate timer-based decals (not on canvas). Leaving snow drops 5 clumps on bare ground (sizes `3, 3, 2, 2, 1`), melting 1 size every `3.2 / (size + 1)` seconds. Never drop on tall grass.

## Common Pitfalls

- **Exact 8-bit thresholds:** Never compare against exact float levels (e.g. `0.35`). Always subtract `0.5` in 0–255 space (`val * 255.0 > level - 0.5`).
- **Forgetting to scroll pixels:** Moving the canvas origin without shifting the previous texture drags the trail with the player.
- **Timer-based footprints:** Paint on walk-cycle contact frames, not fixed time intervals.
- **Water rings from fading values:** Fading dots shrink inward. Always feed `new_paint` into the wave sim.
- **Fractional fade rates:** Keep fade as an integer number of 8-bit levels per frame to prevent rounding drift.

## Verification Checklist

- [ ] Debug view shows distinct boot dots, a steady level-76 body smear while standing, and full black 85 frames after leaving.
- [ ] Walking keeps dots locked to world coordinates while the canvas scrolls.
- [ ] Snow print stays a dent until frame 55, deep until frame 29, and untouched from frame 56.
- [ ] Grass tuft flattens immediately behind the player and springs back within ~1 s.
- [ ] Water step produces one elliptical ring (~40 px wide at 1 s) gone within 2 s.
- [ ] Setting `fade = 255` with no dots leaves all ground visuals identical to the original art.

---

## Integrated Skillset (sub-skills, scripts & tools)


**Bundled resources:** `references/` · `scripts/` · `tools/`

Original skillset overview: [`SKILLSET-README.md`](SKILLSET-README.md). Read the matching sub-skill before running its tools; tool CLIs are relative to this skill folder.
