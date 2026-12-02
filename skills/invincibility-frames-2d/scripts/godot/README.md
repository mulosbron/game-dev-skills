# Godot 4 i-Frames Drop-In Component

Tested in **Godot 4.6.1** (headless, Forward+, and Compatibility renderers).

## Setup
1. Copy `iframes.gd`, `iframes.gdshader`, and `iframes_extras.gd` into your Godot project root (`res://`), or update the two `preload("res://...")` paths in `iframes.gd` if you place them in a subfolder.
2. Add a `Node` child named `IFrames` to your Player scene and attach `iframes.gd`.
3. In the Inspector:
   - Point `sprite_path` to your `Sprite2D` or `AnimatedSprite2D`.
   - Choose `look` (default `BLINK`; set `NONE` to disable i-frames).
   - Adjust `duration_ticks` (default `90` = 1.5 s at 60 Hz) and `hit_stop_ticks` (default `4`; `0` disables pause).
4. Hook into your damage handler:
   ```gdscript
   if $IFrames.hit():
       health -= damage
   ```

## Notes
- `process_physics_priority = -1000` ensures the timer advances before any hurtbox check on the same physics tick.
- Works with flipped sprites (`flip_h`, `flip_v`) and `AnimatedSprite2D` without skipping or resetting frames.
