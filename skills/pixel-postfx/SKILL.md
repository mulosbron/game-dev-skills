---
name: pixel-postfx
description: "Full-screen cinematic post-processing for pixel-art games: color grading with LUTs, bloom, vignette, film grain, and mood presets (twilight, gothic night, dawn). Use to lift the lighting and atmosphere of a 2D or HD-2D scene without repainting assets."
---

# Pixel-art post-processing

Grade the whole frame to set mood; keep the art unchanged. Toggle before/after on the same frame while tuning.

## Order

1. Render the scene at native pixel resolution.
2. Color grade: LUT, or lift/gamma/gain with temperature and saturation.
3. Bloom from bright sources only (fire, lamps, magic), with a high threshold.
4. Vignette, weak.
5. Film grain, very weak, at art-pixel size.
6. Draw the HUD after all of it.

## Starting presets

| Mood | Grade | Effects |
|---|---|---|
| Twilight (golden hour) | warm highlights, violet shadows | soft bloom |
| Gothic night | cool, desaturated, crushed shadows | strong vignette, bloom on flames only |
| Dawn | lifted blacks, pastel highlights | light bloom, little vignette |

## Pixel-art cautions

- Sample with nearest filtering; upscale by integers.
- Blur only the bloom buffer, never the base image.
- A heavy grade can merge palette ramps: check silhouettes and readability, and offer an off switch.

## Where to implement

- Godot: `WorldEnvironment` (glow, color correction) plus a `CanvasLayer` shader; see `../pixel-art-day-night-lut/SKILL.md`.
- Web: PixiJS filters or a Three.js post pass.
- RPG Maker MZ: a PixiJS filter plugin.
- Scanlines and CRT curvature are a separate effect: `../crt-shader/SKILL.md`.
