---
name: pixel-perfect-setup
description: Set up pixel-perfect rendering in a 2D pixel art game (Godot 4, Unity, or custom/HTML5 Canvas) so every game pixel draws as a hard square of the same whole-number size. Use when the user says their pixel art looks blurry, lumpy when the camera moves, has mixels or pasted-together sprites, or asks to configure viewport scaling, nearest texture filtering, pixel snapping, or pixel-perfect camera settings.
---

> **Nested sub-skill of [`pixel-perfect`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Pixel-Perfect Setup

Configure a 2D pixel art game project so every game pixel renders as one hard square of the same whole-number screen-pixel size, eliminating blurriness, uneven pixel crawling, and mismatched pixel sizes (mixels).

## When to Use

- Pixel art looks blurry or smeared when scaled up.
- Pixels look uneven or crawl ("lumpy") when the camera moves.
- Some sprites, UI elements, or particles look pasted onto the scene at a different pixel size.
- Setting up a new Godot 4, Unity, or custom/web pixel art project from scratch.

## Steps

### 1. Inspect the Project Before Editing

Before writing or modifying any code, inspect:

- Engine and version (e.g., Godot 4.2+, Unity Built-in vs URP, or HTML5 Canvas / custom renderer).
- Current window, viewport, and stretch/scaling settings.
- Texture import settings (filtering, mipmaps, compression, Pixels Per Unit).
- Camera configuration (zoom, snapping, Pixel Perfect Camera component).
- UI scaling setup (whether UI renders at base resolution or a separate scale).
- Native pixel size of existing sprites and tiles.

Change engine and project settings before changing code. Keep the user's existing art and base resolution if one is already established. If assets have mixed pixel sizes, list the offending files and ask the user before resizing anything.

### 2. Choose or Confirm One Base Resolution

Every sprite, tile, effect, and UI element shares one base resolution, scaled by the largest whole number that fits the window (minimum 1) with black bars filling the remainder:

- `384 x 216`: fills 1080p at 5x and 4K at 10x; renders at 6x with bars (128 px left/right, 72 px top/bottom) on 1440p.
- `320 x 180`: fills 1080p (6x), 1440p (8x), and 4K (12x) with zero bars.

Use `tools/integer_scale.py` or `tools/resolution_matrix.py` to verify target resolutions.

### 3. Apply the Eight Rules

1. Texture filter **Nearest / Point** everywhere. Disable mipmaps and lossy compression on sprites.
2. One base resolution scaled by whole numbers only; fill leftover space with black bars.
3. Snap the camera and every sprite position to whole game pixels when drawing.
4. One pixel size for everything. Draw every sprite, tile, effect, and UI element at total scale 1 (negative flip `-1` is allowed).
5. No runtime rotation of pixel art, except 90-degree steps or hand-drawn rotations.
6. Render pixel fonts at their native size with antialiasing turned off.
7. Keep particles and effects on the same pixel grid as the sprites.
8. Check every new asset's pixel size against a 1x tile before adding it to the project.

### 4. Configure the Target Engine

Consult `references/engine-settings-guide.md` and `assets/` for exact settings:

- **Godot 4 (4.2+)**: Apply `assets/godot4-project-settings.cfg` to `project.godot` (`viewport` stretch mode, `integer` scale mode, `Nearest` default texture filter, 2D transform and vertex pixel snap enabled). Keep sprites on Lossless compression and fonts on Antialiasing None.
- **Unity**: Set every sprite to Filter Mode `Point (no filter)`, Compression `None`, Generate Mip Maps off, and identical Pixels Per Unit. Add a `Pixel Perfect Camera` set to the base resolution and matching PPU. Turn off anti-aliasing in Quality settings or the URP asset.
- **Custom engine or HTML5 Canvas**: Render to an off-screen target at the base resolution, then blit once at integer `scale` to `(bar_x, bar_y)` using nearest sampling. On web canvas, set `ctx.imageSmoothingEnabled = false` and CSS `image-rendering: pixelated` (see `assets/canvas-pixel-perfect.css`).

### 5. Audit Assets and Scenes

- Run the asset pixel-size audit (`pixel-art-asset-audit` skill / `tools/pixel_size_checker.py`) to detect sprites scaled up 2x or assets with broken grids.
- Run the runtime scene audit (`pixel-perfect-scene-audit` skill / `scripts/godot4/pixel_audit.gd` or `scripts/unity/PixelPerfectSceneAudit.cs`) to catch per-node filter overrides, inherited parent scaling, non-90-degree rotations, fractional camera zoom, and antialiased fonts.

### 6. Verify and Report Back

Verify before finishing:

- Test integer scaling at a non-multiple window size (e.g., 1366x768 or 2560x1440 for 384x216): every game pixel has identical whole-number screen dimensions and bars are solid black.
- Zoom into a screenshot to confirm zero blended in-between colors on sprite edges.
- Confirm the scene audit returns zero problems on clean scenes and catches all six offender types on a test scene.

Report to the user: what settings or files were changed, which assets break rule 4 or rule 8, and where the base resolution is configured.

## Gotchas

- A project default of Nearest does not override a node or material manually set to Linear. Always audit individual nodes.
- A sprite under a scaled parent inherits that scale. Always check global/total scale, not local scale.
- UI drawn at 2x over a 1x game creates mixels. Draw UI at the base resolution.
- Never stretch the viewport to eliminate black bars on odd monitor sizes; fractional scaling immediately reintroduces uneven pixels.
- A fractional camera zoom (e.g., 1.5x) causes the same pixel crawling as a fractional window scale.
- AI-generated pixel art often lacks a clean grid, causing `pixel_size()` to return 1 even when art pixels look oversized. Flag those files to the user instead of resizing blindly.
