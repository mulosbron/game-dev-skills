---
name: pixel-perfect-scene-audit
description: Audit a running Godot 4 or Unity 2D scene for pixel-perfect rendering violations including per-node texture filters, non-unit total sprite scale, non-90-degree rotations, fractional camera zoom, and antialiased fonts. Use when verifying a pixel-perfect setup or debugging blurry, lumpy, or mismatched sprites in an existing scene.
---

> **Nested sub-skill of [`pixel-perfect`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Pixel-Perfect Scene Audit

Walk a game scene tree and project settings to catch every node or setting that breaks pixel-perfect rendering rules, including overrides that global project settings do not fix.

## When to Use

- After configuring project settings, to verify no individual node breaks the rules.
- When debugging a single blurry sprite, a jittery camera, or mixels in a specific level.
- As a repeatable smoke check on a test scene or during CI/editor validation.

## Steps

### Godot 4

1. Copy `scripts/godot4/pixel_audit.gd` into your Godot project (for example `res://tools/pixel_audit.gd`).
2. From any script in the running game (such as your main scene's `_ready()`), run:

```gdscript
for line in PixelAudit.audit(get_tree().root):
    print(line)
```

3. Verify the auditor checks all project settings and all node rules:

- Project settings: Default Texture Filter is Nearest, Stretch Mode is `viewport`, Stretch Scale Mode is `integer`, Snap 2D Transforms to Pixel is on, Snap 2D Vertices to Pixel is on.
- Nodes: `CanvasItem` texture filter override is not Nearest/Parent; `Sprite2D`, `AnimatedSprite2D`, or `TileMapLayer` has `global_scale.abs()` != `(1, 1)` or rotation not in 90-degree steps; `Camera2D` has non-integer `zoom`; `Label` uses an antialiased font.

### Unity

1. Copy `scripts/unity/PixelPerfectAssetAudit.cs` and `scripts/unity/PixelPerfectSceneAudit.cs` into an `Assets/Editor/` folder in your Unity project.
2. Run `Tools > Pixel Perfect > Audit Project Sprites` to check Filter Mode Point, Compression None, Generate Mip Maps off, and consistent Pixels Per Unit.
3. Run `Tools > Pixel Perfect > Audit Active Scene` to flag non-unit lossyScale (ignoring `-1` flips), non-90-degree Z rotations, fractional camera zoom/PPU mismatches, and enabled anti-aliasing.

### Verification Test Scene

Validate your audit setup on a test scene containing:

- **Must pass**: 1 clean sprite, 1 flipped sprite (`scale.x = -1`), 1 sprite rotated 270 degrees, 1 camera at zoom 2, and 1 label with antialiasing off.
- **Must be flagged (6 offenders)**: 1 sprite at scale 2, 1 sprite under a parent at scale 1.5, 1 sprite rotated 30 degrees, 1 sprite with its own Linear filter, 1 camera at zoom 1.5, and 1 label with an antialiased font.

## Gotchas

- Local scale can be `(1, 1)` while total/global scale is fractional due to a parent node. Always audit `global_scale` (Godot) or `lossyScale` (Unity).
- Negative scale `-1` for horizontal or vertical sprite flipping is valid and must not be flagged.
