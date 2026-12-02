# Platformer Jump Feel Pitfalls Checklist

Review every implementation against these six failure modes before shipping.

1. **Coyote time grants a free double jump**
   - *Cause*: Checking only "left the ground less than 0.1 s ago" without closing the window on takeoff.
   - *Fix*: Inside `jump()`, set `air_ticks = BIG` and `press_ticks = BIG` immediately.

2. **Counting rendered frames instead of fixed physics ticks**
   - *Cause*: Decrementing tick counters inside `Update()` or `_process()`. Six frames is `0.1 s` at 60 fps but `0.04 s` at 144 fps.
   - *Fix*: Run all counters in fixed physics ticks (`_physics_process` / `FixedUpdate` / fixed-step accumulator). In Unity, latch button-down presses in `Update()` and consume them in `FixedUpdate()`.

3. **Variable jump sticks to ceilings**
   - *Cause*: While `hold_ticks > 0`, velocity keeps getting clamped upward to `-jump_speed` even after hitting a ceiling.
   - *Fix*: On any ceiling hit, immediately set `hold_ticks = 0`.

4. **Fast fall without raising the fall speed cap**
   - *Cause*: Multiplying `gravity` by `fall_factor` while leaving `max_fall` unchanged prevents the character from accelerating noticeably faster.
   - *Fix*: Multiply both `gravity` and `max_fall` by `fall_factor` when falling.

5. **Corner or ledge correction running on the ground**
   - *Cause*: Running ledge lift while grounded turns small floor steps into unintended stairs, or shifting into a wall without verifying the shift itself is clear.
   - *Fix*: Guard both corrections with `not on_ground()`. Always check that the shift move is free AND the original intended move from the shifted position is free.

6. **Stale jump buffer firing after death, respawn, or menu close**
   - *Cause*: Leaving `press_ticks` small when a menu closes or the player respawns causes an unwanted instant jump.
   - *Fix*: Provide a `clear_jump_buffer()` helper (`press_ticks = BIG`) and invoke it on death, respawn, and menu close.

7. **Scaling the collision box during squash and stretch**
   - *Cause*: Scaling the root physics body instead of a child visual node makes the collider 1.4x taller on takeoff and causes false ceiling bonks.
   - *Fix*: Scale only the visual sprite node anchored at the feet. Never touch the collision shape.
