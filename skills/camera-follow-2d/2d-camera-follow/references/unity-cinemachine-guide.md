# Unity 6 + Cinemachine 3 Setup Guide

Tested in **Unity 6000.3** with **Cinemachine 3.1.7** in Play Mode tests at 60 fps.
Baseline scale: **16 px per unit (PPU)** -> 128 px view = **Orthographic Size 4**.

## Base Scene Setup

1. Add a `CinemachineBrain` to the orthographic Main Camera.
2. Create a `CinemachineCamera`, set **Position Control** to `Position Composer`, and assign `Tracking Target` to the player (or a Focus helper object below).
3. Convert per-second ease rates to Cinemachine Damping using `Damping = 4.605 / rate`.

## Mode Configuration Table

| Mode | Tracking Target | Position Composer / Framing Settings |
| :--- | :--- | :--- |
| **Locked** | Player | Damping `0` |
| **Smooth** | Player | Damping `1.7712` on X and Y |
| **Dead Zone** | Player | Damping `0`, Dead Zone enabled, Size `(0.34375, 0.28125)` |
| **Room by Room** | `RoomFocus.cs` | Damping `0` |
| **Look-Ahead (speed-scaled)** | Player | Damping `0`, Lookahead on, Time `0.5333`, Smoothing `4` |
| **Look-Ahead (fixed distance)** | `LookAheadFocus.cs` | Damping `0` (script eases lead internally at `3.4 / s`) |
| **Points of Interest** | `PoiFocus.cs` | Damping `1.3158` (`3.5 / s`); add `CameraPoi.cs` to each POI |
| **Aim Offset** | `AimFocus.cs` | Damping `0.5756` (`8.0 / s`); uses Unity Input System |
| **Two Targets** | `CinemachineTargetGroup` | Both members Weight `1`, Radius `3.25` (half of 104 px padding). Position Control `None`. Add `CinemachineGroupFraming`: Framing Size `1`, Damping `1.1513`, Ortho Size Range `(4, 7.5)` |

## Notes

- All focus scripts carry `[DefaultExecutionOrder(-100)]` so they update in `LateUpdate` before `CinemachineBrain` computes the final camera transform.
- `Cinemachine` built-in look-ahead predicts velocity, so running 3x faster produces ~92 px lead instead of 32 px. Use `assets/unity/LookAheadFocus.cs` whenever you want constant direction-only lead.
