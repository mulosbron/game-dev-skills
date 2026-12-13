---
name: platformer-jump-qa-audit
description: Audit and verify an existing 2D platformer controller's coyote time, jump buffering, and corner correction implementation against tick-boundary tests and common physics pitfalls. Use when reviewing platformer jump code, debugging missed inputs or accidental double jumps, checking frame-rate independence, or building automated jump-feel regression tests.
---

> **Nested sub-skill of [`platformer-forgiveness`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Platformer Jump QA Audit

Inspect and test a 2D platformer controller for subtle jump-forgiveness bugs, frame-rate dependence, collision-nudge leaks, and boundary off-by-one errors.

## When to Use

- The user already has coyote time, jump buffering, or corner correction and reports inconsistent jump feel.
- The user wants a code review or automated test suite for a 2D platformer movement script.
- Jumps work at 60 fps but fail at 120/144 fps, or players accidentally double-jump off ledges.
- Corner correction clips the player into walls or turns floor bumps into stairs.

## Steps

### 1. Audit Tick Discipline and Input Latching

Check the controller source for these timing invariants:

- Counters advance only in the fixed physics step (`_physics_process` in Godot, `FixedUpdate` in Unity, fixed timestep loop in custom engines).
- In engines with separate render and physics loops (Unity), jump button down events are latched in `Update` and cleared only after being read in `FixedUpdate`.
- Counters initialize to a large sentinel value (`BIG`), not `0`, so spawning in midair cannot trigger a coyote jump.

### 2. Audit Window Reset Conditions

Verify that both windows close at the right moments:

- Firing a jump immediately sets `air_ticks = BIG` and `press_ticks = BIG`.
- Death, respawn, scene reload, and pause/menu dismissal clear `press_ticks = BIG` (and `air_ticks = BIG` if teleporting).
- Setting `coyote_time = 0`, `jump_buffer = 0`, or `corner_px = 0` cleanly disables each feature without breaking standard grounded jumps.

### 3. Audit Corner Correction Safety

Verify all four corner-correction guards:

- Returns immediately if the body is on the ground.
- Performs the two-step collision check (`not blocked(pos, offset)` AND `not blocked(pos + offset, move)`) before applying any position shift.
- Ledge correction checks `1..corner_px` upward only when horizontal motion is non-zero and blocked.
- Ceiling correction checks only `[sign(velocity.x)]` when moving horizontally, or `[-1, +1]` when horizontal velocity is zero.

### 4. Validate Tuning Ratios

Check the numbers against the game's spatial scale:

- Coyote overhang distance (`coyote_time * run_speed`) should remain smaller than the player's collider width.
- `corner_px` should be a whole number in pixels between `tile_size / 8` and `tile_size / 2`.
- Confirm boundary semantics: overlap strictly less than `corner_px` clears; overlap equal to `corner_px` does not.

### 5. Run or Generate the 6 Canonical Boundary Tests

Verify behavior at 60 ticks/s with `coyote_time = 0.1`, `jump_buffer = 0.1`, `corner_px = 4` (adjusting expected ticks to `round(window * tps)` if the project uses another tick rate):

- Coyote pass/fail: press jump on tick 6 after leaving ground -> jumps; tick 7 -> does not.
- Buffer pass/fail: press jump 6 ticks before landing tick -> fires on landing tick; 7 ticks before -> does not.
- Anti-double-jump: jump from ground, press jump again 3 ticks later in air -> no second jump.
- Ledge correction pass/fail: midair horizontal move into ledge 3 px above feet -> lifts onto ledge; 5 px above -> slides down wall.
- Ceiling correction pass/fail: jump straight up with 3 px head overlap -> slides past and keeps rising; 5 px -> bonks.
- Zero-disable check: all three settings at `0` -> normal grounded jump works, all three tricks inactive.

Report each check as PASS, FAIL, or NOT TESTABLE with exact file/line references and minimal targeted fixes.

## Gotchas

- Off-by-one tick counting: verify whether the landing tick is counted as the first tick starting on the ground and whether `<=` vs `<` matches `round(window * tps)`.
- Godot scripted input lag: `Input.action_press()` called mid-physics-tick is observed by `Input.is_action_just_pressed()` on the following physics tick.
- Floating-point accumulation: avoid subtracting `delta` from float timers when exact tick parity across machines matters; prefer integer physics tick counters.
