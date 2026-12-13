# Godot 4 Integration Guide

Tested in Godot 4.6.1 (headless, Forward+, and Compatibility renderers).

## Scene Tree Setup

1. Use the bundled `scripts/godot/transition.tscn` or create a scene with:
   - Root: `CanvasLayer` (`layer = 100`, `process_mode = Node.PROCESS_MODE_ALWAYS`)
   - Child: `ColorRect` named `Cover` (`anchors_preset = PRESET_FULL_RECT`, `mouse_filter = MOUSE_FILTER_IGNORE`)
2. Attach `transition.gd` (or `transition_manager.gd` for runtime style switching) to the `CanvasLayer`.
3. Assign a `ShaderMaterial` with `03_bayer_dither.gdshader` (default) to `Cover.material`.
4. Register `transition.tscn` in **Project -> Project Settings -> Autoload** as `Transition`.

## Calling Transitions

```gdscript
# Replace direct scene changes:
# get_tree().change_scene_to_file("res://dungeon.tscn")

Transition.change_scene("res://dungeon.tscn")
```

With `transition_manager.gd`:
```gdscript
Transition.set_style(Transition.Style.BAYER_DITHER)
Transition.change_scene("res://dungeon.tscn")
```

## Player Group for Iris Centering

Add your player node (`CharacterBody2D` / `Node2D`) to the `player` group:
- In Editor: **Node -> Groups -> Add `player`**
- Or in `_ready()`: `add_to_group(&"player")`

## Configuring `pixel_size`

- If `display/window/stretch/mode = "viewport"`: keep `pixel_size = 1.0`.
- If `display/window/stretch/mode = "canvas_items"`: set `pixel_size` to your integer/window scale factor (for example, `floor(window_size.x / base_width)`), **not** derived from `get_viewport().size`.

## Important Notes

- Ensure your player and gameplay entities use `PROCESS_MODE_INHERIT` (default) so `get_tree().paused = true` freezes them immediately. The transition restores the original pause state and emits `transition_finished(path, result)` when done. A failed scene load leaves the current scene in place and reports Godot's error code.
- `Pixelate` uses `hint_screen_texture, filter_nearest`; because `Cover` sits on `CanvasLayer` 100, it automatically captures the full rendered frame including HUD.
