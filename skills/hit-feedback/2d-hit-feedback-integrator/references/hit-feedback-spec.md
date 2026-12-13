# 2D Hit Feedback Specification

Baseline reference: **60 ticks/second**, **320x180 px** viewport, **50-70 px** character sprites (nominal 60 px height). Scale pixel sizes proportionally to the project's sprite height, and scale tick counts proportionally if physics runs at a different rate.

## Unified Entry Point

```text
hit(attacker, target, sprite, contact_point, direction, damage, is_kill)
```

Every parameter below is configurable. Setting any effect's duration/distance/count to `0` disables that effect cleanly.

## Effect Parameters & Exact Formulas

| # | Effect | Baseline Setting | Formula / Behavior | Active Window |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **Hit stop** | `5` ticks (`9` on kill) | Freeze only `attacker` and `target`. All other effects keep running. | Ticks `1..stop` (unfreezes on `age == stop + 1`) |
| 2 | **Hit flash** | `2` frames | Pure white silhouette via shader (`mix(c.rgb, vec3(1.0), flash)`), preserving alpha. | `flash = 1` on hit frame (`age == 0`) and next frame (`age == 1`); `0` at `age == 2` |
| 3 | **Knockback** | `12.0` px over `8` ticks | Cubic ease-out `E(t) = 1 - (1 - t)^3`. Step on tick `k`: `dir * 12 * (E(k/8) - E((k-1)/8))` with wall collision. First tick covers `3.96` px. | `k = age - stop`, `1 <= k <= 8` |
| 4 | **Screen shake** | `3.0` px over `10` ticks | `amp = 3 * (1 - k / 10)^2`. `x = round(amp) * (+1 if k even else -1)`, `y = round(amp * rand(-0.6, 0.6))`. Sequence x: `3, -2, 2, -1, 1, -1, 0, 0, 0, 0`. | Starts on hit (`k = 0`), resets to `(0, 0)` at `k == 10` |
| 5 | **Particles** | `10` drops (`28` on kill) | One-shot burst at `contact_point` toward `(-dir.x, -dir.y - 0.27)` normalized. Fan: `140` deg (`spread = 70`) normal, `360` deg (`spread = 180`) on kill. Speed `90-200` px/s, damping `600-700`, gravity `(0, 150)`, size `2-3` px, lifetime `0.26` s. | Spawns at `age == stop + 1` |
| 6 | **Impact spark** | `4` frames | 4-ray star at `contact_point`. Cardinal ray lengths `[5, 9, 7, 3]` px, diagonal rays `0.5 * n`, 3x3 white center square. | Drawn while `age < 4` |
| 7 | **Slash trail** | `100` deg arc, `6` fade ticks | Arc centered on `attacker`, radius `dist(attacker, contact_point)`, ending at `contact_point`. Holds full during freeze, shrinks from tail over `6` ticks (`fade = max(age - stop, 0) / 6`). | Drawn while `age < stop + 6` |
| 8 | **Damage number** | `46` ticks | `h = min(age / 10, 1.0)`. `rise = 8 * (1 - (1 - h)^2) + (2 * sin(PI * h) if h < 1 else 0) + age * 0.08`. Rounded to whole px (`9` px at tick `10`). Visible when `age < 40 or age % 2 == 0` (hidden on ticks `41, 43, 45`). Yellow on kill. | Alive for `46` ticks |
| 9 | **Killing blow** | `0.3` time scale, `12` ticks | Sets slow motion after freeze ends (`age == stop + 1`), restores `1.0` at `age == stop + 1 + 12`. Treat as starting values. | `12` ticks post-freeze |

## Tick Timeline Summary (Normal Hit, `stop = 5`)

- **Tick 0 (contact)**: Freeze both fighters, `flash = 1`, shake `k = 0` (`x = +3`), spawn damage number, draw spark frame 0 and full slash trail.
- **Tick 1**: Fighters skipped (1/5), `flash = 1`, shake `k = 1` (`x = -2`), spark frame 1.
- **Tick 2**: Fighters skipped (2/5), `flash = 0`, shake `k = 2` (`x = +2`), spark frame 2.
- **Tick 3**: Fighters skipped (3/5), shake `k = 3` (`x = -1`), spark frame 3.
- **Tick 4**: Fighters skipped (4/5), shake `k = 4` (`x = +1`), spark ends.
- **Tick 5**: Fighters skipped (5/5), shake `k = 5` (`x = -1`).
- **Tick 6 (`stop + 1`)**: Unfreeze fighters, burst 10 particles, knockback step 1 (`3.96` px), slash trail starts shrinking (`1/6`), shake `k = 6` (`x = 0`).
- **Tick 10**: Camera shake ends and resets to `(0, 0)`. Damage number reaches `+9` px rise.
- **Tick 11**: Slash trail finishes fading.
- **Tick 13**: Knockback completes (`12.0` px total).
- **Ticks 41, 43, 45**: Damage number blinks off.
- **Tick 46**: Damage number removed.
