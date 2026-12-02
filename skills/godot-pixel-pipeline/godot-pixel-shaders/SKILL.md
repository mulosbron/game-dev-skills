---
name: godot-pixel-shaders
description: Author and apply Godot 4.x retro pixel shaders (.gdshader) including PSX vertex-snapping and affine texture mapping, 2D ordered Bayer dithering and posterization, and palette-swap shaders. Use when writing custom Godot 4 pixel shaders, fixing washed-out shader colors, or matching PSX vertex snap resolution to a SubViewport.
---

> **Nested sub-skill of [`godot-pixel-pipeline`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Godot Pixel Shaders

Apply and customize Godot 4.x `.gdshader` files for PS1-era 3D distortion, 2D ordered dithering, and palette swapping.

## When to Use

- Adding PS1/PSX vertex jitter, affine texture warping, and color banding to 3D meshes or FPS walls.
- Applying 2D posterization + 4x4 Bayer ordered dithering to a sprite or full-screen `ColorRect` post-process.
- Implementing palette swaps for character skins or enemy variants using an `N x 1` palette texture.
- Debugging shader color shifts or missing nearest filtering in custom materials.

## Steps

1. Choose the shader by target:

   - **3D PS1 world / 2.5D FPS walls**: Assign `assets/shaders/psx_retro.gdshader` to a `ShaderMaterial` on mesh surfaces (or `Sprite3D` `Material Override`).
   - **Full-screen 2D retro color**: Place a full-rect `ColorRect` inside a `CanvasLayer` and assign `assets/shaders/posterize_dither.gdshader`.
   - **Single 2D sprite effect**: Assign `assets/shaders/posterize_dither.gdshader` or `assets/shaders/palette_swap.gdshader` to `Sprite2D.material`.

2. Tune uniforms carefully:

   - In `psx_retro.gdshader`: match `vertex_snap_res` to the SubViewport vertical resolution (`180.0` or `240.0`), toggle `affine_mapping` (`false` on large flat surfaces if warping is too extreme), and set `color_levels` between `16.0` and `32.0`.
   - In `posterize_dither.gdshader`: set `levels` (`2.0` for Game Boy style, `4.0-8.0` for subtle retro) and `dither_strength` (`1.0` for Bayer dither, `0.0` for flat banding).
   - In `palette_swap.gdshader`: supply an `N x 1` PNG palette texture (`Lossless`, `Mipmaps Off`) to `palette_tex`.

3. Follow Godot 4 shader rules:

   - Always annotate color texture uniforms with `: source_color, filter_nearest` (custom shaders bypass `StandardMaterial3D` texture filter settings).
   - Always guard perspective division with `if (clip.w > 0.0001)` before NDC vertex snapping so vertices behind the camera do not corrupt geometry.
   - Do not use Godot 3's removed `render_mode vertex_lighting`; use `StandardMaterial3D` `Per-vertex` shading or pass a varying normal to fragment for directional Lambert shading.

## Gotchas

- Omitting `: source_color` causes linear/sRGB mismatch and washed-out colors.
- Omitting `filter_nearest` on `sampler2D` makes textures sample linearly even if the project default is Nearest.
