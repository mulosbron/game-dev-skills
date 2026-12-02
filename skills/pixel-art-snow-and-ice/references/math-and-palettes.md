# Math, Palettes, and Formulas Reference

Tested baseline: `320 x 180` scene (`57,600` pixels), 3/4 top-down pixel art. Keep spatial radii and depths in pixels; scale seed counts proportionally to `ground_area / 57600.0`.

## 1. Luminance and Tone Mapping

- Integer brightness: `B = 30 * R + 59 * G + 11 * B_ch` (`0` to `25,500`)
- Normalized brightness: `b = B / 100.0` (`0.0` to `255.0`)
- Tone index:
  ```
  tone = floor(clamp((B - lo) / (hi - lo) * 5.0, 0.0, 4.999))
  ```
  - Ground percentiles: `lo = 5th`, `hi = 97th` of valid ground pixels.
  - Sprite percentiles: `lo = 10th`, `hi = 95th` of opaque sprite pixels.

## 2. Palettes (Dark to Light)

### Snow Palette (5 tones)
| Index | Hex | RGB (0..255) | Normalized vec3 |
| --- | --- | --- | --- |
| 0 | `#546088` | `(84, 96, 136)` | `(0.329, 0.376, 0.533)` |
| 1 | `#8090ba` | `(128, 144, 186)` | `(0.502, 0.565, 0.729)` |
| 2 | `#b8c6e4` | `(184, 198, 228)` | `(0.722, 0.776, 0.894)` |
| 3 | `#e2e9f7` | `(226, 233, 247)` | `(0.886, 0.914, 0.969)` |
| 4 | `#f8faff` | `(248, 250, 255)` | `(0.973, 0.980, 1.000)` |

### Ice Palette (5 tones)
| Index | Hex | RGB (0..255) | Normalized vec3 |
| --- | --- | --- | --- |
| 0 | `#426280` | `(66, 98, 128)` | `(0.259, 0.384, 0.502)` |
| 1 | `#6890ac` | `(104, 144, 172)` | `(0.408, 0.565, 0.675)` |
| 2 | `#92bace` | `(146, 186, 206)` | `(0.573, 0.729, 0.808)` |
| 3 | `#bedce9` | `(190, 220, 233)` | `(0.745, 0.863, 0.914)` |
| 4 | `#eaf6fb` | `(234, 246, 251)` | `(0.918, 0.965, 0.984)` |

### Snowfall Layer Colors
- Far (150 flakes, 24 px/s, 1 px): `#cdd6e8`
- Mid (105 flakes, 34 px/s, 1 px): `#f0f4fc`
- Near (40 flakes, 48 px/s, 2 px): `#ffffff`

## 3. Winter Light and Shadow Grading

Let `k` ramp smoothly from `0.0` to `1.0` through `0.12, 0.38, 0.62, 0.86` at the 4 ground stages and `1.0` at `1.5` s after stage 4:

```
grey = vec3(c.r * 0.30 + c.g * 0.59 + c.b * 0.11)
cooled = (c * (1.0 - 0.35 * k) + grey * (0.35 * k)) * vec3(1.0 - 0.12 * k, 1.0 - 0.05 * k, 1.0 + 0.10 * k)
```

- Ground uses `k`.
- Sprites / props use `0.8 * k`.
- Cast shadow multiply color lerps from summer `(0.56, 0.62, 0.74)` to winter `(0.66, 0.74, 0.92)`.

## 4. Seeded Deterministic Hash

Use a pure integer hash of `(x, y, seed)` for all randomness so results match across runs and engines:

```python
def hash2d(x: int, y: int, seed: int = 0) -> float:
    h = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = (h ^ (h >> 16)) & 0xFFFFFFFF
    return h / 4294967296.0
```
