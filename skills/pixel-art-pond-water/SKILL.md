---
name: pixel-art-pond-water
description: Implement a 6-layer tone-indexed pixel art pond water system (depth, sky light, tree reflections, shore lapping, quiet back bank, and ripples/glints/leaves/lily pads) in 2D games without alpha-blending muddiness. Use when adding or upgrading water, ponds, lakes, reflections, or ripples in pixel art games (Godot, Unity URP 2D, or custom CPU/Python engines).
---
# Pixel Art Pond Water (6-Layer Tone-Indexed System)

Replace flat tiled pond water with a crisp, six-layer pixel art water system where every water pixel stores a discrete palette index (tone), layers overwrite tones without alpha blending, and the final frame maps tones to RGB colors once at the end.

## When to Use

- The user wants to upgrade flat/tiled 2D pixel art water in a pond or small lake.
- The user asks for tree reflections, shoreline lapping, ripples, glints, floating leaves, or bobbing lily pads in pixel art.
- The user needs a shader (Godot 4 `canvas_item`, Unity URP 2D HLSL) or CPU renderer that preserves strict palette purity and loops seamlessly.

## Step 1: Inspect the Project Before Writing Code

Do not invent a parallel water system or overwrite existing art choices. Inspect the project first:

1. Identify the engine, language, native pixel resolution, and camera angle (reference constants assume ~136x60 px pond in a 320x180 3/4 top-down game).
2. Check how ponds are currently rendered (tilemap layer, single sprite, shader, or custom canvas).
3. Check where trees, bushes, rocks, reeds, and lily pads live and whether trees already animate (e.g., wind sway).
4. Check if the project already has a water palette. Keep existing water colors if present; ask the user before introducing the default 10-tone palette in `references/palette-and-constants.md`.
5. If multiple ponds exist, ask which pond to convert first.

## Step 2: Enforce the Two Core Invariants

1. **Tone-index buffer only (zero alpha blending):** Maintain an integer `tone` buffer (`0..9`). Never alpha-blend layers; alpha blending creates hundreds of muddy shades. Convert `tone -> RGB` once after all six water layers finish.
2. **Whole-number loop cycles:** All animated motion uses `phase(t, cycles) = 2 * pi * cycles * t / LOOP` with `LOOP = 5.0` seconds and integer `cycles` only. Fractional cycle counts jump at the loop seam. Round every pixel offset to an integer.

## Step 3: Build Load-Time Masks and Maps

Compute static spatial fields once at load (or bake them to textures using `scripts/bake_pond_maps.py`):

- `filled`: pond silhouette with holes (lily pads, rocks, reeds) filled.
- `water`: `filled` minus holes (actual visible water pixels).
- `depth`: Euclidean distance transform of `(gaussian_blur(filled, sigma=2.0) > 0.5)`.
- `far_row[x]`: topmost pond row in column `x`; `row = y - far_row[x]`; `mid_y = median(pond_y)`.
- `things = filled & ~water`; `solid = things - lily_pads`.
- `shallow`: water touching shore, `y > mid_y`, and not within 2 px of `solid`.
- `lap_dist`: Euclidean distance to shore after a 5x5 morphological closing of the dry area.
- `along`: `atan2((y - pond_center_y) * 2.2, x - pond_center_x) * 60`.
- `contact`: water touching a solid piece, at or below that piece's middle row (never above, or it looks like an outline).
- `damp`: dry pixels touching the pond with `y > mid_y - 6`.
- `back_cols`: columns where `far_row[x] < mid_y`.
- `dark_cut`: 15th percentile luminance (`0.3 R + 0.59 G + 0.11 B`) of all opaque tree and bush pixels (use `scripts/compute_dark_cut.py`).

## Step 4: Render the Six Layers in Order

Scale sky row thresholds (`14` and `28`, ~1/4 and ~1/2 of front-to-back pond height) proportionally to the pond height. Keep all other pixel sizes fixed in pixels.

