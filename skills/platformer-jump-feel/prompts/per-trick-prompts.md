# Modular Per-Trick Agent Prompts

Use any single prompt below when you only want to add one mechanic at a time.

## 1. Variable Jump Height

Inspect my 2D platformer controller and tile size first. Add Celeste-style variable jump height (`var_jump_time = 0.2 s`, off = `0`) inside my existing controller. On jump start, set upward velocity and skip gravity for that tick. While `hold_ticks > 0` and jump is held, keep vertical velocity clamped to full jump speed; releasing jump or hitting a ceiling immediately sets `hold_ticks = 0`. Keep my run speed and add a test proving a 1-tick tap is a short hop while a full hold reaches ~3.7x higher.

## 2. Fast Fall

Inspect my 2D platformer controller first. Add a fast fall multiplier (`fall_factor = 2.0`, off = `1.0`) when the player is airborne and moving downward. Multiply both gravity AND maximum fall speed by `fall_factor` so descent actually accelerates faster instead of capping early. Keep rising physics unchanged.

## 3. Apex Hang

Inspect my 2D platformer controller and tile size first. Add Celeste-style apex hang (`apex_speed = 40 * (tile_size / 8)`, off = `0`). While airborne, jump is held, and `abs(velocity.y) < apex_speed`, multiply gravity by `0.5`. Verify that peak hang ticks roughly double while holding jump.

## 4. Coyote Time

Inspect my 2D platformer controller first. Add fixed-tick coyote time (`coyote_time = 0.1 s`, off = `0`) using an `air_ticks` counter updated in the fixed physics loop (never rendered frames). Immediately set `air_ticks = BIG` when a jump starts so coyote time can never grant a double jump. Verify that pressing jump 6 ticks after leaving a ledge (at 60 tps) jumps, while 7 ticks does not.

## 5. Jump Buffer

Inspect my 2D platformer controller first. Add fixed-tick jump buffering (`jump_buffer = 0.1 s`, off = `0`) using a `press_ticks` counter. In engines with separate update/physics loops (like Unity), latch the press in `Update` and consume it in `FixedUpdate`. Consume `press_ticks = BIG` on jump, and clear it on death, respawn, and menu close. Verify that pressing jump 6 ticks before landing fires on landing, while 7 ticks does not.

## 6. Corner Correction

Inspect my 2D platformer controller and tile size first. Add airborne ceiling corner correction (`corner_px = round(4 * tile_size / 8)`, off = `0`). When an upward airborne move is blocked, test shifting sideways by `1..corner_px` in the direction of horizontal travel (or either way if `velocity.x == 0`). Verify both the shift and the upward move from there are free before shifting. Never run on the ground.

## 7. Ledge Correction

Inspect my 2D platformer controller and tile size first. Add airborne ledge correction (`ledge_px = round(4 * tile_size / 8)`, off = `0`). When a horizontal airborne move is blocked, test lifting upward by `1..ledge_px`. Verify both the lift and the horizontal move from the lifted position are free before lifting. Never run while grounded.

## 8. Wall Jump Reach

Inspect my 2D platformer controller and tile size first. Add forgiving wall jump reach (`wall_reach_px = 3 * tile_size / 8`, off = `0` touching only), kick speed (`130 * tile_size / 8`), and horizontal input lock (`wall_kick_time = 0.16 s`, 10 ticks at 60 tps). Only trigger in the air when a normal/coyote jump is unavailable. Lock horizontal velocity away from the wall during `kick_ticks`.

## 9. Squash, Stretch, and Dust

Inspect my 2D platformer player scene and controller first. Add feet-anchored, sprite-only squash and stretch (`squash_enabled = true`, off = `false`) and feet dust bursts. On jump: scale sprite to `(0.6, 1.4)` and emit dust. On landing: `k = min(fall_speed / (240 * tile_size / 8), 1)`, set scale to `(lerp(1, 1.6, k), lerp(1, 0.4, k))`, and emit dust when `fall_speed >= max_fall / 2`. Ease both axes back to `(1, 1)` at `1.75 / s`. Never scale the collision box.
