---
name: platformer-jump-feel
description: Upgrade a 2D platformer player controller with nine Celeste-inspired jump feel mechanics (variable jump height, fast fall, apex hang, coyote time, jump buffering, corner correction, ledge correction, wall jump reach, and squash/stretch with dust). Use when a user says their 2D platformer jump feels stiff, floaty, or unfair, or asks to add jump feel, game feel, coyote time, jump buffer, corner correction, ledge forgiveness, wall jump reach, or jump polish.
---

# Platformer Jump Feel

Upgrade an existing 2D platformer controller with nine modular, toggleable jump feel mechanics scaled to the project's tile size and fixed physics tick rate.

## When to Use

- The user wants to improve stiff, floaty, or unfair 2D platformer jumping.
- The user asks to add Celeste-style jump mechanics (variable jump height, fast fall, apex hang, coyote time, jump buffer, corner correction, ledge correction, wall jump reach, squash and stretch with dust).
- The user asks to audit or tune existing platformer jump physics and add automated verification tests or a debug toggle HUD.

## Steps

### 1. Inspect the Project First (Never Blindly Rewrite)

Before writing any code, inspect the repository to identify:

- Engine and language (Godot 4, Unity, GameMaker, Phaser, Love2D, Pygame, custom tile engine).
- Existing player controller file, ground detection method, input handling, and whether movement runs in a fixed physics step.
- Tile size in pixels (or world units) and collision box size.
- How the sprite/visual node is attached to the physics body (needed for feet-anchored squash and stretch).
- Existing jump tricks already implemented.

Rules during inspection:

- Fit the tricks into the existing controller instead of creating a second controller.
- Keep the project's existing run speed.
- If no player controller exists yet, ask the user before inventing one.
- If some tricks already exist, keep them and report how they differ from Celeste's behavior.

### 2. Scale Celeste's Numbers to the Project

Celeste's baseline assumes **8 px tiles**, an **8 x 11 px body**, and **60 ticks per second**. Multiply all pixel-based values (speeds, gravity, distances) by `tile_size / 8.0` and keep all durations in seconds unchanged.

Run the bundled scaler script to compute exact values:

```bash
python3 scripts/scale_params.py --tile-size <TILE_SIZE> --tps <PHYSICS_TPS>
```

Consult `references/celeste-numbers.md` for the full parameter table and off-values. Expose every trick as a tweakable setting with an explicit off-value:

- `0` for times, pixel distances, and `apex_speed`
- `1` for `fall_factor`
- `0` reach for "touching only" wall jumps
- `false` for squash and stretch

### 3. Implement the Nine Tricks in Fixed-Tick Order

Follow the exact fixed-tick order in `references/pseudocode-and-engines.md`:

1. **Ease sprite scale** back toward `(1, 1)` by `1.75 * dt` per axis.
2. **Update tick counters**: `air_ticks` (reset to `0` on ground, else `+1`) and `press_ticks` (reset to `0` on jump press, else `+1`). Both initialize to a large sentinel (`BIG`, e.g. `9999`).
3. **Evaluate jump eligibility**:
   - `can_jump = air_ticks <= round(coyote_time * tps)`
   - `wants_jump = press_ticks <= round(jump_buffer * tps)`
   - `wall = wall_side()` (`+1` right, `-1` left, `0` none or on ground)
4. **Branch jump vs gravity**:
   - If `wants_jump and can_jump`: `jump(0)` (skip gravity this tick).
   - Else if `wants_jump and wall != 0`: `jump(-wall)` (wall kick away from wall; skip gravity this tick).
   - Else if airborne: apply gravity with **fast fall** (`velocity.y > 0` multiplies both `gravity` and `max_fall` by `fall_factor`) and **apex hang** (`abs(velocity.y) < apex_speed and jump_held` halves gravity).
5. **Variable jump hold**: while `hold_ticks > 0`, if `jump_held`, decrement `hold_ticks` and clamp `velocity.y = min(velocity.y, -jump_speed)`; else set `hold_ticks = 0`.
6. **Horizontal velocity**: while `kick_ticks > 0`, decrement `kick_ticks` and lock `velocity.x = kick_dir * wall_kick`; else `velocity.x = input_x * run_speed`.
7. **Corner and ledge correction** (airborne only):
   - Ledge correction: when horizontal air motion is blocked, test lifting `1..ledge_px` (whole pixels).
   - Ceiling corner correction: when upward air motion is blocked, test shifting `1..corner_px` in the direction of horizontal motion (or either way if `velocity.x == 0`).
8. **Move with collisions**: save `fall = velocity.y` before moving.
9. **Post-collision hooks**:
   - If ceiling hit: `hold_ticks = 0`.
   - If just landed with `fall > 0`: squash sprite by `k = min(fall / (240 * scale), 1)` to `(lerp(1, 1.6, k), lerp(1, 0.4, k))`; emit feet dust if `fall >= max_fall / 2`.

### 4. Verify with Automated Tests or Debug Toggles

Consult `references/verification-spec.md` and write either:

- An automated fixed-tick test suite with scripted inputs, or
- A debug overlay with keys `1`-`9` to toggle each trick live.

Check all baseline assertions (scaled to `tile_size / 8`) and never test exact boundary pixels (`4 px` or `3 px`) because touching semantics vary by engine (Godot counts touching as a hit; Celeste does not). Test `3.5 px` vs `4.5 px` (and `2.5 px` vs `3.5 px` for wall reach).

### 5. Report Back Clearly

Tell the user:

- Which scaled values were applied.
- Where each setting can be tweaked in the inspector or config.
- Any differences from pre-existing jump mechanics that were preserved.

## Sub-skills, Tools, and Related Skills

| Sub-skill | Use it for |
|---|---|
| [`jump-arc-tuning`](jump-arc-tuning/SKILL.md) | Variable height, fast fall, apex hang |
| [`jump-forgiveness-windows`](jump-forgiveness-windows/SKILL.md) | Coyote time and jump buffer only |
| [`jump-geometry-corrections`](jump-geometry-corrections/SKILL.md) | Corner, ledge, and wall jump reach |
| [`jump-juice-squash-dust`](jump-juice-squash-dust/SKILL.md) | Squash and stretch, dust |

Run from this folder: `tools/project_inspector.py`, `tools/jump_param_scaler.py`, `tools/jump_arc_simulator.py`, `tools/verify_jump_feel.py`. Engine code: `scripts/godot4/`, `scripts/unity/`, `scripts/generic/`. Prompts: `prompts/`. Overview: [`SKILLSET-README.md`](SKILLSET-README.md).

If only coyote time, buffering, and corner correction are needed, use [`../platformer-forgiveness/SKILL.md`](../platformer-forgiveness/SKILL.md). Never stack both controllers; keep one implementation of each window. For a general audit use [`../game-feel/SKILL.md`](../game-feel/SKILL.md).

## Gotchas

Consult `references/pitfalls-checklist.md` before finishing. The six most common bugs:

- **Double jump via coyote time**: Always set `air_ticks = BIG` and `press_ticks = BIG` inside `jump()`.
- **Rendered frames instead of fixed ticks**: Always count physics ticks or fixed `dt`. In Unity, latch `GetButtonDown` in `Update` and consume it in `FixedUpdate`.
- **Ceiling stickiness**: Always set `hold_ticks = 0` on ceiling collision.
- **Stair-stepping on the ground**: Never run corner or ledge correction while grounded; verify both the shift itself and the subsequent move are free.
- **Stale jump buffer**: Clear `press_ticks = BIG` on death, respawn, and menu close.
- **Scaling the collision box**: Scale only the visual sprite anchored at the feet, never the physics collider.
