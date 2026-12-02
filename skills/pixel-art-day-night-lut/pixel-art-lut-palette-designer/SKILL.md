---
name: pixel-art-lut-palette-designer
description: Design, audit, and tune 2D pixel art color lookup tables (LUTs) for day-night cycles using OKLab transforms, hand-picked emissives/sky/water overrides, and night-only 1-4 step color separation.
---

> **Nested sub-skill of [`pixel-art-day-night-lut`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Pixel Art LUT Palette Designer

Use this skill when extracting Row 0 from pixel art, diagnosing palette bloat (>256 colors or anti-aliased edges), separating night-only elements (stars, moon, lit windows, lamps), or tuning Dusk / Blue Hour / Night / Dawn rows.

## Workflow

1. **Audit source art** using `tools/audit_art.py`:
   - Confirm distinct opaque color count is `<= 256` (red channel capacity).
   - If `> 256` colors (common in AI-generated or smoothly shaded art), ask the user before quantizing the art to a clean pixel-art palette (e.g., 32–96 colors).
   - Check near-duplicate color pairs (1–4 RGB steps apart): verify which are intentional night-only elements (stars, moon, window glass) vs. accidental anti-aliasing or compression noise.

2. **Separate daytime-identical roles**:
   - Two colors that are identical in Row 0 share one column and always transform together.
   - To make stars/moon appear only at night, place them in the day art **1 to 4 RGB steps** off their surrounding sky band so they stay visually invisible by day while occupying their own LUT columns.
   - Keep window glass near-black by day (distinct from dark stone/wood outlines) and assign warm emissive values such as `(255, 204, 96)` in the Night row.

3. **Generate baseline rows with OKLab** (`tools/build_lut.py`):
   - Apply the tested Night OKLab formula to plain ground/environment colors:
     `L' = 0.13 + 0.47 * L`, `a' = 0.50 * a - 0.018`, `b' = 0.45 * b - 0.08`.
   - Use gentler OKLab curves for Dusk (warm amber shift), Blue Hour (cool indigo bridge), and Dawn (soft rose/gold lift).
   - Always include an intermediate **Blue Hour** row between orange Dusk and navy Night so opposite hues do not blend through muddy gray.

4. **Apply hand-picked overrides**:
   - Create an overrides JSON mapping exact day RGB hex values (e.g. `"#282830"`) to per-row colors (`dusk`, `blue_hour`, `night`, `dawn`) for sky bands, clouds, stars, moon, window glass, and lamps.
   - For water colors, blend the ground-transformed color toward the current row's sky color so ponds and rivers track the sky.

5. **Visual check & hand repaint**:
   - Export a scaled preview strip (`--preview`) and a cycle contact sheet (`tools/preview_cycle.py --compare-overlay`) to verify average brightness, chroma retention (OKLab chroma stays vibrant instead of collapsing like a gray overlay), and smooth mid-row transitions (`0.5`, `1.5`, `2.5`, `3.5`, `4.5`).
   - Any color that looks off can be repainted directly in `palette_lut.png` with any lossless pixel editor.
