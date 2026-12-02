---
name: 2d-see-through-auditor
description: Audit a 2D game project before adding see-through occlusion effects. Use when inspecting engine setup, Y-sorting, sprite origins, tilemap layers, existing shaders, pixel-art scale, or sprite sheet frame borders for compatibility with fade, dither, cutout, silhouette, or outline effects.
---

> **Nested sub-skill of [`see-through`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# 2D See-Through Project Auditor

Inspect a 2D game codebase and art assets before implementing occlusion effects so the integration fits the existing architecture without regressions.

## When to Use

- Before implementing any 2D see-through effect in an unfamiliar codebase.
- When diagnosing why a dither window is misaligned, why Bayer dots look too small, why all trees fade together, or why outline pixels vanish at frame edges.

## Audit Steps

1. **Identify Engine & Rendering Stack**: Detect engine (Godot, Unity, custom), language, and renderer (2D canvas, URP 2D, custom OpenGL/WebGL).
2. **Check Depth Sorting & Origins**: Verify whether Y-sorting is enabled and inspect whether player and occluder origins sit at their feet or center. Flag centered origins so cover points and shader targets are offset correctly.
3. **Check Occluder Representation**: Inspect whether trees, walls, and roofs are standalone sprites or painted onto a single TileMap layer. If they share a tile layer, warn the user before converting them to individual sprites.
4. **Inventory Existing Shaders**: List every shader/material already attached to occluders (wind sway, hit flash, outline). Mark them for shader merging rather than replacement.
5. **Measure Pixel Scale & Character Size**: Record character visible dimensions `(w, h)` and sprite scene scale. Compute scaled radii relative to the 20 x 36 px baseline (use `tools/radius_scaler.py`).
6. **Check Sprite Sheet Borders**: If Outline mode is requested, run `tools/spritesheet_border_checker.py` on character sheets to confirm a >= 1 px transparent border around every frame.

## Output Format

Produce a concise audit report covering: Engine/Scale, Origin Alignment, Tilemap Conflicts, Existing Shaders to Merge, Recommended Scaled Radii, Sprite Sheet Border Status, and Recommended Mode(s).
