---
name: 2d-see-through-qa
description: Verify and test 2D see-through occlusion implementations (fade, dither, dithered fade, cutout, silhouette, outline). Use when writing headless unit tests, validating Bayer 4x4 pixel-drop parity, checking easing frame timings, verifying zero added colors, or adding a runtime debug mode cycler.
---

> **Nested sub-skill of [`see-through`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# 2D See-Through QA & Verification

Validate that a 2D see-through implementation matches exact geometric, timing, and pixel-level specifications.

## When to Use

- After implementing any 2D see-through mode in Godot, Unity, or a custom engine.
- When validating headless logic parity against rendered frames.
- When adding a runtime debug hotkey to preview and compare all 6 looks.

## Verification Steps

1. **Run Reference Math Tests**: Execute `tools/test_see_through_reference.py` (or `scripts/godot4/test_see_through_logic.gd` in Godot headless mode) to validate depth, cover grid thresholds (2/12 off, 3/12 on), linear easing (0.5 at frame 6, 1.0 at frame 12 at 60 fps), and disabled-mode identity.
2. **Validate Pixel-Drop Rules**: In headless runs without a GPU renderer, test the exact Bayer 4x4 formula as a pure function (`tools/bayer_dither_simulator.py`) or read back rendered framebuffers to confirm:
   - Dither: 0 pixels `< clear_radius`, 100% pixels `> clear_radius + soft`, 0 semi-transparent pixels.
   - Dithered Fade (`keep = 0.375` or `0.4`): exactly 6 of 16 pixels (Bayer `< 6`) kept inside `clear_radius`.
   - Cutout: hard step at `hole_radius`.
3. **Verify Palette Integrity**: Count unique colors in rendered frames vs baseline scene. Expected new colors: Dither = 0, Dithered Fade = 0, Cutout = 0, Silhouette = 1, Outline = 1.
4. **Verify Isolation & Ghost Cleanup**: Place two occluders side-by-side and confirm only the occupied occluder opens. Confirm Silhouette/Outline copies mirror flip/frame/animation and turn off clipping + visibility 12 frames after exit.
5. **Attach Runtime Debug Cycler**: If automated rendering tests are unavailable, attach a debug key cycler (e.g., `scripts/godot4/see_through_debug_cycler.gd`) to cycle Fade, Dither, Dithered Fade, Cutout, Light Silhouette, Dark Silhouette, Outline, and None live.
