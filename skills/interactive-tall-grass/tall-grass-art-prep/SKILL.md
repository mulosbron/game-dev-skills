---
name: tall-grass-art-prep
description: Prepares pixel-art tall grass tuft sprites for interactive wading systems—cutting 4 tufts from existing grass art or generating exact-size tufts via SpriteCook MCP, enforcing a solid lower base, and creating 1-step and 2-step ramp-darkened trample variants.
---

> **Nested sub-skill of [`interactive-tall-grass`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Tall Grass Art Preparation

Prepare pixel-art assets that work cleanly with y-sorting, row-shearing, and trample darkening.

## Asset Requirements (32 px Player Baseline)

- **4 base tuft sprites** (`tuft_0.png` .. `tuft_3.png`), each **16 × 18 px** (~half player height). Each tuft is also horizontally flipped in code, giving 8 visual variations—enough for an entire meadow.
- **Solid lower 10 rows**: Fill the lower 10 rows of every tuft solidly (no transparent holes between blades in the lower section) so nothing behind the tuft peeks through its base.
- **Origin at bottom-center**: Bottom row of the image is the tuft's ground contact line.
- **Two darker copies per tuft**:
  - `tuft_k_dark1.png`: one shade darker along the green palette ramp (used when `press > 0.3`).
  - `tuft_k_dark2.png`: two shades darker along the green palette ramp (used when `press > 0.6`).
- **Flat dark-green ground**: Paint the meadow floor underneath the tuft patch a single flat dark green matching the shadow tone, so gaps opened by leaning or trampled tufts read as depth.
- **Patch spacing**: Place tufts roughly **13 px apart** horizontally in rows **8 px apart** vertically.

## Cheapest-First Workflow

1. **Reuse existing art first**: Cut 4 tufts (`16 × 18 px` or scaled equivalent) from existing grass tileset art. Run `tools/tuft_palette_tool.py` to check/fill solid base rows and generate `dark1` and `dark2` variants.
2. **Generate with SpriteCook MCP (if available)**: Generate 4 `16 × 18 px` pixel-art tall grass tufts using the same style reference as the player/meadow, then recolor them to match the ground's green ramp.
3. **Always ask before splitting**: If the user's project currently uses a single large painted grass texture, confirm with the user before slicing it into individual tuft sprites.

## CLI Automation

Use `tools/tuft_palette_tool.py` to automate base-solidity checks and ramp darkening:

```bash
python3 tools/tuft_palette_tool.py \
  --input assets/tuft_0.png assets/tuft_1.png assets/tuft_2.png assets/tuft_3.png \
  --output-dir assets/processed \
  --solid-rows 10 \
  --fill-holes
```
