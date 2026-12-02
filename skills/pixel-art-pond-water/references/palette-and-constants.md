# Palette, Constants, and Scaling Reference

Reference numbers were tuned and verified on a pond approximately `136 x 60 px` inside a `320 x 180` game with a `3/4 top-down` camera.

## Default 10-Tone Palette

Always preserve the user's existing water colors if their project already has a water palette. Use this palette as the default fallback when starting fresh:

| Tone | Role | Hex | RGB |
| :--- | :--- | :--- | :--- |
| `0` | Water darkest shadow / contact / pad shadow | `#1d3a44` | `(29, 58, 68)` |
| `1` | Deep water / mid tree reflection | `#24505a` | `(36, 80, 90)` |
| `2` | Base water / light tree reflection | `#2e6468` | `(46, 100, 104)` |
| `3` | Shore rim / mid sky zone | `#3f8484` | `(63, 132, 132)` |
| `4` | Near sky zone | `#5d9fa6` | `(93, 159, 166)` |
| `5` | Shore lapping / contact / ripple tail / glint ends / leaf wake | `#6fb3a8` | `(111, 179, 168)` |
| `6` | Bright ripple ring / glint core | `#c4ece2` | `(196, 236, 226)` |
| `7` | Shallow water over mud (near & side shore) | `#5a9384` | `(90, 147, 132)` |
| `8` | Back bank mirrored mud | `#2c3b36` | `(44, 59, 54)` |
| `9` | Back bank mirrored grass | `#2d5246` | `(45, 82, 70)` |

## Luminance and Ground Dimming

- Luminance: `brightness = 0.3 * R + 0.59 * G + 0.11 * B` on `0..255`.
- Damp ground: dry pixels touching the near/side shore (`y > mid_y - 6`) multiplied by `0.82`.

## Loop Timing

- Loop duration: `LOOP = 5.0` seconds.
- Phase helper: `phase(t, cycles) = 2 * pi * cycles * t / LOOP`.
- Rule: `cycles` must always be a whole integer (`1, 2, ...`) so `frame(t) == frame(t + LOOP)` with zero seam.

## Scaling Rules Across Pond Sizes

- **Scale proportionally with pond height (front-to-back):**
  - `sky_row_1`: `round(pond_height * 14 / 60)` (~1/4 of pond height; `14` on 60 px pond).
  - `sky_row_2`: `round(pond_height * 28 / 60)` (~1/2 of pond height; `28` on 60 px pond).
- **Keep fixed in native pixels:**
  - Depth blur `sigma = 2 px`, rim `< 3 px`, deep `> 7 px`.
  - Reflection squash `0.55`, wobble `0 px` (`r < 3`), `1 px` (`r < 30`), `2 px` (`r >= 30`).
  - Lapping distance `2 px` stepping to `3 px`; 5x5 dry-area closing; `2 px` exclusion around solid pieces.
  - Back bank mirror rows `1, 2, 3, 4, 6`.
  - Ripple radii `(1,0), (2,1), (4,2), (6,3), (8,4)`; glint widths `1, 3, 5, 4(split), 2(ends)` px.
  - Lily pad bob `1 px` downward with `1 px` tone-0 shadow below.
