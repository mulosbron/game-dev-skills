---
name: pixel-art-screen-transitions
description: Implement palette-safe, pixel-grid-aligned screen transitions (Fade, Stepped Fade, Bayer Dither, Pixelate, Iris, Diagonal Wipe, Diamonds, Shutters) with a shared 84-tick pause/scene-swap controller for Godot 4, Unity, and custom 2D pixel art engines. Activates when adding room/level/door transitions, fixing off-palette fades, or switching transition shaders in a pixel art game.
---
# Pixel Art Screen Transitions Skill

Use this skill whenever the user wants to add, audit, or customize room/scene transitions in a 2D pixel art game so the screen covers, swaps scenes under pure black, uncovers the new room, and holds player input frozen throughout.

## Mandatory Pre-Implementation Audit

**Before writing any code**, inspect the target project (or run `tools/project_auditor.py <project_dir>`):
1. **Engine & Version**: Identify Godot 4.x, Unity, or another engine.
2. **Current Scene Changing**: Locate every `change_scene_to_file`, `change_scene_to_packed`, `SceneManager.LoadScene`, or custom room-loader call.
3. **Scaling / `pixel_size`**:
   - Godot `stretch/mode = "viewport"` -> `pixel_size = 1.0`.
   - Godot `stretch/mode = "canvas_items"` -> `pixel_size = window_scale` (compute from integer/window scale, **not** `get_viewport().size`).
   - Unity / Custom -> screen pixels per logical game pixel.
4. **Player Input & Process Mode**: Confirm the player runs on default process mode (so pausing the scene tree freezes movement) and check whether the player belongs to a `player` group/tag (required for **Iris** centering).
5. **Ask Before Changing Scene Loading**: Route existing scene changes through the transition controller; **ask the user before altering how scenes actually load** (e.g., async loading, additive scenes, or custom room managers).
6. **Default Style**: If the user has not chosen a style, start with **Bayer dither** (`03_bayer_dither.gdshader`) and explicitly tell them where to switch styles.

## Shared 84-Tick Timing Contract (60 Hz)

All 8 styles share one timing controller. Every transition is strictly deterministic:

| Phase | Ticks | Duration (60 Hz) | `progress` | `reverse` | Behavior |
|-------|-------|------------------|------------|-----------|----------|
| Request | `t = 0` | 0.00 s | `0.0` | `false` | Pause game, aim Iris on old player, ignore duplicate requests |
| Cover | `t = 1..33` | 0.55 s | `t / 33.0` | `false` | Cover screen from 0 -> 1 |
| Hold Black | `t = 34..42` | 0.15 s | `1.0` | `false` | Full black; **swap scene on tick 34** |
| Uncover | `t = 43..75` | 0.55 s | `1.0 - (t - 42) / 33.0` | `true` | Re-aim Iris on new player at tick 43; uncover 1 -> 0 |
| Post-Wait | `t = 76..83` | 0.133 s | `0.0` (hidden) | `false` | Room visible, input still frozen |
| Unpause | `t = 84` | 0.15 s end | `0.0` (hidden) | `false` | Reset `t = -1`, hide cover, unpause; **player first moves on tick 85** |

Critical frame-order rule: the request's physics frame is tick `0`; stepping begins on the **next** physics frame (`tick 1`) even if the trigger ran before the transition controller's update on that frame.

## Architecture Rules

- **Full-screen cover above HUD**: Place the cover quad on a top layer (`CanvasLayer` layer `100` in Godot; top Screen Space Overlay Canvas / full-screen pass in Unity). Hide it completely (`visible = progress > 0.0`) at `progress == 0`.
- **Game-pixel coordinates**: Always snap coordinates with `g = floor(screen_pixel / pixel_size)` before computing dither blocks, pixelate cells, iris radius, wipe stairs, diamond tiles, or shutter bands.
- **Swappable style setting**: Keep the style as a configurable setting/enum so the developer can switch among all 8 styles without touching timing or scene-change code.
- **Palette discipline**:
  - Plain **Fade** blends every pixel toward black (751 off-palette colors on a 25-color room over 33 ticks).
  - **Stepped Fade** (4 steps) cuts that to 72 off-palette colors.
  - **Bayer Dither, Pixelate, Iris, Diagonal Wipe, Diamonds, and Shutters** emit **0 new colors** — only the original art's colors and pure black.

## Reference Files & Assets

- Mathematical formulas & 8x8 Bayer matrix: `references/timing-and-math-spec.md`
- Godot 4 integration guide & shaders: `references/godot-integration.md` and `scripts/godot/`
- Unity HLSL & other engines porting guide: `references/unity-and-engines-porting.md` and `scripts/unity/`
- Pitfalls & acceptance tests: `references/pitfalls-and-qa-checklist.md`
- Automated verification tool: `tools/verify_palette_safety.py`

## Verification Checklist (Required Before Finishing)

1. Player cannot move from the change request until 84 ticks later (first movement on tick 85).
2. The new scene loads and appears **only** while the screen is completely black (tick 34).
3. A second `change_scene()` request during an active transition returns `false` and does nothing.
4. For Bayer dither, pixelate, iris, diagonal wipe, diamonds, and shutters, every pixel on every frame is either an original game color or pure black (`#000000`).
5. At `progress == 0`, the cover is hidden and the screen is pixel-identical to having no transition; disabling transitions restores instant room switching.
6. The cover draws above all HUD/UI elements.

---

## Integrated Skillset (sub-skills, scripts & tools)


**Bundled resources:** `previews/` · `prompts/` · `references/` · `scripts/` · `tools/`

Original skillset overview: [`SKILLSET-README.md`](SKILLSET-README.md). Read the matching sub-skill before running its tools; tool CLIs are relative to this skill folder.
