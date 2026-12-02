# Pitfalls & Verification Reference

## Common Pitfalls

1. **Compressed or smoothed textures**: Lossy compression (VRAM/DXT/ETC/ASTC) or linear filtering shifts RGB values by 1+ steps, causing pixels to miss Row 0. Import source art, index texture, and LUT PNG as **lossless**, **nearest/point filtered**, and **without mipmaps**.
2. **sRGB-to-linear conversion (e.g., Godot HDR 2D)**: If the engine converts the index texture or LUT from sRGB to linear, `index.r * 255.0` maps to the wrong column. Keep raw data / linear sampling, and keep **Godot HDR 2D disabled**.
3. **Duplicate daytime colors**: Two elements sharing the exact same RGB in Row 0 share one column and transform identically. Offset one by 1 step in any RGB channel.
4. **Anti-aliased edges**: Soft/AA edges introduce intermediate colors absent from Row 0, which snap to the nearest palette entry and create jagged fringes. Keep pixel art hard-edged.
5. **Gray mud halfway through a blend**: Linearly mixing complementary colors (such as orange Dusk and navy Night) passes through desaturated gray at `t = 1.5`. Insert an intermediate **Blue Hour** row.
6. **More than 256 colors**: One 8-bit channel holds 256 columns (`0..255`). Either reduce/quantize the palette to `<= 256` colors, or encode 16-bit column indices across `R` (low byte) and `G` (high byte).
7. **Stray noise matching night-only colors**: A star color 1–4 steps off the sky will also trigger on accidental noise pixels of that exact RGB. Keep source art clean.
8. **Big sprite sheets / many instances**: Rebuilding the index pixel-by-pixel per node on load wastes CPU/memory. Build once per source texture (shared cache) or pre-bake offline with `tools/build_index.py`, and drive `time_of_day` via a single global shader uniform.
9. **Screen-wide color-grading LUT confusion**: A screen-space 3D LUT cannot separate a star from the identical sky color or turn dark windows warm. Use it only as an optional subtle mood tint on top.
10. **Accidental UI tinting**: Do not attach the LUT material to UI/HUD layers unless explicitly requested.

## 6-Point Acceptance Verification Matrix

| # | Check | Expected Result |
|---|---|---|
| 1 | `time_of_day = 0.0` | Output matches source day art pixel-for-pixel; `misses == 0`. |
| 2 | 3-step shifted test pixel + transparent pixel | Shifted pixel counts as `1` miss and snaps to original column; `alpha == 0` stays `alpha == 0`. |
| 3 | Wrap-around & interpolation | `t = rows` equals Row 0; `t = 2.5` is halfway Row 2↔3; `t = 7.5` (for 5 rows) equals `2.5`; `t = -0.5` is halfway Row 4↔0. |
| 4 | Palette integrity | Distinct opaque colors in any frame `<= width(Row 0)`. |
| 5 | Vertex modulate `(0.5, 0.5, 0.5)` | Output RGB is half the LUT color (within ±1/255 rounding). |
| 6 | Clean bypass | Drawing original texture without shader restores the original look completely. |
