---
name: godot-pixel-2d-topdown
description: Build 2D pixel-art games and 2.5D Top-Down games (Y-Sort 2D or HD-2D Octopath style) in Godot 4.x. Use when configuring Camera2D integer zoom and pixel snapping, TileMapLayer or TileMap (4.0-4.2) with texture padding, AnimatedSprite2D SpriteFrames, Y-sort hierarchies with foot pivots, or HD-2D Sprite3D Fixed Y billboards.
---

> **Nested sub-skill of [`godot-pixel-pipeline`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Godot Pixel 2D & 2.5D Top-Down

Implement crisp 2D pixel-art scenes and both 2.5D Top-Down architectures (pure 2D Y-Sort and 3D HD-2D) in Godot 4.x.

## When to Use

- Setting up a 2D pixel-perfect `Camera2D` with integer zoom and `floor()` snapping.
- Configuring `TileMapLayer` (Godot 4.3+) or `TileMap` (4.0-4.2) to prevent texture bleeding.
- Importing sprite animations into `AnimatedSprite2D` / `SpriteFrames`.
- Building a Zelda/RPG Maker style 2.5D Top-Down scene with `y_sort_enabled`.
- Building an Octopath-style HD-2D scene with 3D world geometry and `Sprite3D` characters.

## Steps

### 1. 2D Base Setup

- Set base viewport size low (for example `640x360`), `stretch/mode = canvas_items`, `scale_mode = integer`, and `default_texture_repeat = Disabled`.
- Draw sprites at 1:1 scale; never enlarge sprites with node `scale`. Magnify using integer `Camera2D.zoom`.
- Attach `scripts/pixel_camera_2d.gd` to `Camera2D` to enforce integer `pixel_scale` and `global_position = global_position.floor()` in `_physics_process`.

### 2. TileMapLayer (Godot 4.3+) / TileMap (4.0-4.2)

- Pack tiles into a single atlas PNG with 1-2 px separation between tiles.
- Keep `Use Texture Padding = On` on the TileSet Atlas Source to eliminate edge bleeding.
- Set `Y Sort Origin` on tall tiles (trees, pillars) to the base/trunk pixel row.
- Add collision polygons on TileSet Physics Layers.

### 3. Animations (AnimatedSprite2D)

- Export frames as horizontal/row sheets via Aseprite CLI or numbered PNGs (`char_0.png`, `char_1.png`).
- Set retro animation speed to 6-12 FPS per animation in `SpriteFrames`.

### 4. 2.5D Top-Down Approach A: Pure 2D Y-Sort

- Structure the scene tree:

  - `World (Node2D)` with `y_sort_enabled = On`
  - `Ground (TileMapLayer)` with `y_sort_enabled = Off` (always beneath)
  - `WallsAndProps (TileMapLayer)` with `y_sort_enabled = On`
  - `Characters (Node2D)` with `y_sort_enabled = On`, each `CharacterBody2D` having a child `Sprite2D` with `Centered = Off` and `Offset = Vector2(-w/2, -h)` so origin sits at the feet.

### 5. 2.5D Top-Down Approach B: HD-2D (3D World + Sprite3D)

- Build the floor and props as 3D meshes with tiling pixel textures and retro `StandardMaterial3D`.
- Configure each character `Sprite3D`:

  - `Billboard = Fixed Y` (rotates around Y only so sprites never lie flat under a tilted camera)
  - `Texture Filter = Nearest`
  - `Alpha Cut = Discard` (writes depth for accurate occlusion behind 3D props)
  - `Shaded = On` (receives 3D directional/ambient lighting)
  - `Pixel Size = 1.0 / PPU` (e.g. `0.03125` for PPU=32)
  - `Double Sided = On`, `Centered = Off`, `Offset = Vector2(-w/2, -h)`
  - Optional: `Cast Shadow = On` for crisp pixel-shaped shadows.

- Tilt `Camera3D` to 50-60 degrees with FOV 40-55.

## Gotchas

- Fractional `Camera2D.zoom` values immediately create uneven pixel widths.
- If a character suddenly pops behind an obstacle instead of smoothly occluding, verify the foot pivot (`Offset = (-w/2, -h)`), tile `Y Sort Origin`, or `Alpha Cut = Discard` (in HD-2D).
