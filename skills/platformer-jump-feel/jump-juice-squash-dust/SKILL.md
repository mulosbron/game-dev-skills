---
name: jump-juice-squash-dust
description: Add sprite-only squash and stretch anchored at the feet plus jump and hard-landing dust particles to a 2D platformer. Use when a platformer jump works mechanically but looks rigid, weightless, or lacks visual feedback on takeoff and landing.
---

# Jump Juice Squash and Dust

Give a 2D platformer jump visual weight using feet-anchored squash and stretch plus particle bursts without altering physics collisions.

## When to Use

- The jump mechanics feel right, but the character sprite looks stiff and weightless.
- Takeoff and hard landings lack clear visual impact.

## Steps

1. **Separate the visual pivot from the collision body**:
   - Place the sprite under a child visual pivot node positioned at the bottom-center (feet) of the collision box.
   - Attach a one-shot dust particle emitter at the same feet position.
2. **Configure tweakable parameters** (`scale = tile_size / 8.0`):
   - `squash_enabled = true` (off: `false`)
   - `jump_scale = (0.6, 1.4)`
   - `land_max_speed = 240 * scale` px/s
   - `land_scale_max = (1.6, 0.4)`
   - `ease_rate = 1.75` per second
   - `dust_min_fall = max_fall / 2` (`80 * scale` px/s; based on normal `max_fall`, not the fast-fall cap)
3. **Ease back every fixed tick**:
   - Move `visual.scale.x` and `visual.scale.y` linearly toward `1.0` by `ease_rate * dt` per tick (clamped so it never overshoots `1.0`).
4. **Apply takeoff stretch and dust** inside `jump()`:
   - If `squash_enabled`: set `visual.scale = (0.6, 1.4)`.
   - Trigger `dust.burst()` at the feet.
5. **Apply landing squash and conditional dust**:
   - Save `fall = velocity.y` immediately before running collision movement.
   - If the character just landed (`on_ground() and not was_on_ground and fall > 0`):
     - Compute `k = min(fall / land_max_speed, 1.0)`.
     - If `squash_enabled`: set `visual.scale = (lerp(1.0, 1.6, k), lerp(1.0, 0.4, k))`.
     - If `fall >= max_fall / 2`: trigger `dust.burst()`.
6. **Verify** (at 8 px scale, 60 tps):
   - Takeoff tick sets scale to `(0.6, 1.4)` and triggers dust.
   - Landing at 160 px/s sets `k = 160 / 240 = 2/3`, giving scale `(1.4, 0.6)`, and returns to `(1.0, 1.0)` 14 ticks later (`0.4 / (1.75 / 60) = 13.71 -> 14 ticks`).
   - Landing at 80 px/s or faster triggers dust; softer landings do not.

## Gotchas

- Never scale the collision box or parent physics body; a 1.4x taller collider on takeoff clips ceilings it should clear.
- Never scale from the sprite center; scaling from the center makes the character float above or sink into the floor during squash.
- Compute the landing dust threshold from the normal `max_fall` cap (`80 px/s` at 8 px scale), not the fast-fall cap (`320 px/s`).
