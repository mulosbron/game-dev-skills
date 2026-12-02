---
name: pixel-snow-prop-caps
description: Bake 3-stage snow caps onto 2D pixel art sprites (trees, bushes, rocks, grass, fences, roofs, pond stones) by detecting sprite tops and internal lit leaf clumps. Use when adding snow to transparent-background props without redrawing winter sprite variants.
---

> **Nested sub-skill of [`pixel-art-snow-and-ice`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Pixel Snow Prop Caps

Generate a deterministic 2-channel snow cap map (`R` = stage `0..3`, `G` = snow tone `0..4`) for any 2D pixel art sprite with a transparent background.

## When to Use

- Adding snow caps to trees, bushes, rocks, fences, roofs, or grass tufts.
- Preventing snow from landing on shaded undersides or erasing dark top pixel outlines.
- Handling rocks or objects sticking out of water as capped props instead of frozen ice.

## Steps

### 1. Measure Sprite Brightness Range

- Compute luminance `B = 30 * R + 59 * G + 11 * B` (`0..25,500`) for all opaque pixels (`alpha > 0.5`).
- Compute `lo` = 10th percentile and `hi` = 95th percentile of opaque pixel brightness.
- Exclude any pixel whose brightness is below 10% of the sprite's brightness range (`B < min_B + 0.10 * (max_B - min_B)`). Snow on the dark side reads like mold.

### 2. Detect Top Surfaces and Internal Leaf Clumps

Scan each column `x` from top (`y = 0`) downward:

- A surface starts where an opaque pixel appears below a transparent pixel.
- Preserve the very top dark outline pixel so snow sits just beneath the outline instead of erasing the silhouette.
- Inside the sprite, start a new surface whenever normalized brightness (`b = B / 100.0`) rises by more than `28` (out of 255) over `2` rows (`b[y] - b[y - 2] > 28`). This puts snow on individual lit leaf clumps rather than only the crown of the tree.
- Track vertical `depth` in rows below the active surface.

### 3. Filter by Prop Cap Depth

Apply maximum cap depth in rows based on prop category:

- Big trees (oak): `4.5` rows
- Thin trees (birch, pine): `3.5` rows
- Bushes and rocks: `3.0` rows
- Grass tufts: `2.0` rows

Discard candidate pixels deeper than the prop's max depth (or > 6 rows even with noise).

### 4. Rank into Three Hard Stages

For all eligible cap pixels, compute a ranking score:

- `score = 0.35 * (depth / max_depth) + 0.25 * (1.0 - norm_brightness) + 0.40 * smooth_noise`
- Sort eligible pixels by ascending `score`:
  - First `22%` -> Stage `1`
  - Next up to `58%` -> Stage `2`
  - Remaining (`58%..100%`) -> Stage `3`

### 5. Assign Snow Tone and Winter Light

- Map each pixel's brightness using the sprite's `lo` (10th) and `hi` (95th) percentiles into the 5-tone snow palette (`#546088` to `#f8faff`).
- In the per-frame shader, drive sprite `cool_amount` at `0.8 * winter` so props stay slightly warmer/crisper than the ground.

## Gotchas

- Never include pond stones in the water ice layer; bake them as separate rock sprites (`depth = 3.0`) so they receive snow caps.
- Keep foliage stage timings separate from ground stage timings (`4.7`, `9.2`, `11.6` s vs. ground `5.6`, `7.9`, `10.6`, `13.6` s) to avoid a mechanical alternating rhythm.
