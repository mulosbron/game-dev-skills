# Godot 4.x Pixel Texture Troubleshooting (18 Common Issues)

| # | Symptom | Likely Cause | Fix |
|---|---|---|---|
| 1 | Sprites are blurry | Project default filter is `Linear` | Set `rendering/textures/canvas_textures/default_texture_filter = Nearest` |
| 2 | One node is blurry, others sharp | Node-level filter override | Set Node -> `Texture Filter = Nearest` |
| 3 | 3D model texture is blurry | Material filter defaults to `Linear With Mipmaps` | Set `StandardMaterial3D -> Texture Filter = Nearest` |
| 4 | Colors shifted with blocky artifacts | `VRAM Compressed` import mode | Set `Compress > Mode = Lossless` and Reimport |
| 5 | 3D texture suddenly degraded | `Detect 3D` auto-switched import to VRAM + mipmaps | Set `Detect 3D = Off`, restore Lossless + Mipmaps Off, Reimport |
| 6 | Thin seams/lines between TileMap tiles | Filtering + edge sampling (bleeding) | Enable TileSet `Use Texture Padding = On`; set atlas `Separation >= 1` |
| 7 | Semi-transparent halo on sprite edges | Anti-aliased alpha in source | Run `godot_pixel_pipeline.py --alpha 128` to snap alpha to 0/255 |
| 8 | Distant 3D objects shimmer | No mipmaps + Nearest | Exception: enable `Mipmaps > Generate = On` + `Nearest With Mipmaps` |
| 9 | Sprite3D objects sort incorrectly / clip | `Alpha Cut = Disabled` (blends, no depth write) | Set `Alpha Cut = Discard` (threshold `0.5`) |
| 10 | Character snaps behind obstacle suddenly | Pivot not at feet or wrong tile `Y Sort Origin` | Set `Centered = Off`, `Offset = (-w/2, -h)`; adjust tile `Y Sort Origin` |
| 11 | Pixels shimmer during camera movement | Sub-pixel position or fractional zoom/shrink | Enable `snap_2d_transforms_to_pixel = On`; use integer zoom & `stretch_shrink` |
| 12 | Uneven pixel sizes after window resize | Fractional scaling | Set `scale_mode = integer` (4.2+); in 4.0-4.1 open fixed integer window |
| 13 | PSX shader geometry vanishes/explodes | Snapping vertices behind camera (`clip.w <= 0`) | Keep the `if (clip.w > 0.0001)` guard in `psx_retro.gdshader` |
| 14 | Custom shader colors look washed out | Missing `source_color` hint | Add `: source_color` to albedo/texture uniform |
| 15 | HUD weapon sprite has uneven pixels | Fractional `scale` on Sprite2D | Use an integer `Vector2(k, k)` scale |
| 16 | UI text is pixelated and unreadable | `viewport` stretch downscales UI text | Switch to `canvas_items` or increase Theme font size |
| 17 | Cannot permanently edit glTF materials | Materials are embedded in `.glb` scene | Import -> Advanced -> Actions -> **Extract Materials** |
| 18 | Source files in `raw/` get imported | Folder not ignored by Godot | Add an empty `.gdignore` file inside `assets/raw/` |
