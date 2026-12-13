# Timing, Math, and Scaling Reference

All baseline numbers below assume **60 ticks/s** (`dt = 1/60`) and a **32 px tall enemy sprite** with its origin at the **bottom-center (feet)**.

## Scaling Rule

When adapting to a sprite of height `H` pixels:

- Compute `scale = H / 32.0`.
- Multiply all pixel distances, speeds (`px/s`), accelerations (`px/s^2`), cell sizes, and offsets by `scale`.
- Keep all **durations** (seconds), **angles** (degrees), **opacities**, and **normalized shader thresholds** unchanged.

## Tick Quantization (Epsilon Rule)

Floating-point division causes `4 / 60` (`0.0666666...`) divided by `1 / 60` to fall just below `4.0` (e.g. `3.9999999`), making `int(...)` return `3` instead of `4`.

Always use:

```text
steps(t, size) = int(t / size + 1e-6)
tick(t)        = int(t * 60.0 + 1e-6)
```

## Kill Hit-Stop Preamble

Before the death effect begins, the killing blow itself lands:

- Freeze time for **9 ticks** (0.15 s at 60 Hz) showing the **hurt pose** frame.
- Push sprite back **1 px** (`1 * scale`) along hit direction.
- Render pure white (`flash = 1.0`) for the first **3 ticks** (0.05 s), then normal color for the remaining 6 ticks.
- When freeze ends, run game time at **0.5x speed for 0.2 s** (stretching the first 0.1 s of the death effect).
- Start the death effect at the exact moment the freeze ends. Skip any part of this preamble that the host game already implements.

---

## Style 1: Custom Death Animation (`ANIMATION`)

- **Frame duration:** `frame_time = 0.075 s` (~13.3 fps).
- **Frame index:** `frame = min(first_frame + steps(age, frame_time), last_frame)`.
  - For an 8-frame animation (e.g. frames 4..11), the last frame is reached at `7 * 0.075 = 0.525 s` (0.53 s at 60 Hz).
- **Landing dust:** Spawn small dust puffs on the frame the body hits the floor.
- **Lie duration:** Body stays at full opacity until `lie_time = 0.92 s`.
- **Fade duration:** Linearly fades over `fade_time = 0.26 s`:
  `alpha = 1.0 - clamp((age - lie_time) / fade_time, 0.0, 1.0)`.
- **Done:** `alpha <= 0.0` (at `0.92 + 0.26 = 1.18 s`).

---

## Style 2: Flash and Poof (`POOF`)

- **Blink phase:** `blink_time = 0.36 s` (22 ticks).
  - Pattern: **4 ticks white, 4 ticks normal** (`tick(age) // 4 % 2 == 0`).
  - Produces **3 white blinks** (ticks 0-3, 8-11, 16-19; normal on 4-7, 12-15, 20-21).
  - Hide enemy sprite when `age >= blink_time`.
- **Smoke puff phase:** `smoke_time = 0.62 s` starting at `t_puff = age - blink_time`.
  - **7 round blobs**, each with a **1 px outline** (`round(1 * scale)`), drawn back-to-front so overlapping lumps read clearly.
  - **Pop-in:** Blobs expand to full radius during the first **18%** of `smoke_time` (`0.1116 s`).
  - **Drift:** Blobs drift upward by **7 px** (`7 * scale`) over the puff lifetime.
  - **Staggered shrink:** Each blob starts shrinking at a staggered normalized time and disappears one by one, making it read as dissipating smoke rather than a shrinking white circle.
- **Done:** `age >= blink_time + smoke_time` (`0.98 s`).

---

## Style 3: Knockdown (`KNOCKDOWN`)

- **Tipping steps:** `tip_angles = [15.0, 35.0, 60.0, 90.0]` degrees, `tip_step = 0.05 s` (3 ticks per step).
  - Step 0 (ticks 0-2): 15 deg
  - Step 1 (ticks 3-5): 35 deg
  - Step 2 (ticks 6-8): 60 deg
  - Step 3+ (tick 9+): 90 deg (flat)
