# Godot 4.x Pixel-Art Decision Matrix & Reference Tables

## 1. Game Type Quick Decision Table

| Game Type | Scene Root | Source of Pixel Look | Critical 3 Settings |
|---|---|---|---|
| **2D** | `Node2D` | Canvas filter + stretch settings | Default Filter = `Nearest`, Stretch Mode = `canvas_items`, Scale Mode = `integer` |
| **3D (low-poly)** | `Node3D` | Material filter + texel density | Material Texture Filter = `Nearest`, Mipmaps = `Off`, Shading = `Per-vertex` |
| **2.5D FPS** | `Node3D` + `CanvasLayer` | Sprite3D billboard + low-res render | Billboard = `Enabled`, Alpha Cut = `Discard`, SubViewport `stretch_shrink` |
| **2.5D Top-Down** | `Node2D` (Y-sort) or `Node3D` (HD-2D) | Y-sort ordering or Sprite3D billboard | `y_sort_enabled`, Sprite3D Billboard = `Fixed Y`, pivot = foot point |

## 2. PPU (Pixels Per Unit) Equivalents (Example: PPU = 32)

| Context | Rule | Example (PPU = 32) |
|---|---|---|
| 2D | 1 texture px = 1 canvas unit; magnify with `Camera2D.zoom` | `zoom = Vector2(4, 4)` -> 4x on screen |
| 3D | `pixel_size = 1 / PPU` (meters/pixel) | `pixel_size = 0.03125` |
| Sprite3D (2.5D) | 32 px texture -> 1 m height | `pixel_size = 0.03125` |
| 3D wall tiling | `meters/texel = mesh_size_m / texture_px` | 3 m wall, 96 px texture -> 3.125 cm/texel |

## 3. Stretch Mode Selection

| Mode | Behavior | Best For |
|---|---|---|
| `canvas_items` | 2D canvas renders at window resolution; sprites scale via Nearest; UI text stays sharp | Most pixel-art games (recommended default) |
| `viewport` | Entire root viewport (2D and 3D) renders at base resolution then scales up | Pure retro look: PS1-era render, low-res 3D + UI |

## 4. Unity-to-Godot 4 Glossary

| Unity Term | Godot 4 Equivalent |
|---|---|
| Filter Mode = Point | Texture Filter = `Nearest` |
| Generate Mip Maps = Off | Import: `Mipmaps > Generate = Off` |
| Compression = None | Import: `Compress > Mode = Lossless` |
| Sprite Renderer | `Sprite2D` / `AnimatedSprite2D` (2D), `Sprite3D` (2.5D) |
| Material > Albedo | `StandardMaterial3D` -> Albedo -> Texture |
| Texture Atlas | 2D tiles: TileSet Atlas Source; sprites: `AtlasTexture` |
| Import Preset | Import dock multi-select + Reimport (or `.import` batch patch) |
