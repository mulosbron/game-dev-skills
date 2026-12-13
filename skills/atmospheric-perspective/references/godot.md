# Godot 4 — atmospheric perspective shader

Tested in Godot 4.6 against the Python bake: the shader matches the Python
version on every pixel, within 1 of 255.

## The shader and its helper

| File | What it does |
|---|---|
| [`../scripts/godot4/atmospheric_perspective.gdshader`](../scripts/godot4/atmospheric_perspective.gdshader) | Blends each layer toward the sky colour of the same row: `amount` everywhere, plus up to `mist` toward the bottom of its art |
| [`../scripts/godot4/hazed_layer.gd`](../scripts/godot4/hazed_layer.gd) | Builds the one-pixel-wide sky colour column, finds where the art starts and ends, and fills in the uniforms |

The `strength` uniform is the global slider.

Note `material.duplicate()`: sharing one ShaderMaterial between layers makes
them all use the same numbers. Every layer needs its own.

## Setup

1. Put each layer in a `Parallax2D` node (Godot 4.3+) with its scroll speed
   as `scroll_scale`.
2. Add a `Sprite2D` child with the layer's texture; set texture filter to
   **Nearest** for pixel art.
3. Give every layer's texture the **same height as the sky** and place it at
   the same y, so the rows line up. Cropped or atlas-packed layers break the
   row lookup — use the pixel's screen row instead.
4. Give the Sprite2D a ShaderMaterial with the shader, attach
   `hazed_layer.gd`, drag the sky texture into `sky`, and fill in `amount`
   and `mist` from the table in SKILL.md.

Ground, player and anything the play area touches stay at amount 0.
