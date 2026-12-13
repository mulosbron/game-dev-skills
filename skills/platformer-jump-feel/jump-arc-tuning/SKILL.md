---
name: jump-arc-tuning
description: Tune 2D platformer vertical jump arcs using variable jump height, fast fall, and apex hang. Use when a platformer jump feels floaty, stiff, or has the same height whether tapped or held, or when tuning jump gravity, fall speed multipliers, and apex hang time.
---

# Jump Arc Tuning

Shape a 2D platformer's vertical jump curve with three composable mechanics: variable jump height, fast fall, and apex hang.

## When to Use

- Tap and hold jumps produce the same height.
- Falling feels floaty compared to rising.
- Players struggle to line up landings at the peak of long jumps.

## Steps

1. **Establish baseline constants** scaled by `scale = tile_size / 8.0` (Celeste 8 px baseline at 60 tps):
   - `jump_speed = 105 * scale` px/s
   - `gravity = 900 * scale` px/s^2
   - `max_fall = 160 * scale` px/s
   - `var_jump_time = 0.2` s (off: `0`)
   - `fall_factor = 2.0` (off: `1.0`)
   - `apex_speed = 40 * scale` px/s (off: `0`)
2. **Add variable jump height** (Celeste `VarJumpTime` style):
   - On jump start, set `velocity.y = -jump_speed`, skip gravity on that tick, and set `hold_ticks = round(var_jump_time * tps)`.
   - Each subsequent fixed tick while `hold_ticks > 0`: if jump is held, decrement `hold_ticks` and set `velocity.y = min(velocity.y, -jump_speed)`. If released, set `hold_ticks = 0` so gravity takes over smoothly without cutting upward speed abruptly.
   - On ceiling collision, immediately set `hold_ticks = 0`.
3. **Add fast fall**:
   - While airborne and moving downward (`velocity.y > 0` for Y-down engines), multiply both `gravity` and `max_fall` by `fall_factor`.
   - Raising the fall speed cap together with gravity is required; doubling gravity without raising `max_fall` barely changes fall duration.
4. **Add apex hang**:
   - While airborne, jump is held, and `abs(velocity.y) < apex_speed`, multiply gravity by `0.5`.
5. **Verify the curve** (at 8 px scale, 60 tps):
   - 1-tick tap peaks at 7 px.
   - Full hold without apex hang peaks at 26 px; with apex hang peaks at 27 px.
   - Full hold descent takes 11 ticks at `fall_factor = 2.0` vs 15 ticks at `fall_factor = 1.0`.
   - Apex hang doubles ticks spent under 40 px/s from 4 ticks to 8 ticks.

## Gotchas

- Never skip clearing `hold_ticks = 0` on ceiling bonk, or the character will stick to ceilings for the remainder of `var_jump_time`.
- Never multiply gravity for fast fall without also multiplying `max_fall`.
- Keep all counters in fixed physics ticks, never rendered frames.
