# Engine Integration Notes

## Godot 4 (Tested on Godot 4.6 — Compatibility & Forward+)

- **Import settings** for `palette_lut.png` and source art:
  - `Compress -> Mode`: **Lossless**
  - `Mipmaps -> Generate`: **Off**
  - `Process -> HDR as sRGB`: **Off**
- **Project Settings**:
  - `rendering/viewport/hdr_2d`: **false** (enabling HDR 2D converts index/LUT from sRGB and breaks column lookup).
  - `rendering/textures/canvas_textures/default_texture_filter`: **Nearest**.
- **Global Clock Uniform**:
  - Register `time_of_day` (type `float`, default `0.0`) under `Project Settings -> Globals -> Shader Globals`.
  - Use `scripts/godot4/palette_time_global.gdshader` and update via `RenderingServer.global_shader_parameter_set("time_of_day", value)`.
- **Exact texel fetch**: `texelFetch(lut, ivec2(column, row), 0).rgb`.

For a single `Sprite2D`, attach `scripts/godot4/palette_time.gd`, assign `palette_lut`, and set `time_of_day` to update the palette. `disable_palette()` restores the source texture and material.

For a shared clock, attach `scripts/godot4/palette_time_manager.gd` to a `Node` and assign the same LUT. Add regular `Sprite2D` nodes to the `day_night_palette` group before the manager starts, or call `apply_to(sprite)` for sprites added later. The manager keeps a single indexed texture per source texture and shares one shader material. Set `autoplay` to false and use `set_time_of_day(value)` if an existing game clock controls the cycle. To remove the palette from an individual sprite, call `restore(sprite)`.

## Unity (Built-in 2D & URP 2D)

- **Texture Import Settings** for source art and `palette_lut.png`:
  - `Read/Write Enabled`: **On** (required to build index texture at load; or pre-bake offline).
  - `Filter Mode`: **Point (no filter)**.
  - `Compression`: **None**.
  - `Generate Mip Maps`: **Off**.
  - `sRGB (Color Texture)`: **Off** for index texture (raw column indices); keep consistent with shader sampling for LUT.
- **Exact texel fetch in HLSL**:
  - Use `_LutTex.Load(int3(column, rowFromTopOrBottom, 0))` (note Unity's bottom-up `v` origin: row 0 at top of PNG corresponds to `y = rows - 1 - rowIndex` in `Load`!).
  - Multiply by `IN.color` to preserve `SpriteRenderer.color` flashes and fades.
- **Global Clock**: `Shader.SetGlobalFloat("_TimeOfDay", value)`.

## WebGL2 / GLSL ES 3.00 (Custom, PixiJS, Phaser, Three.js)

- **Texture upload**:
  - `gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE)`
  - `gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false)`
  - `gl.TEXTURE_MIN_FILTER = gl.NEAREST`, `gl.TEXTURE_MAG_FILTER = gl.NEAREST`
  - `gl.TEXTURE_WRAP_S = gl.CLAMP_TO_EDGE`, `gl.TEXTURE_WRAP_T = gl.CLAMP_TO_EDGE`
  - Do **not** call `gl.generateMipmap`.
- **Exact texel fetch**: `texelFetch(u_lut, ivec2(column, row), 0).rgb`.
