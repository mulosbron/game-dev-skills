---
name: sprite-cleanup-inspector
description: Inspect, trim, de-halo, and QA-check extracted pixel art RGBA sprites and sliced animation sheets. Use when extracted sprites have leftover arms/brackets, green grass rims, baked shadows/glows, inconsistent sprite heights, or flipped animation frames.
---

> **Nested sub-skill of [`sprite-scene-extractor`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# sprite-cleanup-inspector

Clean up extracted pixel-art sprites and sliced animation sheets while preventing accidental damage to dark foliage or outlines.

## When to Use

- Cutout props brought along support bars, lantern arms, or wall slivers.
- Sprites have ground-color rims (e.g., green grass fringes on chests or lanterns) or baked-in shadows and glows.
- An AI-generated sprite sheet returned frames facing the wrong direction or scaled larger than the target scene.

## Steps

1. Inspect raw cutouts from `scripts/prop_extractor.py` against `plate.png`.
2. Classify each prop's cleanup needs before running `scripts/sprite_cleaner.py`:
   - **Attached supports (arms, brackets)**: Set `trim_top`, `trim_bottom`, `trim_left`, or `trim_right` row/column counts.
   - **Ground color rims**: Sample the offending ground RGB color from `plate.png` and configure `drop_colors` with `border_only: true` so interior sprite pixels remain safe.
   - **Baked shadows / glows**: Enable `remove_shadow` or `remove_glow` only on props where dynamic engine shadows/lighting will replace them (lanterns, chickens, chests). Keep both disabled on dark leafy bushes over green grass.
3. Run `tools/spritecook_cli.py clean` to emit cleaned PNGs, an updated `scene_manifest.json` (with adjusted `(x, y)` coordinates after any top/left trims), and `inspection_sheet.png`.
4. Visually inspect `inspection_sheet.png` to confirm no holes were cut into foliage or outlines.
5. For animated sheets, run `tools/spritecook_cli.py slice-sheet` with `--target-height` to report scale drift and `--flip-cells` to unify facing direction.

## Gotchas

- Trimming top or left rows shifts the sprite's top-left origin in the scene; always let `sprite_cleaner.py` update `x` and `y` in `scene_manifest.json` automatically so placement remains pixel-exact.
- Never apply global shadow removal blindly across all props; dark leaves on green grass mimic grass shadows.
- Always check sprite sheet scale before exporting to your engine; if a sheet came back 1.2x larger than the scene, regenerate or nearest-neighbor rescale deliberately rather than mixing pixel sizes.