1. **Layer 1 - Depth:** `tone = 1` where `depth > 7`, `tone = 3` where `depth < 3`, else `2`.
2. **Layer 2 - Sky Light:** Where `depth >= 3`, set `tone = 3` if `row >= sky_row_1` and `tone = 4` if `row >= sky_row_2`.
3. **Layer 3 - Tree Reflections:** For each tree/bush behind the pond (base row above `far_row` at center column), flip its current-frame sprite vertically around `base_y`, squash height to `55%`, quantize luminance into 3 flat tones (`< dark_cut -> 0`, `< 110 -> 1`, else `2`), and apply whole-pixel horizontal line scroll (`amp = 0` for `r < 3`, `1` for `r < 30`, `2` for `r >= 30`; `dx = round(amp * sin(y * 0.75 - phase(t, 2)))`). Resolve overlaps with `min(existing_tone, new_tone)` so darker tones win.
4. **Layer 4 - Shore Edges:**
   - Set `tone = 7` where `shallow & (tone >= 3)`.
   - Lapping dashes: `dash = sin(along * 0.55 - phase(t, 2)) + 0.6 * sin(along * 0.23 + 1.3 - phase(t, 1)) > 0.55`, `ring = 3 if sin(phase(t, 2)) > 0.35 else 2`; set `tone = 5` where `lap_dist == ring` and `dash` and `tone >= 2` and not within 2 px of `solid`.
   - Solid contact: set `tone = 5` where `contact` and `sin(x * 0.9 + y * 0.4 - phase(t, 2)) > 0.3` and `tone >= 1`.
5. **Layer 5 - Back Bank:** Keep the far edge dark and quiet. For `x in back_cols`:
   - Paint `tone = 0` at `(far_row[x], x)`.
   - Mirror ground rows `k in (1, 2, 3, 4, 6)` downward into `far_row[x] + k` with `dx = round(sin(y * 0.45 - phase(t, 2)))` for `k >= 4`; classify mirrored ground pixel as `0` if luma `< 36`, `9` if `g > r + 12`, else `8`.
   - Faint ripples on `k in 2..5`: if `sin(x * 0.6 - phase(t, 1) + k * 1.7) + 0.6 * sin(x * 0.23 + k - phase(t, 1)) > 0.95` and `tone in (0, 8, 9)`, set `0` if `tone == 9` else `1`.
6. **Layer 6 - Life & Final Composite:**
   - Draw ripples (5 frames x 0.2 s, ellipse radii `(1,0),(2,1),(4,2),(6,3),(8,4)`, frames 4-5 keep `|dy| >= ry / 2`, tone 6 for frames 0-2 then tone 5), glints (20 random sky-zone dashes, 0.6 s life, 1->3->5->split->ends px, tone 6 center / 5 ends), and 1 px tone-0 shadows under bobbing lily pads into `tone`.
   - Convert `tone -> PALETTE[tone]` on water pixels; multiply `damp` dry ground pixels by `0.82`.
   - Draw lily pads (1 px lower when `sin(phase(t, 1) + 1.7 * k) > 0.4`), leaves (2 per loop: 1.2 s fall, 3.0 s float at 3 px/s with 1 px shadow below and tone-5 wake pixel behind, 0.6 s sink; landing spawns a ripple alongside 1 standalone drop per loop), and back-bank creep (`tone 0` at `(far_row[x] - 1, x)` when `sin(x * 0.35 - phase(t, 1)) + 0.5 * sin(x * 0.13 + 1 - phase(t, 1)) > 0.6`).

## Step 5: Verify Against the Spec

Run `scripts/audit_pond_frames.py` or `scripts/test_pond_suite.py` and verify every criterion in `references/verification-checklist.md`.

## Engine Mapping

See `references/engine-integration-guide.md` and starter shaders in `shaders/godot4/` and `shaders/unity_urp_2d/`.

## Pitfalls

- Alpha blending turns pixel art water into hundreds of muddy colors.
- Full-strength reflections overwhelm the pond; keep 3 flat dark tones and 55% squash.
- Fractional cycles per loop cause visible snaps at `t = LOOP`.
- Light pixels along the far bank read as neon; keep the back bank dark and subtle.
- Regular grid glints look like dead pixels; randomize positions and start times each loop.

---

## Integrated Skillset (sub-skills, scripts & tools)


| Sub-skill | Use it for |
|---|---|
| [`pixel-water-qa-auditor`](pixel-water-qa-auditor/SKILL.md) | Audit and verify pixel art pond water implementations against strict pixel-art invariants (exact palette purity with zero blended colors, seamless 5-second loop parity, reflection squash and wobble bounds, layer… |
| [`pond-mask-and-depth-baker`](pond-mask-and-depth-baker/SKILL.md) | Bake static pond spatial maps (smoothed shore depth, far-shore row offset, shallow water, smoothed lap distance, contact mask, and damp ground mask) from 2D ground art and water masks for Godot, Unity, or CPU pixel art… |

**Bundled resources:** `examples/` · `presets/` · `references/` · `scripts/` · `shaders/` · `tools/`

Original skillset overview: [`SKILLSET-README.md`](SKILLSET-README.md). Read the matching sub-skill before running its tools; tool CLIs are relative to this skill folder.
