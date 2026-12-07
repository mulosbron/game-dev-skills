# Modes and Tuning Reference

All default numbers are calibrated for a **20 x 36 px** character. Scale spatial radii (`clear_radius`, `soft`, `hole_radius`) by `char_height / 36.0`.

## Comparison of All Looks

| Look | Mechanism | New Colors | Best For | Key Defaults (20x36 px) |
| --- | --- | --- | --- | --- |
| **Fade** | Alpha lerp | Many (3,000+ in test) | Expressing **"hiding / physically behind"** cover (trees, foliage, pillars); soft-edged / non-strict pixel art | `fade_to = 0.4` |
| **Dither** | Bayer 4x4 `discard` window | 0 | Expressing **"inside fog, mist, or a smoke screen"**; strict pixel art with full player clarity | `clear_radius = 18`, `soft = 16`, `keep = 0.0` |
| **Dithered Fade** | Bayer 4x4 `discard` with floor | 0 | Strict pixel art hiding/canopy/haze where the occluder mesh stays partially visible | `clear_radius = 18`, `soft = 16`, `keep = 0.375` (6/16) |
| **Cutout** | Hard-edge `discard` circle | 0 | **Darkness states (caves, tunnels)**, lantern/magic vision pockets, and revealing enemies/loot near player under cover | `hole_radius = 22`, `soft = 0`, `keep = 0.0` |
| **Silhouette** | Clipped flat-color copy | 1 | **Detecting targets behind solid walls via an ability or optical/sensor device**, stealth, and large structures (buildings, roofs) | Light `(118, 214, 255)` or Dark `(38, 42, 58)` |
| **Outline** | Clipped 1 px 4-neighbor edge | 1 | Minimal occlusion of art, crisp pose read | Near-white `(250, 250, 240)`, 1 px wide |
| **None** | No effect | 0 | Small trees, intentional stealth/hiding | N/A |

## Shared Timing and Cover Settings

- **Ease**: `ease_time = 0.2 s` linear in both directions (12 frames at 60 fps; 0.5 at frame 6, 1.0 at frame 12). `ease_time = 0` snaps in 1 frame.
- **Cover Grid**: `3 x 4` points (12 total) distributed evenly inside the character's bounding box relative to feet.
- **Cover Threshold**: `cover_needed = 0.25` (activates at 3/12 hidden points; stays off at 2/12).
- **Disable Guarantees**:
  - `fade_to = 1.0` -> identical to plain scene.
  - `clear_radius = 0` and `soft = 0` (even with `keep = 0.375`) -> identical to plain scene.
  - `hole_radius = 0` -> identical to plain scene.

## Bayer 4x4 Threshold Matrix

```text
 0,  8,  2, 10
12,  4, 14,  6
 3, 11,  1,  9
15,  7, 13,  5
```

Step size is `1/16 = 0.0625`. Setting `keep = 0.375` or `keep = 0.4` both keep exactly the 6 pixels per 4x4 block whose Bayer value is `< 6` (`0, 1, 2, 3, 4, 5`).
