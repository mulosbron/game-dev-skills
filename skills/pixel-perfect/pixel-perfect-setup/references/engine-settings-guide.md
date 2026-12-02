# Engine Settings Guide

## Godot 4 (4.2+)

In **Project Settings**:

- `Display > Window > Size > Viewport Width` = base width (e.g., `384` or `320`)
- `Display > Window > Size > Viewport Height` = base height (e.g., `216` or `180`)
- `Display > Window > Stretch > Mode` = `viewport`
- `Display > Window > Stretch > Scale Mode` = `integer`
- `Rendering > Textures > Canvas Textures > Default Texture Filter` = `Nearest`
- `Rendering > 2D > Snap > Snap 2D Transforms to Pixel` = `true`
- `Rendering > 2D > Snap > Snap 2D Vertices to Pixel` = `true`

On **Import**:

- Sprites: `Compress > Mode` = `Lossless` (no mipmaps).
- Fonts: `Antialiasing` = `None`.

## Unity (Built-in & URP)

- **Every Sprite Texture Importer**:
  - `Filter Mode` = `Point (no filter)`
  - `Compression` = `None`
  - `Generate Mip Maps` = `false`
  - `Pixels Per Unit (PPU)` = identical value across all sprites and tiles (e.g., `16` or `32`)
- **Camera**:
  - Attach `Pixel Perfect Camera` (from 2D Pixel Perfect package or URP 2D).
  - Set `Assets Pixels Per Unit` to match your sprites.
  - Set `Reference Resolution` to your base resolution (e.g., `384 x 216`).
  - Enable `Upscale Render Texture` / `Crop Frame` (letterbox/pillarbox) for strict integer scaling.
- **Anti-Aliasing**:
  - Disable MSAA / Anti-Aliasing in `Project Settings > Quality` (Built-in) or in the active `URP Asset`.

## Custom Engine / HTML5 Canvas / Web

1. Render the entire game (world, sprites, particles, UI) to an off-screen framebuffer or canvas at `(base_w, base_h)`.
2. Compute `scale, bar_x, bar_y = integer_scale(window_w, window_h, base_w, base_h)`.
3. Clear the screen to solid black `#000000`.
4. Blit the off-screen target once to `(bar_x, bar_y)` at size `(base_w * scale, base_h * scale)` using nearest-neighbor sampling.
5. On HTML5 Canvas, set `ctx.imageSmoothingEnabled = false` on every resize and apply CSS `image-rendering: pixelated;`.
