# Boids Parameters & Mathematical Reference

Reference coordinate system: **Art pixels**, `y` pointing **down**, fixed **60 Hz** (`dt = 1/60`), designed for **10 px birds** and **11 px fish** in a **384 x 216** viewport inside a **480 x 268** scene (`x: 20..404`, `y: 30..246`, water surface at `y = 173`).

---

## 1. Exact Equations

### Reynolds Steering Helper
```text
cap(vec, max_len):
    l = length(vec)
    return vec * (max_len / l) if l > max_len else vec

steer(i, dir, target_speed):
    desired = (dir / max(length(dir), 1e-9)) * target_speed
    return cap(desired - v[i], acc)
```

### Three Neighbor Rules
For each agent `i`, iterate over all other agents `j != i`:
- `d = p[i] - p[j]`, `d2 = d.x^2 + d.y^2`
- If `d2 < radius^2`:
  - `cnt += 1`
  - `heading += v[j]`
  - `middle += p[j]`
- If `d2 < (sep_radius * space[i])^2` (guard `d2 > 1e-9`):
  - `close = true`
  - `away += d / d2`  *(direction `d / sqrt(d2)` weighted by `1 / sqrt(d2)` = `d / d2`)*

Resulting forces:
- Separation: `if close: f += w_sep * steer(i, away, vmax)`
- Alignment: `if cnt > 0: f += w_ali * steer(i, heading, vmax)`
- Cohesion: `if cnt > 0: f += w_coh * steer(i, middle / cnt - p[i], vmax)`

### Pendulum Goal & Wobble
Let `w = 2 * pi / period`, `u = w * fposmod(t - lag[i], period)`, `c = cos(u)`, `s = sin(u)`:
- Wobble phase: `wob = 2 * pi * wob_k[i] * fposmod(t, 12.0) / 12.0`
- Goal position:
  - `gx = cx + A * c + wander * sin(wob + wob_px[i])`
  - `gy = cy + B * s - C * c^2 + wander * sin(wob + wob_py[i])`
- Goal velocity (analytical derivative, **wobble excluded**):
  - `gvx = -A * s * w`
  - `gvy = (B * c + 2 * C * c * s) * w`
- Slack pull:
  - `to = (gx - px[i], gy - py[i])`
  - `gd = length(to)`
  - `pull = max(gd - slack, 0) * 1.5 / max(gd, 1e-9)`
  - `want = cap(gv + to * pull, vmax)`
  - `f += w_goal * cap(want - v[i], acc)`

### Soft Walls
Push starts `margin` px inside the boundary, equals `1x` at the boundary, and ramps up to `3x` outside:
- Max-boundary wall (e.g., floor `y <= wall_y` or right edge `x <= wall_x`):
  `push = -w_walls * acc * clamp((coord - (wall - margin)) / margin, 0, 3)`
- Min-boundary wall (e.g., water surface `y >= wall_y` or left edge `x >= wall_x`):
  `push = +w_walls * acc * clamp(((wall + margin) - coord) / margin, 0, 3)`

### Oval Threat Flee (Fish)
Given threat point `(tx, ty)`:
- `dx = px[i] - tx`, `dy = py[i] - ty`
- `oval_dist = sqrt(dx^2 + (0.75 * dy)^2)`
- If `oval_dist < 40`:
  - `scared[i] = true`
  - `away_unit = (dx, dy) / max(sqrt(dx^2 + dy^2), 1e-9)`
  - `f += w_flee * steer(i, away_unit + (0, 0.6), vmax * 1.5)`

### Force Cap & Two-Pass Integration
- `force[i] = cap(f, 2 * acc)` (stored for all `i` before moving anyone)
- Then for all `i`:
  - `v[i] += force[i] * dt`
  - `max_speed = top[i] * (1.4 if scared[i] else 1.0)`
  - `v[i] = unit(v[i]) * clamp(length(v[i]), vmin, max_speed)`
  - `p[i] += v[i] * dt`

The Godot and Python adapters also resolve close contacts after integration while
separation is enabled. Pairs closer than one tenth of `sep_radius` each move half
the missing distance along their separation normal, up to three passes per tick.
Velocities stay unchanged by contact correction.

---

## 2. Facing & Pitch Hysteresis

- **Facing** (`+1` right, `-1` left):
  - Decrement `hold_ticks` if `> 0`.
  - If `hold_ticks == 0` and `vx * facing < -6.0`:
    - `facing = -facing`
    - `hold_ticks = 12`
- While a flip is blocked by the hold, the Godot and Python adapters cap opposite-facing horizontal speed at `20 px/s` (scaled with the flip threshold) and transfer the excess to the vertical component without changing total speed.
- **Pitch** (discrete angles `-15°`, `0°`, `+15°`):
  - Compute heading angle `theta` relative to facing direction: `theta = atan2(vy, abs(vx))` in degrees (positive = nose down in y-down coords, negative = nose up).
  - Halfway thresholds are `±7.5°`; hysteresis margin is `4°`:
    - From `0°`: switch to `+15°` if `theta > +11.5°`, or to `-15°` if `theta < -11.5°`.
    - From `+15°`: switch to `0°` if `theta < +3.5°` (or directly to `-15°` if `theta < -11.5°`).
    - From `-15°`: switch to `0°` if `theta > -3.5°` (or directly to `+15°` if `theta > +11.5°`).

---

## 3. Scaling Formula

When your sprite size `S` differs from the reference (`S_ref = 10` for birds, `11` for fish), let `k = S / S_ref`:
- **Scale by `k`**: `radius`, `sep_radius`, `vmin`, `vmax`, `acc`, `slack`, `A`, `B`, `C`, `wander`, `margin`, `flee_radius`, `flip_vx_threshold` (`6 * k`).
- **Keep unchanged**: `count`, all rule weights (`w_sep`, `w_ali`, `w_coh`, `w_goal`, `w_walls`, `w_flee`), `period`, `lag_L`, `wob_k`, `hold_ticks`, pitch angle thresholds (`-15°/0°/+15°`, `4°` hysteresis), and warm-up duration (`18 s`).
- **Scene-dependent**: `cx`, `cy`, and soft-wall box coordinates must be placed inside your own scene's open sky/water coordinates.
