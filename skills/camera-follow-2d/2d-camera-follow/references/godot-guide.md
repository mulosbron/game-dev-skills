# Godot 4.6 Camera2D Setup Guide

Tested in **Godot 4.6** at 60 physics ticks/sec in a 128 x 128 px view.

## Built-in Modes (Zero Code)

The first three need only a plain `Camera2D` with `process_callback = 0` (physics):

1. **Locked:** make the camera a child of the player.
2. **Smooth:** turn on `position_smoothing_enabled` and set `position_smoothing_speed = 2.6`.
3. **Dead Zone:** turn on both drag flags. Margins are fractions of the half view: on a 128 px view, `0.34375` is 22 px left and right, `0.28125` is 18 px up and down.

## Scripted Modes (`assets/godot/CameraFollow2D.gd`)

One script covers all eight modes. Add it to a `Camera2D` that is **not** a child of the player, set
`target_path` (and `second_target_path` for two targets), pick `mode` in the Inspector, and call
`make_current()`. It runs in the physics step after the player, and `mode` can change at runtime.

| `mode` | Extra setup |
|---|---|
| `LOCKED`, `SMOOTH`, `DEAD_ZONE` | none (same feel as the built-in setups above) |
| `ROOMS` | `room_size`, `room_transition_sec` (0 cuts instantly) |
| `LOOK_AHEAD` | `look_ahead_dist`, `look_ahead_rate` |
| `POINTS` | add chests, doors and NPCs to the `camera_poi` group |
| `AIM` | mouse by default; set `use_mouse = false` and write `aim_point` for a stick or lock-on |
| `TWO_TARGETS` | `two_pad_px`, `two_min_span_px`, `two_max_span_px` |

A rate of `0` snaps instead of smoothing.

## Verification Numbers (Godot 4.6 @ 60 Hz, 128x128)

- **Locked**: Exact match on every tick.
- **Smooth**: Closes `2.6 / 60 = 4.33%` per tick; 100 px jump within 1 px after 104 ticks (1.73 s).
- **Dead Zone**: Still within 22 px H / 18 px V; holds player on the box edge past that.
- **Room by Room**: 0 movement inside room; 128 px smoothstep slide in 33 ticks (0.55 s). `room_transition_sec = 0` cuts immediately.
- **Look-Ahead**: `30.9 px` after 1 s walk, `1.0 px` after 1 s rest, `32 px` max regardless of speed or diagonal direction.
- **Points of Interest**: `0 px` at 60 px, `14.0 px` at 40 px, `14.4 px` at 24 px; two POIs at 24 px add up.
- **Aim Offset**: `45 px` at 100 px cursor (`44.2 px` after 0.5 s), `27 px` at 60 px cursor.
- **Two Targets**: 100 px apart -> 204 px view (`zoom = 0.627`); 200 px apart -> 240 px view (`zoom = 0.533`); min 128 px (`zoom = 1.0`).
