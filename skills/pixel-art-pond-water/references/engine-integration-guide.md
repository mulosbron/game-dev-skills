# Engine Integration Guide

The 6-layer tone-indexed pond water system works identically across CPU renderers, Godot 4, and Unity URP 2D. The golden rule in every engine: **compute discrete integer tone indices (`0..9`), round every pixel offset to integer texels, and map to the palette color once at the end.**

## 1. Godot 4 (`canvas_item` + `SubViewport`)

1. **Bake static maps** using `scripts/bake_pond_maps.py`:
   - `depth_row_rg.png`: `R = depth / 32.0`, `G = row / pond_height`, `B = lap_dist / 16.0`, `A = water_mask`.
   - `edge_flags_rgba.png`: `R = shallow`, `G = contact`, `B = near_solid`, `A = damp`.
   - `along_r.png`: normalized `along` angle.
   - Import all baked maps with `Filter = Nearest`, `Mipmaps = Off`, `Compress = Lossless`.
2. **Reflection SubViewport:**
   - Create a `SubViewport` (transparent background, same pixel size as the pond bounding box, nearest filter).
   - Draw every tree and bush behind the pond a second time inside the SubViewport, flipped vertically around its base Y and scaled to `scale.y = -0.55`.
   - Attach `shaders/godot4/tree_reflection.gdshader` to quantize each reflected sprite into 3 flat tone values encoded into the SubViewport red channel (e.g. `0.1`, `0.2`, `0.3` for tones `0, 1, 2`, `1.0` for empty).
   - If your Godot render pipeline cannot use `min()` blending on the SubViewport, sort or draw darker tones last.
3. **Pond Water Material:**
   - Attach `shaders/godot4/pond_water.gdshader` to the pond sprite/ColorRect.
   - Feed `depth_row_rg.png`, `edge_flags_rgba.png`, `along_r.png`, the reflection `ViewportTexture`, and the `ground` texture (for back-bank mirroring).
   - Use `row` (rows below the far shore) to control reflection horizontal wobble amplitude (`0` for `< 3`, `1` for `< 30`, `2` for `>= 30`), rounded to whole texels.
4. **Life Layer (Ripples, Glints, Leaves, Lily Pads):**
   - Render ripples, glints, leaves, and lily pads as small pixel-snapped sprites or GPU particles synced to the same `5.0 s` clock.
   - In a live game, randomize glint positions every loop so they never repeat on the same pixels.

## 2. Unity URP 2D (HLSL + `RenderTexture`)

1. **Bake static maps** with `Point (no filter)` and `Compression = None` (`Texture2D` import settings).
2. **Reflection RenderTexture:**
   - Render behind-pond trees/bushes flipped and squashed (`0.55`) into an `R8` or `RGBA32` `RenderTexture` with `FilterMode.Point`.
   - Use `BlendOp Min` so darker reflection tones automatically win where trees overlap.
3. **URP 2D Water Shader:**
   - Use `shaders/unity_urp_2d/PixelArtPondWater.hlsl` on the pond's `SpriteRenderer`.
   - Pass `_PondTime` (raw un-wrapped game time in seconds) so integer-cycle sines loop cleanly every `5.0 s`.

## 3. Custom CPU / Python / Retro Engines

- Run `scripts/pond_water_engine.py` directly at native low resolution (e.g. `320x180`).
- Precompute all masks once at level load via `PondWaterEngine.from_masks(...)`.
- Call `render_frame(t)` per frame; integer numpy indexing executes in a few milliseconds at pixel-art resolutions.
