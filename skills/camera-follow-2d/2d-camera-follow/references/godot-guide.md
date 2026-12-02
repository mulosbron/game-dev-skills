# Godot 4.6 Camera2D Setup Guide

Tested in **Godot 4.6** at 60 physics ticks/sec in a 128 x 128 px view.

## Built-in Modes (Zero Code)

1. **Locked** (`assets/godot/LockedCamera.tscn`): Plain `Camera2D` as a child of the player with `process_callback = 0` (Physics).
2. **Smooth** (`assets/godot/SmoothCamera.tscn`): `process_callback = 0`, `position_smoothing_enabled = true`, `position_smoothing_speed = 2.6`.
3. **Dead Zone** (`assets/godot/DeadZoneCamera.tscn`): `process_callback = 0`, `drag_horizontal_enabled = true`, `drag_vertical_enabled = true`, `drag_left_margin = 0.34375`, `drag_right_margin = 0.34375`, `drag_top_margin = 0.28125`, `drag_bottom_margin = 0.28125`.

## Scripted Modes (`assets/godot/`)

Attach the script to a `Camera2D`, assign `target` to your player node, set `process_callback = 0`, ensure it runs after the player (higher `process_physics_priority`), and call `make_current()`:

- **Room by Room**: `room_by_room_camera.gd`
- **Look-Ahead**: `look_ahead_camera.gd`
- **Points of Interest**: `poi_camera.gd` (add chests, doors, NPCs to the `"camera_poi"` group)
- **Aim Offset**: `aim_offset_camera.gd` (set `use_mouse = false` to feed a gamepad stick or lock-on enemy into `aim_point`)
- **Two Targets**: `two_targets_camera.gd`
- **All-in-One**: `unified_follow_camera_2d.gd` (supports switching modes at runtime, additive screen shake, pixel snapping toggle, and `rate == 0` snap safety)

## Verification Numbers (Godot 4.6 @ 60 Hz, 128x128)

- **Locked**: Exact match on every tick.
- **Smooth**: Closes `2.6 / 60 = 4.33%` per tick; 100 px jump within 1 px after 104 ticks (1.73 s).
- **Dead Zone**: Still within 22 px H / 18 px V; holds player on the box edge past that.
- **Room by Room**: 0 movement inside room; 128 px smoothstep slide in 33 ticks (0.55 s). `slide_time = 0` cuts immediately.
- **Look-Ahead**: `30.9 px` after 1 s walk, `1.0 px` after 1 s rest, `32 px` max regardless of speed or diagonal direction.
- **Points of Interest**: `0 px` at 60 px, `14.0 px` at 40 px, `14.4 px` at 24 px; two POIs at 24 px add up.
- **Aim Offset**: `45 px` at 100 px cursor (`44.2 px` after 0.5 s), `27 px` at 60 px cursor.
- **Two Targets**: 100 px apart -> 204 px view (`zoom = 0.627`); 200 px apart -> 240 px view (`zoom = 0.533`); min 128 px (`zoom = 1.0`).
