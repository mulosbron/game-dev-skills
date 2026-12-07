# Health Bar Math, Timings, and Pseudocode

All times are in seconds since the hit or heal, counted from the first frame after the event. Initialize `since_hit` and `since_heal` to a large value (e.g., `999.0`) so no animations run on startup.

## Helper Function

```text
smoothstep(u):
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)
```

## Settings Table

Every trick can be disabled cleanly by setting its control parameter to `0` (or `false`).

| Setting | Default | Off Value | Notes |
| --- | --- | --- | --- |
| `max_hp` | `100.0` | - | Player maximum health |
| `drain_time` | `0.5` s | `0.0` | Ignored automatically when `trail_time > 0` |
| `trail_hold` | `0.2` s | `0.0` | Pause before pale damage chunk shrinks |
| `trail_time` | `0.25` s | `0.0` | Total trail duration = `0.45` s (`0.2 + 0.25`) |
| `shake_time` | `0.3` s | `0.0` | Duration of hit shake |
| `shake_px` | `28.0` px | `0.0` | Calibrated for `1160 px` wide bar; scale as `28.0 * (bar_width / 1160.0)` |
| `flash_time` | `0.07` s | `0.0` | Covers first 4 frames at 60 fps (`< 0.07` s) |
| `heal_delay` | `0.15` s | `0.0` | Pause before fill grows into white heal chunk |
| `heal_time` | `0.5` s | `0.0` | Total heal duration = `0.65` s (`0.15 + 0.5`) |
| `use_health_color` | `true` | `false` | Green -> yellow -> red color ramp |
| `low_hp_at` | `0.25` | `0.0` | Bar fraction threshold for low HP pulse |
| `pulse_hz` | `2.5` Hz | `0.0` | Peak every `0.4` s (`24` frames at 60 fps) |
| `sliver_hp` | `40.0` | `0.0` | Real HP compressed into the last sliver |
| `sliver_width` | `0.10` | `0.0` | Bar fraction reserved for `sliver_hp` |

## Formulas

### 1. Sliver Mapping (`bar_fraction`)

Maps real `hp` in `[0, max_hp]` to bar fraction in `[0, 1]`.

- If `sliver_width <= 0` or `sliver_hp <= 0`: `hp / max_hp`
- If `hp < sliver_hp`: `(hp / sliver_hp) * sliver_width`
- Else: `sliver_width + ((hp - sliver_hp) / (max_hp - sliver_hp)) * (1 - sliver_width)`

With `max_hp = 100`, `sliver_hp = 40`, `sliver_width = 0.10`:

- `100 HP` -> `100%`
- `70 HP` -> `55%`
- `40 HP` -> `10%`
- `10 HP` -> `2.5%`

### 2. Smooth Drain (when `trail_time <= 0`)

- `u = min(since_hit / drain_time, 1.0)`
- `fill = lerp(from, target, 1.0 - (1.0 - u)^1.4)`
- Halfway (`0.25 s`) from `100%` to `70%`: `1 - 0.5^1.4 = 0.621`, giving `100 - 30 * 0.621 = 81.4%`.

### 3. Damage Trail

- Fill snaps immediately to `target`.
- `c = smoothstep((since_hit - trail_hold) / trail_time)`
- `trail = max(lerp(trail_from, fill, c), fill)`

### 4. Shake and Flash

- Decay: `d = (1.0 - since_hit / shake_time)^1.5`
- Horizontal offset: `shake_px * d * cos(since_hit * 2 * pi * 12)`
- Vertical offset: `(shake_px / 3.0) * d * sin(since_hit * 2 * pi * 9)`
- At 60 fps on a `1160 px` bar, peak actual horizontal displacement is about `19 px`.
- Flash: fill renders solid white while `since_hit < flash_time` (`0.07 s`, frames 1..4 at 60 fps).

### 5. Heal Trail

- `heal_to` jumps to `bar_fraction(hp)` immediately on `heal()`.
- `h = smoothstep((since_heal - heal_delay) / heal_time)`
- `fill = lerp(from, target, h)`
- Active when `since_heal < since_hit` and `heal_time > 0`.

### 6. Color by Health

Let `p = fill * 100.0` (fill in percent). Never blend green directly to red.

