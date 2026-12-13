---
name: pond-mask-and-depth-baker
description: Bake static pond spatial maps (smoothed shore depth, far-shore row offset, shallow water, smoothed lap distance, contact mask, and damp ground mask) from 2D ground art and water masks for Godot, Unity, or CPU pixel art water shaders. Use when preparing pond art assets or generating LUT textures for pixel art water shaders.
---

> **Nested sub-skill of [`pixel-art-pond-water`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Pond Mask and Depth Baker

Precompute all static load-time masks and distance fields from a pond water mask so runtime shaders or CPU renderers stay fast and pixel-accurate.

## When to Use

- Converting a painted ground sprite and water mask into shader-ready lookup textures (`depth`, `row_from_far_shore`, `lap_dist`, `along`, `edge_flags`).
- Separating lily pads from solid obstacles (rocks, reeds) so lapping and contact lines behave properly.
- Preparing baked `.npz` or `.png` maps for Godot 4 `canvas_item` shaders or Unity URP 2D materials.

## Workflow

1. **Validate input masks:**
   - `water_mask`: binary image where pond water pixels are white/opaque and land + holes (lily pads, rocks, reeds) are black/transparent.
   - `lily_pad_mask` (optional): binary mask of lily pad pixels inside the pond silhouette.
2. **Fill interior holes:** Compute `filled = binary_fill_holes(water_mask)` so rocks, reeds, and lily pads do not distort shore depth or far-shore row calculations.
3. **Compute smoothed shore depth:** Blur `filled` with Gaussian `sigma = 2.0`, threshold at `> 0.5`, and run Euclidean distance transform (`distance_transform_edt`). Water touching land has distance ~1 px.
4. **Compute far-shore row offset:** For each column `x` containing pond pixels, record `far_row[x] = min(y)` and `row[y, x] = y - far_row[x]`. Record `mid_y = median(y_pond)`.
5. **Compute shore edge masks:**
   - `things = filled & ~water`, `solid = things & ~lily_pad_mask`.
   - `near_solid = distance_transform_edt(~solid) <= 2.0`.
   - `shallow`: water touching dry shore (`~filled`), `y > mid_y`, and `~near_solid`.
   - `lap_dist`: morphological closing of `~filled` with a 5x5 structuring element, then Euclidean distance transform rounded to integer pixels.
   - `along`: `atan2((y - center_y) * 2.2, x - center_x) * 60.0`.
   - `contact`: water pixels touching a connected `solid` component at `y >= component_mid_y`.
   - `damp`: dry pixels (`~filled`) adjacent to `water` with `y > mid_y - 6`.
6. **Run the baker script:**

```bash
python3 scripts/bake_pond_maps.py \
  --water-mask pond_water_mask.png \
  --lily-mask lily_pads_mask.png \
  --out-dir baked_maps/
```

## Outputs

- `pond_maps.npz`: exact float/int/bool arrays for Python/CPU engines.
- `depth_row_rg.png`: packed shader texture (R = `depth / 32`, G = `row / pond_height`, B = `lap_dist / 16`, A = `water` mask).
- `edge_flags_rgba.png`: packed bitmask texture (R = `shallow`, G = `contact`, B = `near_solid`, A = `damp`).
- `along_r.png`: normalized angular coordinate for shoreline lapping waves.

## Gotchas

- Never compute `depth` directly on `water_mask` without filling holes first, or rocks and lily pads will create bright shallow rings around themselves.
- Keep `lap_dist` smoothed with a 5x5 closing so single-pixel grass tufts do not spawn isolated lapping dashes.
- Never include lily pads in `solid`; lily pads bob vertically and cast a 1 px dark shadow rather than static white contact dashes.
