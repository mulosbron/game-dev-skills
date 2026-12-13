# Automated Verification Specification

All numerical expectations below are defined at Celeste's baseline (**8 px tiles, 8 x 11 px body, 60 tps**). For other tile sizes, multiply pixel measurements by `tile_size / 8.0` and keep tick counts proportional to `tps / 60.0`.

## Counting Conventions

- **"6 ticks after leaving"** means the tick on which `air_ticks` becomes `6`.
- **"Landing tick"** means the first tick that starts on the ground.
- **Avoid exact boundary pixel tests**: Do not test exactly `4 px` (corner/ledge) or `3 px` (wall reach) because touching-as-hit varies across physics engines (Godot counts touching as a hit; Celeste does not). Test `3.5 px` vs `4.5 px` and `2.5 px` vs `3.5 px`.

## Required Test Assertions

1. **Plain jump (all tricks off)**:
   - 1-tick tap peaks at **7 px**.
   - Full held press also peaks at **7 px**.
   - A second press in midair never jumps.

2. **Variable jump height**:
   - 1-tick tap peaks at **7 px**.
   - Full held jump (apex hang off) peaks at **26 px** (rises for 18 ticks instead of 7).

3. **Fast fall**:
   - Full held jump (apex hang off) descends in **11 ticks** at `fall_factor = 2.0` vs **15 ticks** at `fall_factor = 1.0`.
   - Terminal fall speed reaches `320 px/s` (vs `160 px/s` when off).

4. **Apex hang**:
   - Full held jump peaks at **27 px** (up from 26 px).
   - Spends **8 ticks** with `abs(velocity.y) < 40 px/s` while holding jump (vs 4 ticks when off).

5. **Coyote time**:
   - Jump pressed **6 ticks** after leaving ground succeeds.
   - Jump pressed **7 ticks** after leaving ground fails.
   - Second press in air 1 tick after jumping does NOT double jump.

6. **Jump buffer**:
   - Jump pressed **6 ticks** before landing fires immediately on the landing tick.
   - Jump pressed **7 ticks** before landing does NOT fire.
   - Jump pressed **20 ticks** before landing never fires.

7. **Corner correction**:
   - Ceiling overlap of **3.5 px** slides past and continues rising.
   - Ceiling overlap of **4.5 px** bonks and cancels `hold_ticks`.
   - Moving horizontally *into* the ceiling block always bonks (never shifts against horizontal velocity).

8. **Ledge correction**:
   - Feet **3.5 px** below a ledge top lift onto the ledge.
   - Feet **4.5 px** below a ledge top do not lift.
   - Grounded horizontal movement never triggers ledge lifting.

9. **Wall jump reach**:
   - Wall **2.5 px** away in the air allows a wall jump.
   - Wall **3.5 px** away does not allow a wall jump.
   - Wall kick locks horizontal speed at **130 px/s** away from the wall for **10 ticks**, then returns normal run control.

10. **Squash, stretch, and dust**:
    - Jump tick sets sprite scale to `(0.6, 1.4)` and triggers dust.
    - Landing at `160 px/s` sets sprite scale to `(1.4, 0.6)` and returns to `(1.0, 1.0)` **14 ticks** later.
    - Landing at `>= 80 px/s` triggers dust; softer landings do not.
