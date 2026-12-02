# Acceptance tests

The Python port `scripts/liquid_sim.py` runs these checks headlessly and prints
PASS/FAIL; expected values below are the published, tested Godot 4.6 results.

## 1. Amount conservation

Count liquid pixels **every tick of the test drag**: never more than 1 px off the
target while the surface moves; a couple of pixels (one row) off when flat is
acceptable — a flat surface can only sit on whole rows.

Reference flasks: red round flask 466 px mask, 60% fill = 280 px (≤ 1 px off while
moving, 2 px flat); violet conical flask 269 px target (≤ 1 px moving, 7 px flat).

## 2. The test drag

Offsets in px from the rest spot, smootherstep `6u⁵ − 15u⁴ + 10u³` between keys:

| t (s) | offset |
|---|---|
| ≤ 0.30 | rest (0, 0) |
| 0.58 | (−23, −17) |
| 0.94 | (12, −20) |
| 1.10 | (5, −19) |
| 1.10–1.95 | hold (5, −19) |
| 2.20 | (0, 0) — ease-in `u²`, lands at ~150 px/s |

**Expect:**
- The surface leans **40° or more** (measured 44°, 14 px side to side).
- Set down: the middle bounces **at least 1 px** (measured 1.44 px) and the surface
  is flat for good within ~**1.5 s** of landing (measured 1.50 s).
- Held at (5, −19) instead: after 1.10 s the surface changes side **about 10
  times** (measured 10) and is flat for good about **3 s later** (measured 2.95 s).

## 3. Kick

`kick(2, 20)` on a resting bottle of this size: leans up to about **10°** (measured
9.9°), flat again in about **1.2 s** (measured 1.18 s).

## 4. Enabled flag

With `enabled = false`: fill never moves and the potion looks like the old painted
sprite.

## 5. Cross-engine parity

The Python reference and the Godot implementation must agree on spring state,
liquid pixels and final sprite on every tick of the 6 s drag (360 ticks at 60 Hz).
Engine-specific hooks: Godot `_physics_process`; Unity `FixedUpdate` + point-filtered
`Texture2D.Apply()`; custom engine writes the sprite's pixel buffer.
