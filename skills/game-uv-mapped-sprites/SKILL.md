---
name: game-uv-mapped-sprites
description: Bake UV lookup textures from 2D sprite animations and reuse the animation with repainted skins in Godot or Unity.
---

# UV-Mapped Sprites

Use this skill when several skins need to share a pixel-art animation. Frame zero defines the skin coordinates. The lookup texture stores those coordinates and flags for outlines and the optional margin.

## Workflow

1. Prepare an RGBA sprite sheet with uniform frame dimensions of at most 256 × 256 pixels. Keep frame zero as the reference pose.
2. Run the bundled baker from this skill directory. It requires Python, NumPy, SciPy, and Pillow.

   ```sh
   python scripts/uv_bake.py bake walk.png --frame-width 44 --frame-height 44 --out-sheet lookup.png --checker-out checker.png --meta-out lookup.json
   python scripts/uv_bake.py verify walk.png lookup.png --frame-width 44 --frame-height 44
   ```

3. Use `fit-skin` to align a repaint to frame zero and `apply` to render a CPU preview before engine integration. Use the actual frame dimensions in each command.
4. Import the lookup texture with nearest filtering, lossless storage, and sRGB conversion and mipmaps disabled. Check the checker preview and compare the engine output with the CPU render.

Read [algorithm and tuning](references/algorithm-and-tuning.md) for channel packing and quality checks, and [engine integration](references/engine-integration-and-pitfalls.md) for importer settings. Shader examples are available for [Godot](assets/uv_lookup_godot.txt) and [Unity](assets/uv_lookup_unity.txt).
