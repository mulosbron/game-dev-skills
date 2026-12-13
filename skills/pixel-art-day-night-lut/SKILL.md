---
name: pixel-art-day-night-lut
description: Add a palette-based day and night cycle using a 2D color lookup table (LUT) and index-texture shader to a 2D pixel art game (Godot 4, Unity, WebGL2, or custom engines), replacing murky dark screen overlays with per-color time-of-day palettes.
---
# Pixel Art Day & Night Cycle with a Color Lookup Table (LUT)

Replace a flat dark screen overlay (which washes every color toward muddy gray and darkens windows/lamps) with a per-palette **Color Lookup Table (LUT)** driven by a single `time_of_day` clock.

## Phase 1: Mandatory Pre-Flight Project Audit

Before writing any code or touching any art file, inspect the user's project and report what you find:

1. **Engine & language**: Identify the engine/framework (Godot 4, Unity, GameMaker, Love2D, WebGL2/Phaser/Pixi, custom) and scripting/shader language.
2. **Rendering pipeline**: Check how the world is drawn (`Sprite2D`, `AnimatedSprite2D`, `TileMapLayer`, `SpriteRenderer`, `CanvasLayer`, draw layers/sorting layers).
3. **Existing night system**: Locate how night is currently implemented (e.g., `CanvasModulate`, dark `ColorRect`, post-processing overlay) so you replace or integrate cleanly instead of adding a second conflicting system.
4. **Game clock**: Check whether a time/day-cycle manager or clock signal already exists.
5. **Art color audit**: Count distinct opaque RGB colors across all world textures (use `tools/audit_art.py` if available).

### Stop & Ask Before Proceeding When:
- Total distinct colors exceed **256** (one 8-bit red channel holds at most 256 columns; ask whether to quantize/reduce the palette or use a 2-channel index encoding).
- Night-only elements (stars, moon, lit windows, lamps) share exact daytime RGB values with surrounding sky/walls and need a 1–4 step RGB offset in the source art. **Never modify art files without explicit approval.**
- Hand-picked night/dusk/dawn colors are needed for **sky, windows, lamps, stars, moon, or water**—propose the OKLab-derived rows and ask before finalizing artistic color choices.
- Confirm **which layers should be affected** (UI / HUD layers should normally be excluded).
- Confirm **day length / pacing** (for testing, ~6 seconds per row is a good default; note that `time_of_day` can also hold on a row such as `3.0` for extended night).

## Phase 2: Architecture & Data Flow

1. **Keep source art in day colors**: Artists keep editing normal lossless PNGs. Never bake night colors into source sprites.
2. **LUT image (`palette_lut.png`)**:
   - Width = number of distinct palette colors (up to 256 for 1-channel index).
   - Height = number of time-of-day rows (e.g., 5 rows: `0=Day`, `1=Dusk`, `2=Blue Hour`, `3=Night`, `4=Dawn`).
   - Row 0 contains every distinct opaque RGB color from the day art in a fixed deterministic order.
   - Insert an intermediate row (such as **Blue Hour** between orange Dusk and navy Night) to prevent far-apart colors from blending through muddy gray.
3. **Index texture (built once per source texture)**:
   - Same dimensions as the source art; shared by every node/instance using that texture (cache by source texture or pre-bake for large atlases).
   - Transparent pixels (`alpha == 0`) remain transparent.
   - Each opaque pixel looks up its exact RGB in Row 0 and stores the column index `0..255` in the **red channel**, preserving original **alpha**.
   - Any pixel missing from Row 0 ("miss") snaps to the nearest Row 0 color by squared Euclidean RGB distance; count misses and log a single warning if `misses > 0`.
4. **Shader**:
   - Reads `column = round(index.r * 255.0)`.
   - Wraps `t = mod(time_of_day, float(rows))`, `a = floor(t)`, `b = (a + 1) % rows`.
   - Fetches exact unfiltered texels from `(column, a)` and `(column, b)` using `texelFetch` (Godot/GLSL/WebGL2) or `Load`/point texel-center sampling (Unity HLSL).
   - Blends `mix(from, to, t - a)` and multiplies `(color.rgb, index.a) * vertex_color` so sprite modulation, hit flashes, and fades keep working.
