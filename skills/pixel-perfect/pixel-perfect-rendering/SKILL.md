---
name: pixel-perfect-rendering
description: >-
  Set up a pixel art game to render pixel perfect: nearest-neighbor texture filtering,
  one base resolution scaled by whole numbers with black bars, pixel snapping, and a
  single pixel size for all assets. Use when pixel art looks blurry, lumpy, or sprites
  look pasted together, when adding new pixel art assets to a game, or when configuring
  Godot 4 or Unity pixel-perfect rendering. Includes scene audit scripts.
---

> **Nested sub-skill of [`pixel-perfect`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Pixel Perfect Rendering

Use this skill when pixel art in a game looks **blurry**, **lumpy** (pixels crawl when
the camera moves), or **pasted together** (one sprite's pixels are a different size).
The art is usually fine; the game is drawing it wrong.

## Before writing code: inspect the project

1. Engine and version (Godot 4.x, Unity, or custom/web).
2. Current window, viewport and stretch settings.
3. Texture import settings (filter, mipmaps, compression).
4. Camera settings (zoom value).
5. How UI is scaled relative to the game.
6. The pixel size the sprites and tiles were drawn at.

Change **settings before code**. Keep the user's art and base resolution. If the art
has mixed pixel sizes, list the files and ask before resizing anything.

## How it works

- **Blurry** = a Linear texture filter blends pixels into neighbors. Nearest copies
  each pixel as a hard square.
- **Lumpy** = fractional scaling (e.g. 5.45x) makes some pixels 5 and some 6 screen
  pixels wide; the wide columns crawl when the camera moves. Scale by whole numbers
  only and fill the rest of the window with black bars.
- **Pasted together** = a sprite drawn at scale 2 has pixels twice the size of
  everything else (mixels). Draw everything at scale 1 at the game's resolution.

## The 8 rules

1. Texture filter **Nearest** everywhere. No mipmaps, no lossy compression on sprites.
2. One **base resolution**, scaled by whole numbers, black bars for the remainder.
3. **Snap** camera and every sprite position to whole game pixels when drawing.
4. One pixel size for everything. Nothing scaled other than 1 (flips are fine).
5. No runtime rotation of pixel art except 90-degree steps or drawn rotations.
6. Pixel fonts at native size, antialiasing off.
7. Particles and effects on the same pixel grid as sprites.
8. Before a new asset goes in, check its pixel size against a tile at 1x
   (`scripts/pixel_size.py`).

## Numbers that matter

- One base resolution for the whole game. 384x216 fills 1080p at 5x, 4K at 10x, and
  6x with bars at 1440p. 320x180 fills 1080p / 1440p / 4K exactly at 6x / 8x / 12x.
- Scale = biggest whole number that fits the window, never below 1.
- Every sprite, tile, effect and UI element at scale 1. Camera zoom in whole numbers.
  Rotation only in steps of 90 degrees.

See `scripts/integer_scale.py` for the tested implementation:

```
function integer_scale(window_w, window_h, base_w, base_h):
    scale = max(1, min(floor(window_w / base_w), floor(window_h / base_h)))
    bar_x = max(0, floor((window_w - base_w * scale) / 2))   # clamp to 0; overflow crops
    bar_y = max(0, floor((window_h - base_h * scale) / 2))
    return scale, bar_x, bar_y
```

## Engine setup

### Godot 4 (Project Settings)

```
[display]
window/size/viewport_width=384
window/size/viewport_height=216
window/size/window_width_override=1920
window/size/window_height_override=1080
window/stretch/mode="viewport"
window/stretch/scale_mode="integer"
[rendering]
textures/canvas_textures/default_texture_filter=0
2d/snap/snap_2d_transforms_to_pixel=true
2d/snap/snap_2d_vertices_to_pixel=true
```

Editor: Display > Window > Size and Stretch (Mode `viewport`, Scale Mode `integer`,
4.2+), Rendering > Textures > Canvas Textures > Default Texture Filter `Nearest`,
Rendering > 2D > Snap (both snap options on). Sprites imported Lossless; fonts
Antialiasing None. With those, the engine does integer scaling for you. See
`references/godot-setup.md` and the audit script `scripts/pixel_audit.gd`:

```
for line in PixelAudit.audit(get_tree().root): print(line)
```

### Unity

Every sprite: Filter Mode Point (no filter), Compression None, Generate Mip Maps
off, same Pixels Per Unit everywhere. A Pixel Perfect Camera component set to the base
resolution and same PPU. Anti-aliasing off (Quality settings or URP asset). See
`references/unity-setup.md`.

### Custom engine / web

Render the game to an off-screen target at the base resolution, then draw that
target once at `scale` with nearest sampling at `(bar_x, bar_y)`. On a canvas:
`imageSmoothingEnabled = false` and CSS `image-rendering: pixelated`.

## Pitfalls

- A project default of Nearest does not change a node or material set to Linear by
  hand. Find those.
- A sprite under a scaled parent is scaled too. Check **total** scale, not the
  node's own.
- UI drawn at 2x over a 1x game is two pixel sizes on one screen. Draw the UI at
  the base resolution.
- Do not stretch to fill the bars on odd screen sizes; that brings uneven pixels back.
- A fractional camera zoom has the same effect as a fractional window scale.
- AI-generated "pixel art" usually has no clean grid, so `pixel_size` returns 1 even
  when pixels look big. Flag those files to the user; do not resize them blindly.

## Audit a running scene (Godot)

`scripts/pixel_audit.gd` walks a scene and lists exactly what breaks the rules:
own filter not Nearest, sprite/tilemap total scale != 1 (flips fine), rotation not
in 90-degree steps, camera zoom not whole, antialiased label font. Tested in Godot
4.6 on a scene with one clean sprite and one offender per rule — it lists exactly the
offenders, and passes flipped sprites, 270-degree rotations, zoom-2 cameras and
unantialiased fonts.

## Verify it works

- `integer_scale(1920,1080,384,216)` -> (5,0,0); `(2560,1440,384,216)` -> (6,128,72);
  `(1366,768,384,216)` -> (3,107,60); `(300,200,384,216)` -> scale 1.
- `pixel_size` is 1 for a native sprite, 2 for the same sprite scaled 2x with nearest,
  1 for it scaled 1.5x.
- Screenshot at a non-multiple window: every game pixel is the same whole number of
  screen pixels wide and tall, bars are black.
- Zoomed-in screenshot has no in-between colors on sprite edges.
- Run the audit on a test scene; it should list exactly the offenders.

## Report back

Tell the user: what you changed, which assets break rule 4 or 8, and where the base
resolution is set.
