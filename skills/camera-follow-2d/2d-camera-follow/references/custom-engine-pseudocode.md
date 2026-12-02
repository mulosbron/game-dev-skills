# Engine-Agnostic 2D Follow Camera Pseudocode

Run `camera_tick(dt)` **after** the player position updates in the same simulation step.
All constants below assume a `128 x 128 px` view; scale pixel constants by `view_width / 128` (and vertical constants by `view_height / 128`).

```text
ease_alpha(rate, dt):
    return 1.0 if rate <= 0.0 else (1.0 - exp(-rate * dt))

camera_tick(dt):
    p = player.position
    match mode:
        LOCKED:
            cam = p
        SMOOTH:
            cam += (p - cam) * ease_alpha(2.6, dt)
        DEAD_ZONE:
            cam.x = clamp(cam.x, p.x - 22, p.x + 22)
            cam.y = clamp(cam.y, p.y - 18, p.y + 18)
        ROOMS:
            c = floor(p / ROOM) * ROOM + ROOM / 2
            if c != room_to:
                room_from = cam
                room_to = c
                t = 0
            t += dt
            u = 1.0 if slide_time <= 0 else min(t / 0.55, 1.0)
            cam = lerp(room_from, room_to, smoothstep(u))
        LOOK_AHEAD:
            moved = p - last_p
            last_p = p
            goal = normalize(moved) * 32 if length(moved) > 0 else (0, 0)
            lead += (goal - lead) * ease_alpha(3.4, dt)
            cam = p + lead
        POINTS:
            goal = p
            for o in marked_objects:
                w = smoothstep_between(60, 24, distance(o, p))   # 0 at 60, 1 at 24
                goal += (o - p) * w * 0.6
            cam += (goal - cam) * ease_alpha(3.5, dt)
        AIM:
            goal = p + (cursor_world - p) * 0.45
            cam += (goal - cam) * ease_alpha(8.0, dt)
        TWO_TARGETS:
            q = second.position
            need = clamp(max(abs(q.x - p.x), abs(q.y - p.y)) + 104, 128, 240)
            view += (need - view) * ease_alpha(3.5, dt)
            cam += ((p + q) / 2 - cam) * ease_alpha(4.5, dt)
            zoom = 128 / view
```
