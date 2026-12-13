---
name: godot-pixel-3d-fps
description: Build low-poly 3D pixel-texture worlds and 2.5D Doom/Wolfenstein FPS games in Godot 4.x. Use when configuring retro StandardMaterial3D properties, calculating texel density, extracting glTF materials from Blender, setting up Sprite3D FPS enemies with Alpha Cut Discard, placing integer-scaled HUD weapon sprites, or configuring SubViewportContainer stretch_shrink low-res rendering.
---

> **Nested sub-skill of [`godot-pixel-pipeline`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Godot Pixel 3D & 2.5D FPS

Configure retro low-poly 3D environments and Doom/Wolfenstein-style 2.5D FPS pipelines in Godot 4.x.

## When to Use

- Styling `StandardMaterial3D` for PS1/retro low-poly pixel textures.
- Importing `.glb` models from Blender and permanently extracting materials and textures.
- Building a 2.5D FPS with 3D walls (`GridMap` or meshes), `Sprite3D` billboard enemies, and a `CanvasLayer` HUD weapon.
- Implementing authentic 90s low-resolution 3D rendering via `SubViewportContainer` (`stretch_shrink`).

## Steps

### 1. Retro StandardMaterial3D Settings

Apply these values on every 3D pixel material (or batch-apply with `tools/godot_editor/apply_retro_3d_preset.gd`):

- `Texture Filter = Nearest` (enum 0; never leave default `Linear With Mipmaps`, enum 3).
- `Shading > Mode = Per-vertex` (retro faceted lighting).
- `Metallic = 0.0`, `Roughness = 1.0`, `Specular = 0.0` (removes modern glossy highlights).
- `Transparency = Disabled` (opaque) or `Alpha Scissor` with threshold `0.5` (sharp cutout alpha).
- Enable `Vertex Color > Use as Albedo` if using Blender vertex colors.

### 2. Retro Environment & Lighting

- Set `WorldEnvironment -> Tonemap -> Mode = Linear` (filmic tonemappers shift palette colors).
- Set `Ambient Light -> Source = Color` with a flat fill color.
- Disable `Glow`, `SSAO`, `SSIL`, and `SDFGI`.

### 3. Blender glTF (.glb) Import Workflow

1. Select the `.glb` in FileSystem -> Import dock -> **Advanced** -> **Actions... -> Extract Materials** into `res://assets/materials/`.
2. Run **Extract Textures** into `res://assets/sprites/` and apply Lossless / Mipmaps Off / Detect 3D Off import settings.
3. Run `scripts/set_nearest_materials.gd` via `File > Run` (`Ctrl+Shift+X`) in the Godot editor to permanently set `TEXTURE_FILTER_NEAREST` across all `.tres`/`.material` files. For quick game jams, attach `scripts/auto_nearest.gd` to the scene root instead.

### 4. 2.5D FPS Architecture

- **Walls/Floors**: Use `GridMap` + `MeshLibrary` or modular meshes with 64x64 or 128x128 pixel PNGs and `UV1 > Scale` tiling (`meters/texel = mesh_size_m / tex_px`).
- **Enemies/Props (`Sprite3D`)**: Set `Texture Filter = Nearest`, `Billboard = Enabled`, `Pixel Size = 1.0 / PPU`, `Alpha Cut = Discard` (writes depth buffer; avoid `Disabled`), `Shaded = Off` (classic Doom) or `On`, `Centered = Off`, `Offset = Vector2(-w/2, -h)`.
- **HUD Weapon**: Place a `CanvasLayer` after `SubViewportContainer`, add a `Sprite2D`, and attach `scripts/weapon_sprite.gd` with an integer `scale_factor`.

### 5. Low-Resolution Render (SubViewportContainer)

1. Add `SubViewportContainer` (`Anchor Preset = Full Rect`, `Stretch = On`, `Stretch Shrink = 6` for 320x180 on 1080p or `3` for 640x360, `Texture Filter = Nearest`).
2. Add a child `SubViewport` (`MSAA 3D = Disabled`, `Screen Space AA = Disabled`) and move the entire 3D world inside it.
3. Keep `HUD (CanvasLayer)` as a sibling after `SubViewportContainer` so UI and weapons stay crisp.
4. If using `psx_retro.gdshader`, set `vertex_snap_res` equal to the SubViewport vertical resolution (e.g. `180.0` or `240.0`).

## Gotchas

- Forgetting `Texture Filter = Nearest` on `SubViewportContainer` makes the entire low-res render blurry.
- Leaving `Alpha Cut = Disabled` on `Sprite3D` disables depth writes and causes overlapping enemies to sort incorrectly.
- Use `tools/python/ppu_texel_calc.py` to keep `pixel_size`, wall texel density, and `stretch_shrink` mathematically consistent.
