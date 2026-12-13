# External Tool Export Settings (Aseprite & Blender)

## Aseprite Settings

| Setting | Value | Notes |
|---|---|---|
| Export format | PNG | Never JPG |
| Color Mode | Sprite -> Color Mode -> `Indexed` | Locks palette during drawing |
| Export Sprite Sheet | Layout: `Horizontal` or `Rows` | Prefer CLI (`tools/shell/aseprite_export.sh`) |
| Extrude | Off | Godot TileSet `Use Texture Padding` handles this |
| Resize | `Nearest Neighbor` | Mandatory if resizing manually |

## Blender -> glTF 2.0 (.glb) Export Settings

| Section | Option | Value | Purpose |
|---|---|---|---|
| Format | glTF Binary | `.glb` | Single self-contained file |
| Data -> Mesh | UVs, Normals | Enabled | Required for textures and shading |
| Data -> Mesh | Tangents | Only if using normal maps | Usually disabled for pixel art |
| Data -> Material | Material Export | `Export` | Converts to Godot `StandardMaterial3D` |
| Data -> Material | Image Format | `PNG` (or `AUTO`) | Prevents JPG palette corruption |
| Data -> Vertex Colors | Vertex Colors | Enabled (if used) | Pair with `vertex_color_use_as_albedo` |
| Transform | +Y Up | Enabled | Matches Godot coordinate system |

## Blender UV Guidelines

- Start with **Smart UV Project**, then pack islands manually with 1-2 px spacing.
- Keep **texel density** uniform across all meshes (`meters/texel = mesh_size_m / tex_px`).
- Paint flat color blocks + outlines rather than soft gradients; pair with `Per-vertex` shading.
- Model at real-world meter scale (character ~1.8 units) so Godot `pixel_size = 1 / PPU` aligns directly.
