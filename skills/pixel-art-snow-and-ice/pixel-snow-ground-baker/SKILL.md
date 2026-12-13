---
name: pixel-snow-ground-baker
description: Bake 4-stage procedural ground snow maps for 2D pixel art games using shelter masks, anisotropic cluster seeds, noise-roughened rings, dark-pixel holes, and luminance-matched palettes. Use when implementing or tuning ground snow accumulation, shelter masks, or TileMap world-coordinate snow baking.
---

> **Nested sub-skill of [`pixel-art-snow-and-ice`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Pixel Snow Ground Baker

Generate a deterministic 2-channel lookup texture (`R` = stage `0..4`, `G` = snow tone `0..4`) for 2D pixel art ground surfaces once at load time.

## When to Use

- Implementing ground snow accumulation without drawing separate winter tiles.
- Building a shelter, path, and water exclusion mask for a 2D map.
- Fixing uniform-looking snow blobs or repeating TileMap snow patterns.

## Steps

### 1. Compute Brightness and Local Texture

- Compute integer luminance per pixel: `B = 30 * R + 59 * G + 11 * B` (`0` to `25,500`), and normalized `b = B / 100.0` (`0` to `255`).
- Compute `m = mean(b)` over a `3x3` neighborhood.
- Compute `edge = clamp(length(central_difference(m)) / 2.0 / 20.0, 0.0, 1.0)`.
- Compute `tex = clamp((b - m) / 25.0 + 0.5, 0.0, 1.0) * (1.0 - 0.8 * edge)`. Pixels with `tex < 0.45` count as darker than their neighbors.

### 2. Compute Shelter and Seed Weights

- Build `shelter` in `[0, 1]` from `0.7 * canopy_or_shadow_footprint` plus ground darkness (`0` at 45th percentile brightness, `1` at 40 units below), blurred by about `2` px.
- Open ground eligibility: `not never and path < 0.3 and edge < 0.7`.
- Open seed weight: `(1.0 - shelter)^2 + 0.03`.
- Under-tree (`wood`) seed eligibility: `not never and shelter >= 0.5`.

### 3. Place Anisotropic Cluster Seeds

Scale seed counts by `ground_area / 57600.0` (baseline `320 x 180` scene):

- `s1` open seeds: `55` seeds, radius `0.7..2.6` px, width stretch `0.55..1.0`, height stretch `0.85..1.25`.
- `s2` open seeds: `90` seeds, radius `0.8..2.8` px.
- `s2w` wood seeds: `25` seeds, radius `0.6..1.8` px.
- `s3w` wood seeds: `70` seeds, radius `1.0..3.2` px.

Compute anisotropic normalized distance to nearest seed for each set, then add roughness noise `0.28 * smooth3x3 + 0.12 * smooth5x5` (zero mean, unit spread) before dividing by growth factors.

### 4. Evaluate Blobs, Rings, Holes, and Specks

For normalized distance `dn`:

- `core = dn <= 1.0`
- `ring = (1.0 < dn < 1.9) and (hash_rand < chance * (1.9 - dn) / 0.9)` where `chance = 0.38` for Stage 1 and `0.32` for Stages 2 and 3.
- `holes = core and (tex < 0.45) and (hash_rand < hole_prob)` where `hole_prob = 0.22` (Stages 1 and 2) or `0.15` (Stage 3).
- Blob result: `(core and not holes) or ring`.

Combine stages (later overwrites earlier from 3 down to 1):

- Stage 3: `blob(min(d1 / 2.6, d2 / 1.9, d3w)) or (shelter < 0.45 and path < 0.55)`
- Stage 2: `blob(min(d1 / 1.8, d2, d2w)) or lone_specks(1.2% of open)`
- Stage 1: `blob(d1) or lone_specks(0.4% of open)`
- Move `holes` of stage `k` to stage `k + 1`.
- Stage 4: all remaining pixels that are neither `never` nor `clusters_only` (keeps the trodden path clear).

### 5. Assign Snow Tone

- Compute `lo` = 5th percentile and `hi` = 97th percentile of valid ground brightness.
- `tone = floor(clamp((B - lo) / (hi - lo) * 5.0, 0.0, 4.999))` mapped to `#546088`, `#8090ba`, `#b8c6e4`, `#e2e9f7`, `#f8faff`.

## Gotchas

- Never use unseeded RNG; always hash `(x, y)` (or world pixel coordinates on TileMaps) so bakes are reproducible across loads.
- Verify target shares on open scenes: Stage 1 under 3% (reference 1.8%), Stage 2 ~7.2%, Stage 3 ~48.7%, Stage 4 ~39.1%.
- Keep water pixels masked as `never` and the trodden path line at least 90% clear.
