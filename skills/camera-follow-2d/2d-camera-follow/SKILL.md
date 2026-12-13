---
name: 2d-camera-follow
description: Implement, tune, and verify smooth 2D game follow cameras across Godot 4, Unity Cinemachine 3, and custom 2D engines. Use when the user asks to fix a jerky or locked 2D camera, add camera smoothing, dead zone, room-by-room transitions, look-ahead, points of interest (POI), mouse/stick aim offset, or two-target framing and zoom.
---

> **Nested sub-skill of [`camera-follow-2d`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# 2D Camera Follow

Design, integrate, and test responsive 2D follow cameras without frame-rate bugs, sub-pixel shimmer, or overwritten screen shake.

## When to Use

- The user wants to replace a rigid player-locked 2D camera with a smoother or smarter follow camera.
- The user mentions any of the eight follow modes: locked, smooth, dead zone, room by room, look-ahead, points of interest, aim offset, or two targets.
- The user wants Godot 4 `Camera2D`, Unity 6 `Cinemachine 3`, or custom 2D engine camera code, parameter scaling, or automated verification.

## Step 1: Audit the Project Before Writing Code

Run `scripts/audit_project_camera.py <project_dir>` (or inspect the workspace manually) to identify:

1. **Engine and version**: Godot 4.x, Unity + Cinemachine 3, or custom 2D engine.
2. **Existing camera setup**: Node/component hierarchy, view size in pixels (or orthographic size and pixels-per-unit), zoom, and any existing screen shake offset.
3. **Player update timing**: Fixed physics step (`_physics_process` / `FixedUpdate`) vs variable frame step (`_process` / `Update`).
4. **World layout and controls**: Room-based grid vs open map, pixel-art rendering vs smooth sub-pixel rendering, mouse or twin-stick aiming, and secondary targets (bosses, co-op players, chests/POIs).

Before building all eight modes, ask the user which modes they want, where each mode should apply, and confirm pixel-art snapping or zoom-stepping preferences when relevant.

## Step 2: Scale Baseline Parameters to the Project View

All reference numbers in this skill are tuned for a **128 x 128 px** view at **60 ticks/sec**. Run `scripts/scale_camera_params.py` to scale every pixel distance and Unity unit cleanly to the project's actual viewport:

```bash
python3 scripts/scale_camera_params.py --view-width 320 --view-height 180 --ppu 16
```

Core mathematical rules (see `references/math-and-tuning.md` for full formulas):

- **Frame-rate-independent easing**: `step = (goal - camera) * (1 - exp(-rate * dt))`.
- **Zero-value invariants**: Setting a mode's distances or shares to `0` must reproduce the locked camera. Setting `rate = 0` must snap immediately to the goal, never freeze the camera.
- **Execution order**: Update the camera *after* the player moves in the same step to prevent 1-frame shimmer.
- **Additive shake**: Add camera follow offsets to any existing screen shake offset rather than overwriting it.

## Step 3: Select Engine Implementation

Use built-in engine features where available and add short scripts only for the remaining modes. Ready-to-use templates live under `assets/`.

| Mode | Baseline (128x128 @ 60 Hz) | Godot 4 (`assets/godot/`) | Unity Cinemachine 3 (`assets/unity/`) |
| :--- | :--- | :--- | :--- |
| 1. Locked | Exact player position | Plain `Camera2D`, `process_callback = 0` | `Position Composer`, Damping `0` |
| 2. Smooth | Rate `2.6 / s` | `position_smoothing_enabled = true`, speed `2.6` | Damping `1.7712` (`4.605 / rate`) on X/Y |
| 3. Dead Zone | Box `+-22 x +-18 px` | Drag margins `0.34375` (H), `0.28125` (V) | Damping `0`, Dead Zone Size `(0.34375, 0.28125)` |
| 4. Room by Room | `128x128` rooms, `0.55 s` smoothstep | `CameraFollow2D` `ROOMS` | Track `RoomFocus.cs`, Damping `0` |
| 5. Look-Ahead | `32 px` lead, rate `3.4 / s` | `CameraFollow2D` `LOOK_AHEAD` | Lookahead Time `0.5333`, Smoothing `4` (or `LookAheadFocus.cs` for speed-independent lead) |
| 6. Points of Interest | Pull `0.6`, near `24 px`, far `60 px`, rate `3.5 / s` | `CameraFollow2D` `POINTS` + `camera_poi` group | Track `PoiFocus.cs` + `CameraPoi.cs`, Damping `1.3158` |
| 7. Aim Offset | Share `0.45`, rate `8.0 / s` | `CameraFollow2D` `AIM` | Track `AimFocus.cs`, Damping `0.5756` |
| 8. Two Targets | Padding `104 px`, view `128..240 px`, move `4.5`, zoom `3.5` | `CameraFollow2D` `TWO_TARGETS` | `CinemachineTargetGroup` (Weight `1`, Radius `3.25`) + `CinemachineGroupFraming` (Damping `1.1513`, Ortho `4..7.5`) |

For custom engines (Python, TypeScript/HTML5, C++, etc.), adapt `assets/custom/camera_follow_2d.py`, `assets/custom/camera_follow_2d.ts`, or `references/custom-engine-pseudocode.md`.

For engine-specific setup details, read `references/godot-guide.md` or `references/unity-cinemachine-guide.md`.

## Step 4: Verify Behavior with Automated Checks

Run `scripts/verify_camera_sim.py` to validate the reference math, then add an equivalent automated test in the target engine checking:

- **Smooth**: 100 px jump settles within 1 px in ~104-107 ticks (~1.73 s at 60 Hz).
- **Dead Zone**: 20 px move leaves camera still; 40 px right moves camera to 18 px; 40 px down moves camera to 22 px.
- **Room by Room**: Walking inside a room produces 0 movement; crossing a boundary slides 1 room width in 33 ticks (`0.55 s`).
- **Look-Ahead**: 1 s walk leads 30-32 px; 1 s rest returns within ~1 px; running 3x faster keeps the same 32 px lead.
- **Points of Interest**: Settled offset is 0 px at 60 px, 14.0 px at 40 px, and 14.4 px at 24 px; multiple POIs add cleanly.
- **Aim Offset**: Fixed cursor 60 px away settles 27 px toward cursor (45 px at 100 px).
- **Two Targets**: 100 px apart gives 204 px view (midpoint); 200 px apart clamps at 240 px.
- **Zero-value lock-back**: Every mode with distances/shares at `0` behaves identically to Locked.

## Gotchas

Consult `references/pitfalls-and-edge-cases.md` for full remedies. Key traps:

- Never ease with a fixed per-frame fraction (e.g., `pos += (goal - pos) * 0.04`); it doubles speed at 120 fps.
- In pixel art, snapping the camera without snapping the player makes the player jitter.
- World-space mouse aim feeds back into itself (`~0.82` of screen offset when still); use screen-space offset `player + 0.45 * (cursor_screen - screen_center)` if you need exact `0.45` screen offset.
- Keep POIs farther apart than their pull radius so they do not tug-of-war the camera.
- Always clamp two-target zoom and ask the user for a max drop-off distance so a stray target does not zoom out forever.
