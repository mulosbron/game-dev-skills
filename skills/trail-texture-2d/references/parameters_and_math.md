# Parameters, Math & Engine Reference

Baseline: **30 fps**, player height **33 px**, walking right **1 px/frame** (mirror X offsets when walking left). All levels are 8-bit (`0..255`). Frame 0 is the paint frame.

## 1. Canvas & Brush
- **Size:** `160 x 104 px` (origin at `feet.x - 120, 0`).
- **Fade:** `3` levels/frame (`3.0 / 255.0`). White (`255`) reaches `0` at frame `85` (`2.83 s`).
- **Gaussian Dot:**
  `value = min(1.0, peak * exp(-(dx / sx)^2 - (dy / sy)^2))`
- **Body Dab (every frame):** offset `(+1, +3)`, `sx = 4.5`, `sy = 4.2`, `peak = 0.30` (level `76`).
- **Boot Dot (contact frames 2 and 5 in 8-frame 12 fps walk):**
  - Near boot: offset `(+3, 0)`, `sx = 2.7`, `sy = 1.8`, `peak = 1.3`.
  - Far boot: offset `(+3, -1)`, `sx = 2.7`, `sy = 1.8`, `peak = 1.3`.

## 2. Snow Dents
- **Thresholds:** Shallow = `90` (lasts until frame 55 / `1.83 s`), Deep = `166` (lasts until frame 29 / `0.97 s`).
- **Safe Comparison:** `canvas(q) * 255.0 > float(level) - 0.5 && is_snow(q)`
- **Reference Palette (Snow Base `#dff1ff`):**
  - Inside: `#bad0f4`
  - Deep inside & Left wall: `#92ace0`
  - Top wall: `#647cba`
  - Bottom lip: `#fafdff`

## 3. Tall Grass
- **Sample Window:** Max value over `11 px` wide x `8 rows` (`base_y - 6` to `base_y + 1`).
- **Press Curve:** `press = smoothstep((value - 0.02) / 0.15)` (standing `<= 5/255`, flat `>= 44/255`).
- **Visuals at Full Press:** `55%` height, 1 shade darker above `press > 0.5`, rows shifted up to `5 px` forward.
- **Lean Target:** `clamp(slope * 140.0, -7.0, 7.0)` where `slope = (blur(x+2) - blur(x-2)) / 4.0` on a `3 rows x 7 cols` box-blurred canvas.
- **Spring Recovery:** Drops in `0.08 s`; returns via damped harmonic oscillator (`f = 1.6 Hz`, `zeta = 0.28`, overshoot to `-0.18`).

## 4. Shallow Water & Wading
- **Source:** `new_paint = write - faded`, gated at `>= 64/255`. Apply `h -= source`.
- **Wave Sim (2 substeps/frame):**
  ```text
  v += 0.30 * laplacian_x(h) + 0.12 * laplacian_y(h)
  v *= 0.982 * soak
  h  = (h + 0.5 * v) * soak
  ```
  Then blend `5%` of a `3 x 3` box blur into `h`.
- **Shore Soak:** `0.92` at shore pixel, linearly rising to `1.0` at `4 px` into water.
- **Crest / Trough Rendering:**
  - Crest: `h > 0.035` and local max across X or Y.
  - Trough: `h < -0.035` and local min across X or Y (1 shade darker).
  - Discard connected components `< 3 px`.
- **Wading:** Sink up to `4 px`; below waterline draw 1 shade darker in water palette + 2 light foam pixels on each side.

## 5. Snow on Boots (Optional)
- Leaving snow triggers 5 drops on bare ground (never tall grass): sizes `[3, 3, 2, 2, 1]`.
- Each clump shrinks by 1 size every `3.2 / (size + 1)` seconds.

## 6. Engine Notes
- **Godot 4:** Two `SubViewport` nodes (`RGBA8`, read `.r`, `use_hdr_2d = false`) with full-size `ColorRect`s. Toggle `render_target_update_mode = UPDATE_ONCE`. Do NOT use `: source_color` on color uniforms if matching raw sRGB hex values directly.
- **Unity:** Two `RenderTexture`s (`R8` or `ARGB32`, `FilterMode.Point`, `TextureWrapMode.Clamp`) swapped via `Graphics.Blit`.
- **CPU Fallback:** Two `byte[]` arrays for small canvases (`160 x 104` is only `16.6 KB` per buffer).
