# Algorithm & Pitfalls Reference: 2D Platformer Jump Forgiveness

Source: [SpriteCook - Coyote time, jump buffering and corner correction for 2D platformers](https://www.spritecook.ai/blog/coyote-time-jump-buffering-corner-correction)

## 1. Core Concept

Coyote time and jump buffering are symmetrical extensions of the jump condition:
- **Coyote time** stretches "on the ground" forward by `coyote_time` seconds after leaving a ledge.
- **Jump buffering** stretches "pressed jump" forward by `jump_buffer` seconds before touching the ground.
- **Corner correction** nudges an airborne body by `1..corner_px` pixels when a horizontal ledge clip (feet) or vertical ceiling clip (head) would otherwise kill momentum.

## 2. Canonical Tick-Based Algorithm

```text
# State (initialized to BIG so a body spawned in midair cannot jump)
air_ticks   = BIG
press_ticks = BIG

every fixed physics tick (with timestep dt = 1 / ticks_per_second):
    air_ticks   = 0 if on_ground() else air_ticks + 1
    press_ticks = 0 if jump_pressed_this_tick() else press_ticks + 1

    can_jump   = air_ticks   <= round(coyote_time * ticks_per_second)
    wants_jump = press_ticks <= round(jump_buffer * ticks_per_second)

    if can_jump and wants_jump:
        velocity.y  = -jump_speed
        air_ticks   = BIG   # one jump per grounded state
        press_ticks = BIG   # one jump per button press
    else if not on_ground():
        apply gravity

    set horizontal velocity from input
    correct_corners()
    move the body with collisions
```

### Corner Correction Algorithm

```text
function correct_corners():
    if on_ground():
        return

    # 1. Ledge clip (feet hit side of ledge while airborne): lift up
    side = (velocity.x * dt, 0)
    if side.x != 0 and blocked(position, side):
        for px in 1..corner_px:
            lift = (0, -px)
            if not blocked(position, lift) and not blocked(position + lift, side):
                position += lift
                break

    # 2. Ceiling clip (head hits corner while rising): slide sideways
    rise = (0, velocity.y * dt)
    if rise.y < 0 and blocked(position, rise):
        ways = [sign(velocity.x)] if velocity.x != 0 else [-1, +1]
        for px in 1..corner_px:
            for way in ways:
                shift = (way * px, 0)
                if not blocked(position, shift) and not blocked(position + shift, rise):
                    position += shift
                    return
```

## 3. Numbers & Tuning Heuristics

- **Coyote time**: Start at `0.1 s` (6 ticks at 60 Hz; matches Celeste's `JumpGraceTime`). Check `overhang_px = coyote_time * run_speed` and keep `overhang_px < character_width` (e.g., `0.1 s * 150 px/s = 15 px`, about half of a `28 px` collider).
- **Jump buffer**: Start at `0.1 s` (6 ticks at 60 Hz). Longer windows cause forgotten midair presses to fire unexpectedly upon landing.
- **Corner size (`corner_px`)**: Integer pixel count. Start at `4 px` (1/8 of a 32 px tile; Celeste uses 4 px on 8 px tiles = 1/2 tile). Acceptable range: `tile_size / 8` to `tile_size / 2`. Note that an overlap of *exactly* `corner_px` is not corrected, only overlaps strictly less than `corner_px` (e.g., `3.99 px` passes, `4.00 px` does not).
- **Disable via 0**: Setting any parameter to `0` must cleanly disable that feature (`air_ticks <= 0` means only grounded ticks; `press_ticks <= 0` means only the exact press tick; `1..0` loop runs 0 times).

## 4. Pitfall Matrix

| # | Pitfall | Symptom | Fix |
| --- | --- | --- | --- |
| 1 | Coyote double jump | Player jumps from ground, presses jump again within 0.1 s, and jumps a second time in midair | Set `air_ticks = BIG` the instant a jump fires |
| 2 | Stale jump buffer | Player jumps immediately on respawn or after closing a pause menu | Set `press_ticks = BIG` on jump use, death, respawn, and menu/pause transitions |
| 3 | Rendered-frame counting | 6-frame window is 0.1 s at 60 fps but 0.04 s at 144 fps | Count fixed physics ticks (`_physics_process` / `FixedUpdate`) |
| 4 | Dropped Unity input | `Input.GetButtonDown` missed when `FixedUpdate` skips a render frame | Latch press in `Update()`, consume and clear in `FixedUpdate()` |
| 5 | Grounded corner correction | Walking over small bumps lifts character like stairs | Early-return from `correct_corners()` whenever `on_ground()` is true |
| 6 | Single-check nudge | Shifting player clears one corner but pushes body into an adjacent wall/ceiling | Check both `not blocked(pos, offset)` AND `not blocked(pos + offset, move)` |
| 7 | Wrong ceiling slide direction | Player moving *into* a ceiling block slides backward around it instead of bonking | When `velocity.x != 0`, test only `[sign(velocity.x)]`; test `[-1, +1]` only when `velocity.x == 0` |
| 8 | Spawn-in-air jump | Character spawned in midair can jump within first 0.1 s | Initialize `air_ticks = BIG` and `press_ticks = BIG` |

## 5. Interaction with Advanced Mechanics

- **Variable jump height**: Cutting upward velocity on jump release works unchanged; coyote and buffered jumps enter the same airborne jump state.
- **Wall jumps**: Wall jump should consume `press_ticks = BIG` so the same press cannot also trigger a ground jump, and should leave `air_ticks = BIG`.
- **Dashes**: Decide whether dash uses its own corner correction (like Celeste's `DashCornerCorrection`) and reset `press_ticks = BIG` if dashing should cancel buffered jumps.
