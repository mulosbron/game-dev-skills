---
name: 2d-see-through
description: Implement 2D see-through occlusion effects (fade, Bayer 4x4 dither, dithered fade, cutout, silhouette, or 1px outline) when a player walks behind trees, walls, or roofs. Use when adding occlusion visibility, pixel-art-safe dither windows, clipped silhouettes, or Godot/Unity/GLSL see-through shaders to a 2D game.
---

> **Nested sub-skill of [`see-through`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# 2D See-Through Effect Implementation

Keep a 2D character visible when walking behind occluders (trees, walls, roofs) using one of six pixel-art-aware looks, integrated cleanly into the project's existing sorting and shader setup.

## When to Use

- The user wants a 2D player to remain visible behind trees, buildings, walls, or roofs.
- The user asks for fade, ordered dither, dithered fade, cutout hole, silhouette, or outline occlusion effects.
- The user wants per-object occlusion without breaking Y-sorting, existing shaders, or pixel-art palettes.

## Workflow

### Step 1: Audit the Project Before Writing Code

Inspect the codebase first. Do not invent a parallel rendering system or alter existing art and draw order. Check:

- Engine and language (Godot 4, Unity, custom GLSL/HLSL).
- Depth sorting method (e.g., Y-sort) and sprite origin placement (feet vs centered).
- Whether occluders are individual sprites or painted on a single tilemap layer. If they are on one tilemap layer, inform the user before splitting them, because a single layer shares one opacity/material.
- Which occluder sprites already use custom shaders (wind sway, outline, lighting). Never overwrite an existing shader; merge the pixel-drop logic into it.
- Pixel art render scale (native art resolution vs scaled sprites in scene).
- Character sprite dimensions (reference baseline is 20 x 36 px) and whether sprite sheet frames have a 1 px transparent border (required for Outline mode).

If the user has not chosen a look, ask which look they want (or whether to mix looks per object, such as dithered fade for large trees/buildings and silhouette for small objects).

### Step 2: Select and Scale Parameters

Scale radii proportionally from the 20 x 36 px baseline using `scale = char_height / 36.0` (see `references/modes-and-tuning.md`). Expose all parameters as inspector/config settings, and ensure `fade_to = 1.0` or `radius = 0.0` cleanly disables the effect with zero visual diff.

### Step 3: Implement Per-Object State and Behind Detection

Give every occluder its own `amount` (eased linearly between `0` and `1` over `ease_time = 0.2 s`, 12 frames at 60 fps) and its own material instance so only the covering object opens.

Implement the two-part `is_behind()` test:

1. **Depth check**: Return `false` if `feet.y >= object.base_y` (in a Y-down scene).
2. **Cover check**:
   - For `SILHOUETTE` and `OUTLINE`: bounding-box overlap is sufficient because the clip mask handles exact per-pixel visibility.
   - For `FADE`, `DITHER`, `DITHERED_FADE`, and `CUTOUT`: sample a 3 x 4 point grid across the character's box (`feet + ((ix + 0.5)/3 - 0.5, (iy + 0.5)/4 - 1) * char_size`) against the occluder's opaque pixels (`Sprite2D.is_pixel_opaque` in Godot, or a precomputed alpha bitmask elsewhere). Activate when `hidden >= 1` and `hidden >= cover_needed * 12` (default `cover_needed = 0.25`, i.e., 3 of 12 points).

### Step 4: Implement the Chosen Look

- **Fade**: Lerp opacity from `1.0` to `fade_to` (`0.4`). Blends colors.
- **Dither / Dithered Fade / Cutout**: Use a single fragment shader with a 4x4 Bayer matrix and `discard` (GLSL/Godot) or `clip()` (HLSL). Compute `cell = floor(world_pos / art_scale)`. Set `soft = 0, keep = 0` for Cutout, `keep = 0.375` (6/16 pixels) for Dithered Fade.
- **Silhouette**: Clip a single flat-color copy of the player to the occluder's pixels (`CLIP_CHILDREN_AND_DRAW` in Godot, Sprite Mask + Visible Inside Mask in Unity, stencil buffer in custom engines). Mirror position, animation, frame, and flip. Disable clipping and hide the copy when `amount == 0`.
- **Outline**: Reuse the same clipped copy and swap its shader to the 4-neighbor edge detector (`a >= 0.5` and `min(up, down, left, right) < 0.5`).

See `references/engine-porting-guide.md` for engine-specific implementation details.

### Step 5: Verify and Report

Run automated tests or add a runtime debug key that cycles all looks (see `references/pitfalls-and-checklist.md`). Report back which look, exact parameter values, and file locations the user can tweak.

## Gotchas

- Never trigger Fade/Dither/Cutout on bounding-box overlap alone; transparent canopy corners trigger it ~10 px too early.
- Never dither the entire sprite; keep the dither inside a localized window around the player to avoid eye strain and flicker.
- Never assume feet-origin without checking; centered origins shift both the cover grid and shader window up by half a character height.
- Divide `world_position` by sprite scale before `floor()` if sprites are scaled up in the scene; otherwise Bayer dots are smaller than art pixels.
- Verify a 1 px transparent border around every sprite sheet frame before enabling Outline mode, or frame edges sample adjacent frames and drop outline pixels.
