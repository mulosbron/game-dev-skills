---
name: platformer-jump-forgiveness
description: Add coyote time, jump buffering, and corner correction to an existing 2D platformer player controller without breaking movement physics. Use when the user asks to improve 2D platformer jump feel, fix missed jumps off ledges or before landing, add ledge or ceiling corner nudging, or tune jump forgiveness settings in Godot, Unity, or custom 2D engines.
---

> **Nested sub-skill of [`platformer-forgiveness`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Platformer Jump Forgiveness

Implement coyote time, jump buffering, and corner correction inside an existing 2D platformer controller using fixed physics ticks, exposed tweakable settings, and automated boundary verification.

## When to Use

- The user wants jumps to work briefly after walking off a ledge (coyote time).
- The user wants early jump presses right before landing to fire on touchdown (jump buffering).
- The user wants small head or foot corner clips in midair to nudge past ledges and ceilings (corner correction).
- The user asks to make 2D platformer controls feel fairer or closer to Celeste-style forgiveness.

## Core Numbers

Use these defaults at 60 physics ticks per second unless the project's scale dictates otherwise:

- `coyote_time`: `0.1` seconds (6 ticks at 60 Hz). Keep `coyote_time * run_speed` smaller than the character's collision width so the jump still looks grounded.
- `jump_buffer`: `0.1` seconds (6 ticks at 60 Hz).
- `corner_px`: `4` pixels (whole number). Target between 1/8 and 1/2 of the project's tile size (4 px on 32 px tiles is 1/8; Celeste uses 4 px on 8 px tiles). Only overlaps strictly less than `corner_px` are cleared; an overlap equal to `corner_px` does not clear.
- Zero-disable contract: setting any of the three parameters to `0` must completely disable that mechanic while preserving normal grounded jumping.

## Steps

### 1. Inspect the Existing Project First

Before writing any code, inspect the project to identify:

- Engine and language (Godot 4 GDScript/C#, Unity C#, Pygame, Love2D, Phaser, custom).
- Existing player controller script and collision shape dimensions.
- Ground detection method (for example `is_on_floor()`, ground raycasts, or tile AABB checks).
- Where input is read and whether physics runs in a fixed step (`_physics_process`, `FixedUpdate`, fixed accumulator).
- Existing mechanics that interact with jumping: variable jump height, double jump, wall jump, or dash.

Fit the changes into the existing controller instead of creating a parallel controller. Preserve existing speeds, gravity, and jump height. If no player controller exists yet, ask the user before inventing one.

### 2. Add Tick-Based State and Exposed Settings

Expose `coyote_time`, `jump_buffer`, and `corner_px` as inspector/config fields. Track two integer counters initialized to a large sentinel (`BIG`, such as `1000`) so a character spawned in midair cannot jump:

```text
air_ticks   = BIG   # fixed ticks since last grounded
press_ticks = BIG   # fixed ticks since jump was last pressed
```

Also expose a `reset_jump_forgiveness()` helper that sets both counters back to `BIG`, and call it on death, respawn, and when pausing or closing menus so buffered presses never leak.

### 3. Update Jump Logic in the Fixed Physics Step

Run the forgiveness logic strictly on fixed physics ticks (never rendered frames):

```text
every fixed physics tick:
    air_ticks   = 0 if on_ground() else air_ticks + 1
    press_ticks = 0 if jump_pressed_this_tick() else press_ticks + 1

    can_jump   = air_ticks   <= round(coyote_time * ticks_per_second)
    wants_jump = press_ticks <= round(jump_buffer * ticks_per_second)

    if can_jump and wants_jump:
        velocity.y  = -jump_speed
        air_ticks   = BIG    # close coyote window immediately (prevents double jump)
        press_ticks = BIG    # consume buffered press immediately
    else if not on_ground():
        apply gravity

    set horizontal velocity from input
    correct_corners()
    move the body with collisions
```

For engines where input is polled per rendered frame while movement runs in a fixed step (such as Unity `Update` + `FixedUpdate`), latch the jump press boolean in `Update` and consume/clear it inside `FixedUpdate` so presses are never dropped.

### 4. Implement Airborne-Only Corner Correction

Consult `references/engine_mapping.md` for the engine-specific `blocked(from, motion)` query (`test_move` in Godot, `Rigidbody2D.Cast` or `Physics2D.BoxCast` in Unity, or box-vs-tile checks in custom engines):

```text
function correct_corners():
    if on_ground():
        return

    side = (velocity.x * dt, 0)
    if side.x != 0 and blocked(position, side):
        for px in 1..corner_px:
            lift = (0, -px)
            if not blocked(position, lift) and not blocked(position + lift, side):
                position += lift
                break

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

### 5. Document Mechanic Interactions

If the controller already has variable jump height, wall jumps, or dashes, keep them working and explicitly document how they interact:

- Variable jump height: release cut applies normally after a coyote or buffered jump starts.
- Wall jump: wall jump should consume `press_ticks = BIG` and must not reset `air_ticks` to 0.
- Dash: decide whether dash suppresses corner correction or uses a separate ledge forgiveness pass, and clear stale jump buffers if dash cancels jump intent.

### 6. Verify with Automated Boundary Tests

Write a small scripted-input test (or a playable debug toggle mode if the engine cannot run headless tests). Verify all six cases at 60 ticks/s with defaults (`0.1`, `0.1`, `4`):

1. Run off a ledge and press jump 6 ticks after leaving: jumps. 7 ticks after: does not.
2. Fall onto ground and press jump 6 ticks before the landing tick: fires on landing. 7 ticks before: does not.
3. Jump, then press jump again 3 ticks later in midair: no second jump.
4. Move sideways in the air into a ledge 3 px above the feet: lifts onto the ledge. 5 px above: slides down the wall.
5. Jump straight up overlapping a ceiling block edge by 3 px: slides past and keeps rising. 5 px: bonks.
6. Set all three settings to `0`: normal grounded jump works and all three forgiveness tricks are off.

Report the exact values configured and where the user can tweak them.

## Gotchas

- Double jump via coyote time: never check only "left ground < 0.1 s ago" without setting `air_ticks = BIG` when a jump fires.
- Stale jump buffer leaks: always reset `press_ticks = BIG` on jump execution, death, respawn, and menu/pause close.
- Frame-rate drift: counting rendered frames makes a 6-frame window 0.1 s at 60 fps and 0.04 s at 144 fps. Always count fixed physics ticks or fixed `dt`.
- Grounded stairs bug: running corner correction while grounded turns small floor bumps into stairs. Return early when `on_ground()` is true.
- Clipping into adjacent walls: always check BOTH `not blocked(position, offset)` AND `not blocked(position + offset, intended_move)` before shifting.
- Wrong ceiling slide direction: when moving horizontally into a ceiling block, only test `sign(velocity.x)` so a player intentionally moving into the block bonks rather than sliding backwards.
- Godot scripted input timing: in Godot 4 automated tests, an action pressed via `Input.action_press()` during a physics tick only registers as `is_action_just_pressed()` on the next tick. Account for this 1-tick offset in tests.
