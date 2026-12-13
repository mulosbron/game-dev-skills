# Engine-Agnostic Fixed-Tick Pseudocode and Engine Notes

## Canonical Fixed-Tick Loop (Y Points Down)

```text
every fixed tick (dt = 1 / tps), with s = tile_size / 8 and ticks(x) = round(x * tps):

    grounded = vy >= 0 and something lies 0.5 * s below the feet
    ease sprite scale back toward its normal size
    air   = 0 if grounded else air + 1          # ticks since the floor
    press = 0 if jump pressed this tick else press + 1

    wants = press <= ticks(0.10)                # jump buffer
    if wants and air <= ticks(0.10):            # coyote time
        jump(away = 0)
    else if wants and not grounded and a wall is within 3 * s:
        jump(away = direction out of that wall)  # the side you push toward is checked first
    else if not grounded:
        fall = 2 if vy > 0 else 1
        hang = 0.5 if jump held and |vy| < 40 * s else 1
        vy = min(vy + 900 * s * fall * hang * dt, 160 * s * fall)
    else:
        vy = 0

    if hold > 0 and jump held: hold -= 1, vy = min(vy, -105 * s)    # variable height
    else: hold = 0

    vx = input * 90 * s
    if kick > 0: vx = away * 130 * s, kick -= 1

    if not grounded:
        horizontal move blocked -> try lifting 1..4 px onto the ledge
        upward move blocked     -> try sliding 1..4 px around the corner (toward travel first)

    move and collide
    hit a ceiling -> hold = 0
    landed this tick:
        impact = clamp(fall speed / (240 * s), 0, 1)
        sprite scale = (1 + 0.6 * impact, 1 - 0.6 * impact)
        dust if fall speed >= half of the fall cap

jump(away):
    vy = -105 * s; air and press expire; hold = ticks(0.20)
    kick = ticks(0.16) if away != 0 else 0
    sprite scale = (0.6, 1.4); dust
```

The shipped Godot version is [`../scripts/godot4/platformer_jump_controller.gd`](../scripts/godot4/platformer_jump_controller.gd).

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
