# Godot 4.x Pixel-Art Pre-Release Checklist

- [ ] Single palette file exists; all assets use it exclusively
- [ ] Single PPU value chosen and enforced everywhere
- [ ] `default_texture_filter = Nearest`
- [ ] Stretch configured: `canvas_items` + `keep` + `integer`
- [ ] `snap_2d_transforms_to_pixel = On`
- [ ] `msaa_3d` and `screen_space_aa` disabled
- [ ] All texture imports: `Lossless`, `Mipmaps Off`, `Detect 3D Off` (3D), `Fix Alpha Border On`
- [ ] `assets/raw/.gdignore` exists
- [ ] 2D: Camera2D zoom is integer; sprites are never scaled up with node `scale`
- [ ] TileSet: `Use Texture Padding` enabled; `Y Sort Origin` set on tall tiles
- [ ] 3D: Material filter is `Nearest`, metallic/roughness/specular zeroed (`0.0 / 1.0 / 0.0`), Shading Mode decided
- [ ] glTF: `Extract Materials` completed and `set_nearest_materials.gd` executed
- [ ] FPS: Sprite3D `Billboard = Enabled`, `Alpha Cut = Discard`; HUD weapon uses integer scale
- [ ] Low-res FPS (if used): `SubViewportContainer` has `Stretch = On`, integer `Stretch Shrink`, `Texture Filter = Nearest`
- [ ] Top-Down: Full Y-sort chain (world -> layer -> foot pivot) verified
- [ ] Batch Python script and Aseprite CLI commands committed in version control
- [ ] Retro shader `vertex_snap_res` matches render vertical resolution
