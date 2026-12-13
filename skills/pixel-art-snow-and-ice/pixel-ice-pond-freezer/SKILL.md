---
name: pixel-ice-pond-freezer
description: Freeze 2D pixel art ponds, lakes, and rivers inward from the shoreline using a baked distance field, still water snapshot, 5-tone ice palette, moving rim, diagonal glare lines, procedural cracks, and 3-stage ice snow drifts. Use when adding freezing water mechanics or winter pond shaders.
---

> **Nested sub-skill of [`pixel-art-snow-and-ice`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Pixel Ice Pond Freezer

Render a pixel art water body freezing from its shoreline inward using a single baked ice texture and a lightweight per-frame shader.

## When to Use

- Freezing a pond, lake, or river gradually from the edges toward the center.
- Preserving faint water reflections under ice while stopping shore ripples once frozen.
- Adding ice glare streaks, late-stage surface cracks, and shore-first snow drifts on ice.

## Steps

### 1. Capture a Still Water Snapshot

- Build the ice layer from a still copy of the water art, never from live animated water. Once a water pixel freezes, ripples and shore motion under it must stop completely.
- Keep rocks, reeds, or lily pads sticking out of the water as separate sprites above the ice layer.

### 2. Bake Shoreline Distance Field and Tones

- Compute `d` = Euclidean distance from each water pixel to the nearest non-water pixel.
- Add edge jitter: `dj = d + 1.2 * smooth5x5_noise` so the advancing freeze front reads organically.
- Compute water luminance `b = (30 * R + 59 * G + 11 * B) / 100.0`.
- Compute ice tone index one step lighter than water: `tone = min(clamp(floor((b - 50.0) / 150.0 * 5.0), 0, 4) + 1, 4)`.
- Use the 5-tone ice palette (dark to light): `#426280`, `#6890ac`, `#92bace`, `#bedce9`, `#eaf6fb`.

### 3. Bake Glare, Cracks, and Snow Drifts

- **Diagonal glare**: mark pixels where `d > 3` and `((x - 1.4 * y) mod 46 < 1.5 or (x - 1.4 * y + 5) mod 46 < 0.8)`.
- **5 procedural cracks**: start from 5 random water points with `d > 5`. Walk `12` to `25` steps of `(cos(a), 0.5 * sin(a))`, perturbing `a` by `+-0.6` rad per step, with a `12%` chance per step of spawning a `3` to `6` step side branch at `+-1.1` rad. Store normalized crack progress `(i + 1) / n` so pixel `i` appears once `(freeze - 0.8) / 0.2 >= (i + 1) / n`.
- **Snow on ice (3 stages)**: rank water pixels by `0.55 * (d / max_d) + 0.40 * smooth7x7_noise + 0.10 * rand`. First `15%` = stage 1, up to `42%` = stage 2, up to `68%` = stage 3, rest = none. Render snow-on-ice as `ice_tone + 1` (clamped to lightest tone).

### 4. Render Per Frame

- Compute `front = freeze * (max_shore_distance + 3.0)`.
- A water pixel is frozen when `dj <= front`.
- Draw a light rim where frozen ice borders open water (`front - dj <= 1.2`) so the advancing edge reads clearly.
- Drive `freeze` smoothly from `0.0` to `1.0` (reference window: `6.5` s to `15.0` s) and `ice_snow` stages at `11.6`, `13.1`, `14.4` s.

## Gotchas

- At `freeze = 0.0`, zero ice pixels must appear; at `freeze = 1.0`, 100% of water pixels must be ice; at `freeze = 0.5`, the center of the pond must remain open.
- Always sample baked ice maps with nearest/point filtering to prevent blurred shoreline steps.