- **Center rotation + floor grounding:**
  - Rotate around the sprite's visual center `(w, h)`.
  - Compute half vertical extent of the rotated bounding box:
    `a = deg_to_rad(angle)`
    `half_y = abs(w / 2.0 * sin(a)) + abs(h / 2.0 * cos(a))`
  - **Bounce:** `lift = 1.0 * scale` during step 3 only (ticks 9-11, first 3 ticks flat), else `0.0`.
  - **Flat sink:** `sink = 3.0 * scale` for `step >= 3` (tucks protruding ears/helmets/limbs below the floor's front edge for weight), else `0.0`.
  - Place sprite center at `center_y = floor_y - half_y + sink - lift`.
  - Spawn landing dust on entering step 3 (`dust_time ~ 0.25 s`).
- **Blink out:**
  - Starts at `knock_blink = 0.60 s` (tick 36).
  - Pattern: **4 ticks off, 4 ticks on** (`blink_off = (age >= knock_blink) and (tick(age - knock_blink) // 4 % 2 == 1)`).
  - At 60 Hz, `knock_blink = 0.60 s` is tick 36; ticks 36-39 are visible, and **tick 40** (`0.6667 s`) is the first hidden tick.
- **Sprite gone:** `knock_gone = 1.04 s`.
- **Done:** `age >= knock_gone` (and landing dust finished).

---

## Style 4: Dissolve (`DISSOLVE`)

- **Per-pixel dissolve field `v` in `[0, 1]`:**
  - `p = floor(UV / TEXTURE_PIXEL_SIZE)` (integer pixel coordinates).
  - Blocky noise (3 px cells + fine grain):
    `n = 0.85 * hash01(p / 3 + (17, 31)) + 0.15 * hash01(p)`
  - Normalized distance from `hit` pixel across opaque pixels `[dmin, dmax]`:
    `d_norm = (distance(p, hit) - dmin) / max(dmax - dmin, 1e-5)`
  - Combined value:
    `v = 0.3 * n + 0.7 * d_norm`
- **Threshold sweep:**
  - Sweeps from `-0.12` to `1.12` (span `1.24`) over `dissolve_time = 0.38 s`:
    `threshold = (age / dissolve_time) * 1.24 - 0.12`
  - Discard pixel if `v <= threshold`.
- **Bright edge bands (pixels just above threshold):**
  - Outer band (`v <= threshold + 0.035`): pure white `#FFFFFF` (or enemy highlight color; avoid orange unless fire damage).
  - Inner band (`v <= threshold + 0.075`): light gray `#C8C8C8` (0.04 width above outer band).
- **Embers:**
  - Approximately **1 in 14** opaque pixels spawns a 1 px ember at the exact time `t_spawn` when `threshold` reaches its `v`.
  - Rise speed: **12 to 24 px/s** (`* scale`) with slight horizontal drift.
  - Lifetime: **0.30 to 0.55 s** per ember.
- **Done:** Body invisible (`threshold >= 1.12`, at `0.38 s`) AND all embers expired.

---

## Style 5: Sink Through the Floor (`SINK`)

- **Ballistic hop and fall:**
  - Initial upward velocity: `hop_speed = 150.0 * scale` px/s.
  - Downward gravity: `sink_gravity = 1400.0 * scale` px/s^2.
  - Vertical offset from standing Y:
    `drop = round(-hop_speed * age + 0.5 * sink_gravity * age^2)`
  - Peak hop height: `hop_speed^2 / (2 * sink_gravity) = 8.036 px` (~8 px) at `t_peak = 0.107 s` (~0.1 s).
- **Floor clipping:**
  - Clip every fragment with `world_y >= floor_y` in world/global coordinates (NEVER UV coordinates).
  - For a sprite with visible height `35 px` from top opaque row to floor, `drop >= 35` occurs at `~0.37 s`.
- **Side dust puffs:** Spawn two small dust puffs at the enemy's left and right edges when it crosses downward past `floor_y` (`age >= 2 * hop_speed / sink_gravity = 0.214 s`).
- **Done:** Sprite fully below floor (`drop >= visible_height`) AND side dust puffs finished.

---

## Style 6: Ghost (`GHOST`)

- **Tint phase:** `ghost_tint_time = 0.06 s` (4 ticks).
  - `k = min(age / ghost_tint_time, 1.0)`
  - Luminance-preserving pale blue tint:
    `lum = dot(rgb, vec3(0.299, 0.587, 0.114))`
    `ghost_rgb = vec3(110, 150, 190) / 255.0 + lum * vec3(0.55, 0.45, 0.30)`
    `out_rgb = mix(rgb, ghost_rgb, k)`
  - Opacity transitions from `1.0` to `0.6` (`1.0 - 0.4 * k`).
- **Rise and fade phase:** `ghost_rise_time = 0.42 s`, `ghost_height = 34.0 * scale` px.
  - `v = clamp((age - ghost_tint_time) / ghost_rise_time, 0.0, 1.0)`
  - Accelerating upward motion: `y_offset = -round(ghost_height * pow(v, 1.6))`
  - Accelerating fade: `alpha = (1.0 - 0.4 * k) * (1.0 - pow(v, 1.3))`
- **Done:** `v >= 1.0` (at `0.06 + 0.42 = 0.48 s`).
