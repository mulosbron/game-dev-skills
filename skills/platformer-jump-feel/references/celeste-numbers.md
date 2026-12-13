# Celeste Jump Feel Numbers and Scaling Reference

Baseline coordinate system: **8 px tiles**, **8 x 11 px collision body**, **60 fixed physics ticks per second (tps)**, Y axis pointing down.

## Scaling Formula

Let `scale = tile_size / 8.0`.

- Multiply all **pixel distances, speeds, and accelerations** by `scale`.
- Keep all **durations (seconds)**, **multipliers**, **scale ratios**, and **ease rates (per second)** unchanged.
- Round pixel correction counts (`corner_px`, `ledge_px`) to whole numbers.

## Complete Parameter Table

| Trick | Parameter | Celeste (8 px) | 16 px Tile | 32 px Tile | Scaling Rule | Off Value | Celeste Source Name |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Baseline | `jump_speed` | `105 px/s` | `210 px/s` | `420 px/s` | `x scale` | N/A | `JumpSpeed` |
| Baseline | `gravity` | `900 px/s^2` | `1800 px/s^2` | `3600 px/s^2` | `x scale` | N/A | `Gravity` |
| Baseline | `max_fall` | `160 px/s` | `320 px/s` | `640 px/s` | `x scale` | N/A | `MaxFall` |
| Baseline | `run_speed` | `90 px/s` | `180 px/s` | `360 px/s` | keep project speed | N/A | `MaxRun` |
| 1. Variable jump | `var_jump_time` | `0.2 s` (12 ticks) | `0.2 s` | `0.2 s` | unchanged | `0` | `VarJumpTime` |
| 2. Fast fall | `fall_factor` | `2.0` (cap `320 px/s`) | `2.0` (cap `640 px/s`) | `2.0` (cap `1280 px/s`) | unchanged | `1.0` | Custom (GDC Pittman) |
| 3. Apex hang | `apex_speed` | `40 px/s` | `80 px/s` | `160 px/s` | `x scale` | `0` | `HalfGravThreshold` |
| 4. Coyote time | `coyote_time` | `0.1 s` (6 ticks) | `0.1 s` | `0.1 s` | unchanged | `0` | `JumpGraceTime` |
| 5. Jump buffer | `jump_buffer` | `0.1 s` (6 ticks) | `0.1 s` | `0.1 s` | unchanged | `0` | Input buffer |
| 6. Corner correction | `corner_px` | `4 px` | `8 px` | `16 px` | `round(4 * scale)` | `0` | `UpwardCornerCorrection` |
| 7. Ledge correction | `ledge_px` | `4 px` | `8 px` | `16 px` | `round(4 * scale)` | `0` | `DashCornerCorrection` |
| 8. Wall jump reach | `wall_reach_px` | `3 px` | `6 px` | `12 px` | `x scale` | `0` (touching only) | `WallJumpCheckDist` |
| 8. Wall jump kick | `wall_kick` | `130 px/s` | `260 px/s` | `520 px/s` | `x scale` | N/A | `WallJumpHSpeed` |
| 8. Wall jump lock | `wall_kick_time` | `0.16 s` (10 ticks) | `0.16 s` | `0.16 s` | unchanged | `0` | `WallJumpForceTime` |
| 9. Squash/stretch | `squash_enabled` | `true` | `true` | `true` | boolean | `false` | Sprite scale |
| 9. Takeoff stretch | `jump_scale` | `(0.6, 1.4)` | `(0.6, 1.4)` | `(0.6, 1.4)` | unchanged | `(1, 1)` | Jump squash |
| 9. Landing squash | `land_max_speed` | `240 px/s` | `480 px/s` | `960 px/s` | `x scale` | N/A | Landing scale cap |
| 9. Scale recovery | `ease_rate` | `1.75 / s` | `1.75 / s` | `1.75 / s` | unchanged | N/A | Scale recovery |
| 9. Landing dust | `dust_min_fall` | `80 px/s` (`max_fall / 2`) | `160 px/s` | `320 px/s` | `max_fall / 2` | N/A | Landing dust |
