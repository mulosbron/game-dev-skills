# Godot 4: pixel-perfect project settings

## As lines in project.godot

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

## Editor locations

- Display > Window > Size: Viewport Width / Height = base resolution
- Display > Window > Stretch: Mode `viewport`, Scale Mode `integer` (Godot 4.2+)
- Rendering > Textures > Canvas Textures > Default Texture Filter: `Nearest`
- Rendering > 2D > Snap: Snap 2D Transforms to Pixel ON, Snap 2D Vertices to Pixel ON

The window override only makes the game start at 5x on desktop; it is not required.

## Import settings

- Sprites: Compress Mode **Lossless** (or VRAM uncompressed), mipmaps off.
- Fonts: Antialiasing **None**.

With these settings the engine performs integer scaling automatically. Settings do
not catch a sprite someone scaled in the scene - run `scripts/pixel_audit.gd` for that.

## Audit

```
for line in PixelAudit.audit(get_tree().root): print(line)
```

Tested in Godot 4.6. On a scene with one clean sprite and one offender per rule it
lists exactly the six offenders (sprite at scale 2, sprite under a parent at scale 1.5,
one rotated 30 degrees, one with its own Linear filter, a camera at zoom 1.5, a label
with the default antialiased font). A flipped sprite, a 270-degree rotation, a zoom-2
camera and an unantialiased label pass. On Godot defaults it additionally lists all
five project settings.
