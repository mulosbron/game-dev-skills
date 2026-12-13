# Algorithm & Pitfalls Reference: 2D Platformer Jump Forgiveness

Source: [SpriteCook - Coyote time, jump buffering and corner correction for 2D platformers](https://www.spritecook.ai/blog/coyote-time-jump-buffering-corner-correction)

## 1. Core Concept

Coyote time and jump buffering are symmetrical extensions of the jump condition:
- **Coyote time** stretches "on the ground" forward by `coyote_time` seconds after leaving a ledge.
- **Jump buffering** stretches "pressed jump" forward by `jump_buffer` seconds before touching the ground.
- **Corner correction** nudges an airborne body by `1..corner_px` pixels when a horizontal ledge clip (feet) or vertical ceiling clip (head) would otherwise kill momentum.

## 2. Canonical Tick-Based Algorithm

```text
state: air_age, press_age = NONE        # NONE, so a body spawned in mid-air cannot jump

window(age, started, length):
    if started: return 0
    if age == NONE or age >= length: return NONE
    return age + 1

every fixed tick:
    vx = input * run_speed
    air_age   = window(air_age,   standing on floor,  round(coyote_time * tps))
    press_age = window(press_age, jump just pressed,  round(jump_buffer * tps))
    if air_age != NONE and press_age != NONE:
        vy = -jump_speed
        air_age = press_age = NONE         # one press gives one jump
    else if not on floor:
        vy = min(vy + gravity * dt, max_fall)
```

### Corner Correction Algorithm

```text
only while airborne, before the move (y points down):

    fits(offset, next_move) = the body is free at offset, and next_move from there is free too

    if the horizontal move this tick is blocked:            # feet clip a ledge
        for d in 1..corner_px:
            if fits((0, -d), horizontal move): shift by (0, -d); stop

    if vy < 0 and the upward move this tick is blocked:     # head clips a corner
        sides = [sign(vx)] if vx != 0 else [left, right]
        for d in 1..corner_px:
            for side in sides:
                if fits((side * d, 0), upward move): shift by (side * d, 0); stop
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
