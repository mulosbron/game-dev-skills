# Engine-Agnostic Fixed-Tick Pseudocode and Engine Notes

## Canonical Fixed-Tick Loop (Y Points Down)

```text
every fixed tick (dt = 1 / tps):
    ease sprite.scale toward (1, 1) by 1.75 * dt on each axis
    air_ticks   = 0 if on_ground() else air_ticks + 1          # both start at BIG
    press_ticks = 0 if jump_pressed_this_tick() else press_ticks + 1

    can_jump   = air_ticks   <= round(coyote_time * tps)
    wants_jump = press_ticks <= round(jump_buffer * tps)
    wall = wall_side()                                         # +1 / -1 if wall within reach in air, else 0

    if wants_jump and can_jump:
        jump(0)
    else if wants_jump and wall != 0:
        jump(-wall)
    else if not on_ground():
        g = gravity
        cap = max_fall
        if velocity.y > 0:
            g *= fall_factor
            cap *= fall_factor
        if abs(velocity.y) < apex_speed and jump_held:
            g *= 0.5
        velocity.y = min(velocity.y + g * dt, cap)

    if hold_ticks > 0:
        if jump_held:
            hold_ticks -= 1
            velocity.y = min(velocity.y, -jump_speed)
        else:
            hold_ticks = 0

    if kick_ticks > 0:
        kick_ticks -= 1
        velocity.x = kick_dir * wall_kick
    else:
        velocity.x = input_x * run_speed

    correct_corners()          # airborne only: ledge lift 1..ledge_px; ceiling shift 1..corner_px
    fall = velocity.y
    move with collisions

    if hit_ceiling:
        hold_ticks = 0
    if just_landed and fall > 0:
        k = min(fall / (240 * scale), 1)
        sprite.scale = (lerp(1, 1.6, k), lerp(1, 0.4, k))
        if fall >= max_fall / 2:
            dust.burst()

jump(dir):
    velocity.y = -jump_speed
    air_ticks = BIG
    press_ticks = BIG          # one jump per landing, one per press
    hold_ticks = round(var_jump_time * tps)
    if dir != 0:
        kick_dir = dir
        kick_ticks = round(wall_kick_time * tps)
    sprite.scale = (0.6, 1.4)
    dust.burst()
```

## Engine Integration Notes

### Godot 4 (`CharacterBody2D`)

- Physics loop: `_physics_process(delta)`.
- Tick rate: `Engine.physics_ticks_per_second`.
- Sweep query: `test_move(global_transform, delta_vec)`.
- Note on touching semantics: Godot's `test_move` treats touching as a hit, so an overlap of `3.99 px` clears a `4 px` correction limit while exact `4.0 px` bonks.
- Scripted tests: pressing an input action from code during a physics tick only registers as `is_action_just_pressed` on the **next** physics tick.

### Unity 2D (`Rigidbody2D` + `BoxCollider2D`)

- Coordinate system: **Y points UP** in Unity. Invert vertical signs (`velocity.y = jumpSpeed`, falling is `velocity.y < 0`, ceiling is upward `+Y`).
- Input latching: `Input.GetButtonDown` / `Keyboard.current.spaceKey.wasPressedThisFrame` is only true for one rendered `Update()` frame and can be missed by `FixedUpdate()`. Latch `jumpPressedLatch = true` in `Update()` and consume/reset it inside `FixedUpdate()`.
- Sweep query: `Rigidbody2D.Cast(dir, filter, hits, distance)` or `Physics2D.BoxCast(...)`.
- Scale conversion: if 1 Unity unit = 1 tile, then `scale = 1.0 / 8.0 = 0.125` units per Celeste pixel.

### Custom / Tile Engines (Pygame, Love2D, Phaser, SDL, Canvas)

- Run physics in a fixed-timestep accumulator (`dt = 1 / 60`).
- Sweep query: test the player's AABB offset by `(dx, dy)` against solid tiles.
- Keep `sprite_scale` as a separate rendering transform anchored at `(body.center_x, body.bottom)`.
