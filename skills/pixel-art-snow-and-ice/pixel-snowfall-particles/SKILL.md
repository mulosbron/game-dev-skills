---
name: pixel-snowfall-particles
description: Implement top-down 2D pixel art snowfall with 3 depth layers, staggered entry from above the screen, individual landing rows, brief ground rest, wind sway, and clean stop-time clearing. Use when adding 2D snowfall particles to a 3/4 top-down pixel art scene.
---

> **Nested sub-skill of [`pixel-art-snow-and-ice`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Pixel Snowfall Particles

Render top-down 2D pixel art snowfall that enters from the top of the screen, lands across the scene depth instead of falling straight through like a curtain, rests briefly, and clears cleanly when snowfall ends.

## When to Use

- Adding snowfall to a 3/4 top-down 2D pixel art scene where there is no single bottom floor.
- Avoiding the flat "curtain" look of standard screen-spanning snow particle emitters.
- Needing deterministic, lightweight CPU-drawn pixel flakes with clean start and stop behavior.

## Steps

### 1. Configure Three Depth Layers

Baseline counts for a `320 x 180` viewport (scale counts with viewport area if needed):

- **Far layer**: `150` flakes, speed `24` px/s, size `1` px, color `#cdd6e8`, stop time `14.5` s.
- **Mid layer**: `105` flakes, speed `34` px/s, size `1` px, color `#f0f4fc`, stop time `15.5` s.
- **Near layer**: `40` flakes, speed `48` px/s, size `2` px, color `#ffffff`, stop time `16.2` s.

### 2. Initialize Deterministic Per-Flake Parameters

For each flake `i`:

- Speed multiplier: `0.85` to `1.15` of layer base speed.
- Sway amplitude: `1.5` to `4.0` px; sway frequency: `0.3` to `0.7` Hz; horizontal wind drift: `4.0` px/s.
- Start delay: `start = rand * 1.1 * (screen_h + 4) / speed` so every flake begins above the top edge (`y = -2`) and zero flakes appear on frame 0.
- Stop time jitter: `stop = layer_stop + rand(-1.5, +0.8)` s.
- Landing row: `land_y` uniformly distributed from `18` px down to `screen_h - 1`.
- Vanish flag: `1/3` of flakes vanish immediately on landing; `2/3` rest on their landing row for `0.55` s as a 1 px speck.

### 3. Advance and Draw Each Frame

Given elapsed time `t`:

- If `t < start`, skip flake.
- Compute cycle duration: `fall_time = (land_y + 2) / speed`, `rest_time = 0.0 if vanishes else 0.55`, `cycle = fall_time + rest_time`.
- Compute cycle index `k = floor((t - start) / cycle)` and cycle launch time `t0 = start + k * cycle`.
- If `t0 > stop`, do not start a new fall (lets the sky clear naturally).
- Compute `dt = t - t0`.
- Shift base `x` by `37 * k` px (wrapped to `screen_w`) on each new cycle so flakes do not repeat the exact same column.
- While `dt < fall_time`: draw at `(base_x + drift * dt + sway_amp * sin(2 * pi * freq * dt + phase), -2 + speed * dt)`.
- While `fall_time <= dt < cycle` (resting): draw a `1 x 1` pixel at the landing position.

## Gotchas

- Never spawn flakes already mid-screen at `t = 0`; let the first wave enter from above over the first second.
- Keep resting flakes at `1 x 1` px even for the near `2 x 2` px layer so landed flakes blend subtly into the ground.
- Snap drawn coordinates to integer pixels (`floor`) to preserve crisp pixel art alignment.
