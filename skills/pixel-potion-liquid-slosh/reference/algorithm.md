# Algorithm and numbers

Measured on bottles ~27 × 46 px, mask 466 px, 60 ticks/s. All lean numbers are in
pixels per second² of bottle movement — scale `LEAN_ACCEL` with pixel size.

## Constants

| Constant | Value | Meaning |
|---|---|---|
| fill | e.g. 0.60 | fraction of mask; 0.60 × 466 = 280 px |
| TILT_HZ | 1.55 | lean spring frequency |
| TILT_DAMP | 0.11 | lean damping ratio (settles a 10° bump in ~1.2 s) |
| LEAN_ACCEL | 2600 px/s² | sideways accel that leans the surface 45° |
| MAX_TILT | 0.85 rad | soft limit ~49°: `tanh(lean/0.85)*0.85`, then `tan()` |
| BOB_HZ | 3.1 | bounce spring frequency |
| BOB_DAMP | 0.10 | bounce damping |
| BOB_PUSH | 0.2 | `-ay * 0.2` pushes the middle (y down) |
| SUBSTEPS | 4 | spring integration substeps per tick |
| FLAT_LEAN_PX | 0.55 | `|tan(lean)| * half_w < 0.55` → draw flat |
| FLAT_BOB_PX | 0.5 | `|bounce| < 0.5` → drop bounce |
| SEARCH_STEPS | 24 | binary-search halvings for fill height |

## Per tick (dt = 1/60)

```
vel  = (pos - last_pos) / dt          # pos in art pixels
acc  = (vel - last_vel) / dt
kt = (2π·1.55)² ; ct = 2·0.11·√kt
kb = (2π·3.1)²  ; cb = 2·0.10·√kb
repeat 4×, h = dt/4:
    lean_speed += (kt·(acc.x/2600 − lean) − ct·lean_speed)·h
    lean     += lean_speed·h
    bob_speed += (−kb·bob − cb·bob_speed − acc.y·0.2)·h
    bob      += bob_speed·h
```

Spring state must live on the potion, fed by position only — drag code needs
no changes.

## Liquid mask and fill line

- Mask = interior pixels, 4-neighbour-eroded 1 px (a pixel stays only if up, down,
  left, right are inside too), cork removed. Bottle never rotates.
- `shape(p) = k·(p.x − mid_x) + b·cos(π·(p.x − mid_x)/(half_w + 0.5))`
  where `k = tan(0.85·tanh(lean/0.85))` (0 if under flat threshold),
  `b = bob` (0 if `|bob| < 0.5`).
- Binary search height `y0` in `[-2h, +3h]` (h = bottle height), 24 halvings:
  `count(y0) = # mask pixels with p.y > y0 + shape(p)`; keep `lo` when
  `count > amount`. A flat surface only sits on whole rows, so finally pick
  whichever of `lo`, `hi` gives a count closer to `amount`.
- Liquid pixel ⟺ its center is below the line → whole-pixel decisions only,
  the surface steps column to column like hand-drawn art.

## Shading (six colors, later rules win)

1. `body` on every liquid pixel.
2. `dark` where there is no mask 1 or 2 px to the right, or 1 px below
   (2 px right band, 1 px bottom band — reads round).
3. `light` where there is no mask 1 px to the left.
4. `surface` (brightest) on liquid pixels with open glass right above (topmost
   liquid pixel of the column with mask-but-not-liquid above).
5. `back` (darker than body) on the open glass pixel right above a surface pixel —
   reads as the far side of the surface.
6. `bubble` single pixels; only on `body` pixels.
7. Bottle's white glass highlight painted back on top.

## Bubbles

6 per potion, rising 7–12 px/s from the bottom, each on its own 2.5–5.5 s loop,
drawn only on body pixels (they vanish at the surface naturally because near the
top the pixels are surface/back, not body).

## Shelf kick

On landing, neighbours get `kick(±2, 20)` — about 2 rad/s lean speed with random
sign and 20 px/s bounce speed for ~27 px bottles (less on another shelf) — plus a
1 px hop and 1 px rattle for a few frames.

## Glow

Glow stays where the potion stands on the shelf and fades in steps when picked up,
returns when set down. A glow parented to the bottle looks stuck to it.

## Pseudo code

```
setup(bottle, mask, colors, fill):
    pixels = centers (x+0.5, y+0.5) of every mask pixel
    amount = round(fill · len(pixels)); mid_x = mean x + 0.5; half_w = mask width/2

each tick (dt), pos = bottle position in art pixels:
    vel = (pos − last_pos)/dt;  acc = (vel − last_vel)/dt
    (springs as above, 4 substeps)

liquid():
    k = tan(0.85·tanh(lean/0.85)); if |k|·half_w < 0.55: k = 0
    b = bob if |bob| ≥ 0.5 else 0
    shape(p) = k·(p.x − mid_x) + b·cos(π·(p.x − mid_x)/(half_w + 0.5))
    count(y0) = # pixels p with p.y > y0 + shape(p)
    24× binary halving of y0 in [−2h, +3h] keeping count ≈ amount
    pick end (lo/hi) with count closer to amount
    return pixels with p.y > y0 + shape(p)

paint(): bottle, shading rules, bubbles, glass highlight on top
kick(a, b): lean_speed += a; bob_speed += b
```
