# Engine Mapping Reference

How to map the canonical tick-based jump forgiveness primitives across common 2D engines.

| Concept | Godot 4 (GDScript) | Unity 2D (C#) | Custom Tile Engine |
| --- | --- | --- | --- |
| Fixed step loop | `_physics_process(delta)` | `FixedUpdate()` | Fixed accumulator loop (`dt = 1.0 / tps`) |
| Tick rate (`tps`) | `Engine.physics_ticks_per_second` | `Mathf.RoundToInt(1f / Time.fixedDeltaTime)` | Constant `TICKS_PER_SECOND` (e.g. `60`) |
| Ground check | `is_on_floor()` | Ground `BoxCast` / `OverlapBox` / contact normal | Box-vs-tile check at `(x, y + 1)` |
| Jump press input | `Input.is_action_just_pressed("ui_accept")` inside `_physics_process` | Latch `Input.GetButtonDown("Jump")` in `Update()`, consume in `FixedUpdate()` | Edge-triggered button state latched until next fixed tick |
| `blocked(from, motion)` | `test_move(global_transform.translated(offset), motion)` | `Physics2D.BoxCast(center, size, 0f, dir, dist, groundMask)` or `rb.Cast(...)` | Sweep or AABB overlap check against solid tile grid |
| Upward Y axis | Negative Y (`-px`, `-jump_speed`) | Positive Y (`+px`, `+jumpSpeed`) | Check engine convention (screen-space: `-Y`, Cartesian: `+Y`) |
| Reset hook | Call `reset_jump_forgiveness()` on death, respawn, pause/menu close | Call `ResetJumpForgiveness()` on death, respawn, pause/menu close | Set `air_ticks = BIG; press_ticks = BIG` |

## Coordinate Sign Reminder

- **Godot / Pygame / Love2D / Phaser (Y-down)**: Upward lift is `(0, -px)`, rising check is `rise.y < 0`, jump sets `velocity.y = -jump_speed`.
- **Unity / Cartesian (Y-up)**: Upward lift is `(0, +px * pixelSize)`, rising check is `rise.y > 0`, jump sets `velocity.y = +jumpSpeed`.

## Pixel-to-World Unit Conversion in Unity

If your Unity project uses world units with `Pixels Per Unit (PPU)` (for example `16` or `32` PPU):
- Convert integer pixel offsets via `float pixelUnit = 1f / pixelsPerUnit;`
- Test `for (int px = 1; px <= cornerPx; px++)` with offset `px * pixelUnit`.
