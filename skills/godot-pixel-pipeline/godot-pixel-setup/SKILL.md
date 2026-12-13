---
name: godot-pixel-setup
description: Configure Godot 4.x (4.3+ and 4.0-4.2) pixel-art projects, project.godot settings, texture import defaults, folder structure, and troubleshoot blurry sprites, color shifts, shimmer, or sorting issues. Use when setting up a new Godot pixel-art game, auditing project/import settings, migrating Unity pixel settings to Godot 4, or fixing pixel rendering artifacts.
---

> **Nested sub-skill of [`godot-pixel-pipeline`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Godot Pixel Setup

Establish the shared foundation for any Godot 4.x pixel-art project (2D, 3D low-poly, 2.5D FPS, or 2.5D Top-Down) and diagnose rendering issues.

## When to Use

- Starting a new Godot 4 pixel-art project and choosing stretch, filter, or AA settings.
- Configuring PNG import presets (`Lossless`, `Mipmaps Off`, `Detect 3D Off`, `Fix Alpha Border On`).
- Deciding between 2D, 3D, 2.5D FPS, or 2.5D Top-Down scene architectures.
- Translating Unity pixel-art terminology (`Point`, `Compression=None`) into Godot 4 equivalents.
- Troubleshooting blurry textures, tile bleeding, palette corruption, shimmer, or pixel jitter.

## Steps

1. Identify the game type using `references/decision-matrix.md` (`2D`, `3D low-poly`, `2.5D FPS`, or `2.5D Top-Down`).
2. Enforce the Three Golden Rules before adding assets:

   - **Single palette**: Lock all assets to one 16-64 color palette and export strictly as PNG (never JPG).
   - **Consistent PPU**: Choose one Pixels Per Unit value (typically `16`, `32`, or `48`) and never mix densities in the same scene. In 3D/Sprite3D, set `pixel_size = 1.0 / PPU`.
   - **Nearest filtering at every layer**: Set project default `Nearest` for 2D, `StandardMaterial3D` `Texture Filter = Nearest` for 3D, and `filter_nearest` hints on custom shader uniforms.

3. Apply core `Project Settings` (Advanced Settings enabled):

   - `rendering/textures/canvas_textures/default_texture_filter` = `Nearest` (2D only; does not affect 3D).
   - `display/window/stretch/mode` = `canvas_items` (crisp UI) or `viewport` (full retro low-res 2D+3D).
   - `display/window/stretch/aspect` = `keep`.
   - `display/window/stretch/scale_mode` = `integer` (Godot 4.2+; for 4.0-4.1 use a fixed integer window size).
   - `rendering/2d/snap/snap_2d_transforms_to_pixel` = `On`.
   - `rendering/anti_aliasing/quality/msaa_3d` = `Disabled` and `rendering/anti_aliasing/quality/screen_space_aa` = `Disabled`.

4. Configure texture import defaults (multi-select in FileSystem -> Import dock -> Reimport):

   - `Compress > Mode` = `Lossless` (prevents VRAM block corruption).
   - `Mipmaps > Generate` = `Off` (exception: enable with `Nearest With Mipmaps` only if distant 3D shimmer is severe).
   - `Detect 3D` = `Off` for any texture used in 3D (prevents silent fallback to VRAM + mipmaps).
   - `Process > Fix Alpha Border` = `On` (removes dark fringes around transparent edges).

5. Create the standard folder tree (`assets/raw/`, `assets/sprites/`, `assets/tilesets/`, `assets/models/`, `assets/materials/`, `assets/shaders/`, `scenes/`, `scripts/`) and place an empty `.gdignore` file inside `assets/raw/`.
6. Run `tools/python/validate_pixel_project.py` and verify every item in `references/checklist.md`.

## Gotchas

- Godot 4 removed the Godot 3 import-time `Filter` flag; filtering is now controlled per project default (2D), node (`CanvasItem`), 3D material, or shader uniform.
- Leaving `Detect 3D` enabled causes Godot to silently rewrite 3D texture imports to `VRAM Compressed` with mipmaps, ruining pixel palettes.
- `viewport` stretch mode pixelates UI fonts too; switch to `canvas_items` or increase Theme font sizes if text becomes unreadable.
- Consult `references/troubleshooting.md` for all 18 symptom-to-fix mappings.
