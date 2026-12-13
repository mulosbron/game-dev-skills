# 2D Camera Follow: Math, Scaling, and Benchmarks

Source reference: SpriteCook ("Eight 2D camera follow techniques, from dead zone to look-ahead", https://www.spritecook.ai/blog/2d-camera-follow-dead-zone-look-ahead).

## Core Formulas

### 1. Frame-Rate-Independent Exponential Easing

```text
alpha = 1.0 if rate <= 0.0 else (1.0 - exp(-rate * dt))
camera = camera + (goal - camera) * alpha
```

- `rate == 0`: Immediate snap (`alpha = 1.0`), never frozen.
- At `rate = 2.6 / s` and `dt = 1/60 s`, `alpha = 4.241%` per tick. A `100 px` jump settles within `1 px` after `107 ticks` (`1.78 s`).
- Godot's built-in `Camera2D` smoothing uses linear `speed * dt` (`2.6 / 60 = 4.333%` per tick), settling within `1 px` after `104 ticks` (`1.73 s`).

### 2. Smoothstep (Room Transitions and POI Falloff)

```text
smoothstep(t) = t * t * (3 - 2 * t)   # for t clamped to [0, 1]
smoothstep_between(edge0, edge1, x):
    t = clamp((x - edge0) / (edge1 - edge0), 0, 1)
    return t * t * (3 - 2 * t)
```

For Points of Interest (`edge0 = far = 60`, `edge1 = near = 24`):
- `distance >= 60 px` -> `weight = 0.0` -> offset `0.0 px`
- `distance = 40 px` -> `t = (40 - 60) / (24 - 60) = 0.5556` -> `weight = 0.5830` -> `40 * 0.5830 * 0.6 = 13.99 px` (~`14.0 px`)
- `distance = 24 px` -> `weight = 1.0` -> `24 * 1.0 * 0.6 = 14.4 px`

### 3. Unity Cinemachine 3 Damping Conversion

Cinemachine's `Damping` is a decay time constant (time to cover ~99% of the gap, `ln(100) ≈ 4.60517`), not a per-second rate:

```text
cinemachine_damping = 4.605 / rate
```

| Rate (`/s`) | Cinemachine Damping | Mode |
| :--- | :--- | :--- |
| `2.6` | `1.7712` | Smooth |
| `3.5` | `1.3158` | Points of Interest |
| `4.0` | `1.1513` | Two Targets (Group Framing) |
| `8.0` | `0.5756` | Aim Offset |

## Scaling from Baseline (128 x 128 px)

Multiply every pixel distance by `scale_x = view_width / 128` (or `scale_y = view_height / 128` for vertical dead zone / room height). Rates (`/s`), durations (`0.55 s`), and ratios (`0.45`, `0.6`, drag margins) stay constant across resolutions!

| Parameter | Baseline (128x128) | 320x180 (16:9 pixel) | 640x360 (HD pixel) | 1920x1080 (Full HD) |
| :--- | :--- | :--- | :--- | :--- |
| Dead zone half-X (`22/128`) | `22.0 px` | `55.0 px` | `110.0 px` | `330.0 px` |
| Dead zone half-Y (`18/128`) | `18.0 px` | `25.3 px` | `50.6 px` | `151.9 px` |
| Look-ahead lead (`32/128`) | `32.0 px` | `80.0 px` | `160.0 px` | `480.0 px` |
| POI near (`24/128`) | `24.0 px` | `60.0 px` | `120.0 px` | `360.0 px` |
| POI far (`60/128`) | `60.0 px` | `150.0 px` | `300.0 px` | `900.0 px` |
| Two-target padding (`104/128`) | `104.0 px` | `260.0 px` | `520.0 px` | `1560.0 px` |
| Two-target min view (`1.0x`) | `128.0 px` | `320.0 px` | `640.0 px` | `1920.0 px` |
| Two-target max view (`1.875x`) | `240.0 px` | `600.0 px` | `1200.0 px` | `3600.0 px` |

Use `scripts/scale_camera_params.py` to compute exact values for any custom resolution and Unity PPU.
