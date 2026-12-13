---
name: tall-grass-engine-adapter
description: Adapts the interactive tall grass system (y-sorting, spring lean, trample, rustle, wading cut) to Godot 4.6, Unity 2D, or custom 2D game engines.
---

> **Nested sub-skill of [`interactive-tall-grass`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Tall Grass Engine Adapter

Map the interactive tall grass architecture cleanly onto the user's game engine.

## Godot 4.6 (Tested Reference)

Use `scripts/godot4/tall_grass.gd`, `scripts/godot4/wading.gd`, and `scripts/godot4/tall_grass_patch_setup.gd`.

- **Hierarchy**: Put all tuft `Sprite2D` nodes and the player `Sprite2D` as children of a single `Node2D` with `y_sort_enabled = true`.
- **Tie-breaker**: Add the player `Sprite2D` **last** so on a y-tie at `fy - sort_offset`, the player draws in front of tufts behind him while tufts 1 px lower draw in front of him.
- **Player positioning**:
  ```gdscript
  player.position = Vector2(fx, fy - grass.sort_offset)
  player.offset = Vector2(-n / 2, -n + grass.sort_offset)
  ```
- **Performance**: Cache each tuft's `"w,h,hash"` signature and recreate `ImageTexture.create_from_image(img)` only when the visual look changes.
- **Rustle particles**: Connect `grass.touched` signal to a `CPUParticles2D` burst positioned at `Vector2(tuft.x, tuft.y - 8)`.

## Unity 2D

Use `scripts/unity/TallGrassController.cs` and optionally `scripts/unity/TallGrassShear.shader`.

- **Y-Sort**: Set Camera **Transparency Sort Mode** to `Custom Axis` with axis `(0, 1, 0)` (or Project Settings → Graphics).
- **Sprite pivots**: Set every tuft and player sprite pivot to **Bottom-Center** (`(0.5, 0.0)`) and set every `SpriteRenderer.spriteSortPoint` to `SpriteSortPoint.Pivot`.
- **Player sort offset**: Place the player's sorting transform `1 px` (`1.0 / pixelsPerUnit`) above feet, and offset the rendered sprite child down by `1 px` so visual feet stay aligned while sorting 1 px higher.
- **Tuft deformation**: Either update a `Texture2D` (`FilterMode.Point`) on the CPU only for tufts whose state changed, or pass `_LeanPx`, `_Squash`, and `_TexSize` to `TallGrassShear.shader` for GPU integer-snapped row shifts.
- **Wading cut**: Run `WadingUtility.ApplyWadingCut()` per physics tick on the current readable player frame `Texture2D` (or write to a reusable `Color32[]` buffer to avoid GC allocations).

## Custom / Web (TypeScript, Phaser, PixiJS, SDL, Love2D)

Use `scripts/generic/tall_grass_core.ts` as the simulation core.

- Sort all tufts and the player every frame by base `y` (player using `feet.y - sort_offset`, winning ties).
- Render tufts with integer pixel offsets and `imageSmoothingEnabled = false` (nearest-neighbor).
- Run the wading cut on an offscreen `n × n` `ImageData` buffer for the player sprite before blitting to the main canvas.
