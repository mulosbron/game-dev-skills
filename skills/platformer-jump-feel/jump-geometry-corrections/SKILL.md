---
name: jump-geometry-corrections
description: Add ceiling corner correction, airborne ledge correction, and forgiving wall jump reach to a 2D platformer. Use when jumps clip ceiling edges, feet snag just below ledges, or wall jumps miss when the player is a few pixels from the wall.
---

# Jump Geometry Corrections

Fix frustrating pixel-clipping collisions during jumps using three spatial forgiveness checks built on a single collision-sweep query.

## When to Use

- Upward jumps stop dead when the edge of the player's head barely clips a ceiling corner.
- Sideways jumps hit the vertical face of a ledge when the feet are only a few pixels below the top.
- Wall jumps fail because the player pressed jump 1 to 3 pixels before touching the wall, or the player immediately steers back into the wall.

## Steps

1. **Identify the engine's sweep query** ("would the body hit something moving by delta from here?"):
   - Godot 4: `test_move(global_transform, delta)`
   - Unity 2D: `Rigidbody2D.Cast` or `Physics2D.BoxCast`
   - Custom tile engine: AABB-vs-tiles overlap check at offset
2. **Scale parameters** by `scale = tile_size / 8.0`:
   - `corner_px = round(4 * scale)` (whole pixels; off: `0`)
   - `ledge_px = round(4 * scale)` (whole pixels; off: `0`)
   - `wall_reach_px = 3 * scale` (off: `0` for touching only, using a `0.5 * scale` probe)
   - `wall_kick = 130 * scale` px/s
   - `wall_kick_time = 0.16` s (10 ticks at 60 tps; off: `0`)
3. **Implement airborne ledge correction** (before main collision move):
   - Run only when NOT on the ground and `velocity.x != 0` and `ledge_px > 0`.
   - If the horizontal step `Vector2(velocity.x * dt, 0)` is blocked, loop `offset` from `1` to `ledge_px`:
     - Verify the upward shift `Vector2(0, -offset)` is free AND moving horizontally from that lifted position is free.
     - If free, shift the body up by `offset` and stop searching.
4. **Implement ceiling corner correction** (before main collision move):
   - Run only when NOT on the ground and `velocity.y < 0` and `corner_px > 0`.
   - If the upward step `Vector2(0, velocity.y * dt)` is blocked, pick allowed shift directions:
     - Moving right (`velocity.x > 0`): test `[+1]` only.
     - Moving left (`velocity.x < 0`): test `[-1]` only.
     - Straight up (`velocity.x == 0`): test `[+1, -1]`.
   - Loop `offset` from `1` to `corner_px` across allowed directions: if shifting by `dir * offset` is free AND the upward step from there is free, shift sideways and stop searching.
5. **Implement wall jump reach and kick lock**:
   - In the air only, probe `+reach` and `-reach` horizontally (`reach = max(wall_reach_px, 0.5 * scale)`).
   - If `wants_jump` and normal `can_jump` is false and `wall != 0`, trigger `jump(-wall)`: set `velocity.y = -jump_speed`, `kick_dir = -wall`, `kick_ticks = round(wall_kick_time * tps)`.
   - While `kick_ticks > 0`, decrement `kick_ticks` and force `velocity.x = kick_dir * wall_kick`, ignoring horizontal player input.
6. **Verify with non-boundary offsets** (at 8 px scale):
   - Ceiling overlap of 3.5 px slides past; 4.5 px bonks. Moving into the block always bonks.
   - Feet 3.5 px below a ledge top lift onto it; 4.5 px do not.
   - Wall 2.5 px away allows wall jump with 130 px/s kick for 10 ticks; 3.5 px away does not.

## Gotchas

- Never run ledge or corner correction while on the ground; small floor bumps will turn into stairs.
- Always verify BOTH that the shift itself is unobstructed AND that the intended move from the shifted position is free.
- Do not test exact 4 px or 3 px boundaries in cross-engine tests because touching-as-hit differs between engines (Godot counts touching as a hit; Celeste does not).
