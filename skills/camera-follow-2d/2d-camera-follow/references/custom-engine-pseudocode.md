# Engine-Agnostic 2D Follow Camera Pseudocode

Run `camera_tick(dt)` **after** the player position updates in the same simulation step.
All constants below assume a `128 x 128 px` view; scale pixel constants by `view_width / 128` (and vertical constants by `view_height / 128`).

```text
ease(rate, dt) = 1 if rate <= 0 else 1 - exp(-rate * dt)     # same feel at any frame rate

camera_tick(dt), with p = player position and cam = camera position:

    LOCKED      cam = p
    SMOOTH      cam += (p - cam) * ease(2.6, dt)
    DEAD_ZONE   cam = p + clamp(cam - p, -half_zone, +half_zone)      # half_zone = (22, 18)
    ROOMS       centre = (floor(p / room) + 0.5) * room
                when centre changes: remember cam as the start, restart the timer
                cam = lerp(start, centre, smoothstep(0, 1, timer / 0.55))   # 0 s = cut
    LOOK_AHEAD  lead += (direction of this step's movement * 32 - lead) * ease(3.4, dt)
                cam = p + lead
    POINTS      offset = sum over points closer than 60 px of
                         (point - p) * 0.6 * (1 - smoothstep(24, 60, distance))
                cam += (p + offset - cam) * ease(3.5, dt)
    AIM         goal = p + (aim - p) * 0.45
                cam += (goal - cam) * ease(8.0, dt)
    TWO_TARGETS gap = |second - p|, per axis
                need = clamp(max(gap.x + 104, (gap.y + 104) * aspect), 128, 240)
                cam += ((p + second) / 2 - cam) * ease(4.5, dt)
                view_width += (need - view_width) * ease(3.5, dt)

    remember p as the previous position
```

Snap `cam` to whole game pixels only when drawing; keep the unrounded value for the next tick.