- Above `50%`: `green`
- `50%` down to `25%`: `lerp(green, yellow, smoothstep((50.0 - p) / 6.0))` (reaches pure yellow by `44%`)
- Below `25%`: `lerp(yellow, red, smoothstep((25.0 - p) / 6.0))` (reaches pure red by `19%`)

### 7. Low HP Warning Pulse

Active only when `low_hp_at > 0`, `fill < low_hp_at`, and `hp > 0`:

- On the first qualifying frame, set `low_time = 0.0`; on subsequent frames, `low_time += dt`.
- `pulse = smoothstep(low_time / 0.15) * (0.5 - 0.5 * cos(low_time * 2 * pi * 2.5))`
- First peak occurs at `0.2 s` (`12` frames after entering low HP), then every `0.4 s` (`24` frames).
- When `fill >= low_hp_at` or `hp <= 0`: reset `low_time = -1.0` and `pulse = 0.0`.

## Default RGB Palette

Use these colors if the game has no existing bar palette (frame thickness `8 px` on a `134 px` tall bar):

| Element | RGB (0-255) | Normalized (0-1) |
| --- | --- | --- |
| Frame | `(22, 14, 26)` | `(0.086, 0.055, 0.102)` |
| Empty | `(58, 28, 40)` | `(0.227, 0.110, 0.157)` |
| Fill (default red) | `(228, 52, 60)` | `(0.894, 0.204, 0.235)` |
| Green (> 50%) | `(84, 196, 84)` | `(0.329, 0.769, 0.329)` |
| Yellow (25-50%) | `(242, 184, 52)` | `(0.949, 0.722, 0.204)` |
| Damage trail | `(255, 236, 186)` | `(1.000, 0.925, 0.729)` |
| Heal chunk | `(250, 250, 246)` | `(0.980, 0.980, 0.965)` |
| Flash white | `(255, 255, 255)` | `(1.000, 1.000, 1.000)` |
| Pulse frame target | `(255, 64, 72)` | `(1.000, 0.251, 0.282)` (lerp by `pulse`) |
| Pulse fill target | `(255, 150, 150)` | `(1.000, 0.588, 0.588)` (lerp by `0.35 * pulse`) |

## Language-Agnostic Pseudocode

```text
bar_fraction(hp):
    h = clamp(hp, 0, max_hp)
    if sliver_width <= 0 or sliver_hp <= 0:
        return h / max_hp
    if h < sliver_hp:
        return (h / sliver_hp) * sliver_width
    return sliver_width + (h - sliver_hp) / (max_hp - sliver_hp) * (1 - sliver_width)

damage(amount):
    hp = max(hp - amount, 0)
    trail_from = trail if trail_time > 0 else fill
    from = fill
    heal_to = min(heal_to, bar_fraction(hp))
    since_hit = 0

heal(amount):
    hp = min(hp + amount, max_hp)
    from = fill
    heal_to = bar_fraction(hp)
    since_heal = 0

advance(dt):
    since_hit += dt
    since_heal += dt
    target = bar_fraction(hp)

    if since_heal < since_hit and heal_time > 0:
        fill = lerp(from, target, smoothstep((since_heal - heal_delay) / heal_time))
    else if target < fill and drain_time > 0 and trail_time <= 0:
        u = min(since_hit / drain_time, 1)
        fill = lerp(from, target, 1 - (1 - u)^1.4)
    else:
        fill = target

    if trail_time > 0:
        trail = max(lerp(trail_from, fill, smoothstep((since_hit - trail_hold) / trail_time)), fill)
    else:
        trail = fill

    heal_to = max(heal_to, fill)

    shake = (0, 0)
    if shake_time > 0 and since_hit < shake_time:
        d = (1 - since_hit / shake_time)^1.5
        shake = (
            shake_px * d * cos(since_hit * 2 * pi * 12),
            (shake_px / 3) * d * sin(since_hit * 2 * pi * 9)
        )

    if low_hp_at > 0 and fill < low_hp_at and hp > 0:
        low_time = 0 if low_time < 0 else low_time + dt
        pulse = smoothstep(low_time / 0.15) * (0.5 - 0.5 * cos(low_time * 2 * pi * pulse_hz))
    else:
        low_time = -1
        pulse = 0
```