5. **Single clock source**:
   - Drive `time_of_day` from one place (e.g., Godot `global uniform float time_of_day`, Unity `Shader.SetGlobalFloat("_TimeOfDay", t)`).

## Phase 3: Generating & Tuning the LUT Rows

Use the reference OKLab formulas (see `references/oklab-color-math.md`) as a starting point for plain ground/environment colors, then hand-tune sky, clouds, water, glass, lamps, stars, and moon:

- **Night (tested formula in OKLab)**:
  - `L' = 0.13 + 0.47 * L`
  - `a' = 0.50 * a - 0.018`
  - `b' = 0.45 * b - 0.08`
- **Dusk, Blue Hour, Dawn**: Propose gentler OKLab transforms (see `tools/lut_core.py` presets) and show a visual preview strip to the user before locking values.
- **Water**: Mix the ground-transformed color toward the current row's sky color so ponds/rivers reflect the time-of-day sky.
- **Night-only elements**: Stars and moon sit in the day art 1–4 RGB steps away from their sky band (invisible by day, dedicated column in Row 0, bright white/pale blue in Night row). Window glass sits near-black by day and warm yellow `(255, 204, 96)` at night.

## Phase 4: Critical Import & Rendering Rules

Check `references/pitfalls-and-verification.md` and `references/engine-integration-notes.md` before running:

- **Lossless, nearest filtering, no mipmaps** on source art, index texture, and LUT PNG.
- **Raw data (no sRGB → linear conversion)** on index and LUT textures. In Godot 4, keep **HDR 2D off** (`rendering/viewport/hdr_2d = false`) or the column lookup breaks.
- **Hard-edged pixel art**: Anti-aliased edges create extra colors that miss Row 0 and snap unevenly.
- **No screen-wide color-grading LUT replacement**: Screen-wide 3D LUTs cannot separate a star from the matching sky color; use them only as an optional subtle mood tint on top.
- **Exclude UI** unless explicitly requested.

## Phase 5: Acceptance Verification Checklist

Verify all 6 invariants before finishing (or run `tools/verify_lut.py`):

1. `time_of_day == 0.0` reproduces the original day art bit-for-bit, with `misses == 0`.
2. A test pixel shifted 3 RGB steps from a palette color registers `1` miss and resolves to that color's column; `alpha == 0` stays clear.
3. `time_of_day == rows` wraps back to Row 0; `2.5` is halfway between Row 2 and Row 3; negative values (e.g. `-0.5`) wrap cleanly between the last row and Row 0.
4. No rendered frame ever displays more distinct colors than Row 0 contains.
5. With sprite `modulate = (0.5, 0.5, 0.5)`, output RGB equals half the LUT color (within 1/255).
6. Disabling the system (drawing the original texture without the shader) cleanly restores the original look.

## Bundled Scripts & Tools

- `tools/audit_art.py` — Audit distinct colors, >256 warnings, and near-duplicate/AA noise.
- `tools/build_lut.py` — Extract Row 0 and generate a 5-row OKLab LUT PNG + preview strip.
- `tools/build_index.py` — Pre-bake index textures and miss heatmaps.
- `tools/preview_cycle.py` — CPU reference shader previewer (frames, contact sheet, GIF, dark-overlay comparison).
- `tools/verify_lut.py` — Automated 6-point verification suite.
- `scripts/godot4/`, `scripts/unity/`, `scripts/webgl2/` — Engine-ready shaders and controllers.

Source technique & tested Godot 4.6 reference: https://www.spritecook.ai/blog/pixel-art-day-night-cycle-color-lookup-table

---

## Integrated Skillset (sub-skills, scripts & tools)


| Sub-skill | Use it for |
|---|---|
| [`pixel-art-lut-palette-designer`](pixel-art-lut-palette-designer/SKILL.md) | Design, audit, and tune 2D pixel art color lookup tables (LUTs) for day-night cycles using OKLab transforms, hand-picked emissives/sky/water overrides, and night-only 1-4 step color separation. |

**Bundled resources:** `examples/` · `references/` · `scripts/` · `tests/` · `tools/`

Original skillset overview: [`SKILLSET-README.md`](SKILLSET-README.md). Read the matching sub-skill before running its tools; tool CLIs are relative to this skill folder.
