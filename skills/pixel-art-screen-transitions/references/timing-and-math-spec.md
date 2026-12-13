# Timing & Mathematical Specification

## 1. 84-Tick State Machine (60 Physics Ticks / Second)

```text
change_scene(path):
    if t >= 0: return false                 # already running
    t = 0
    start_frame = current_physics_frame()
    aim_iris()
    pause_game()
    return true

tick():                                     # runs once per physics tick, even while paused
    if t < 0 or current_physics_frame() == start_frame:
        return
    t += 1
    t_in = t - 33 - 9                       # ticks into uncover phase
    if t <= 33:
        show(t / 33.0, reverse=false)
    elif t_in <= 0:                         # ticks 34..42 (9 ticks black)
        show(1.0, reverse=false)
        if t == 34:
            load_scene(path)
    elif t_in <= 33:                        # ticks 43..75 (33 ticks uncover)
        if t_in == 1:
            aim_iris()                      # re-center on new room's player
        show(1.0 - t_in / 33.0, reverse=true)
    elif t_in == 33 + 9:                    # tick 84 (after 9 wait ticks: 76..83 visible, paused)
        t = -1
        show(0.0, reverse=false)
        unpause_game()                      # player first moves on tick 85
```

## 2. Game-Pixel Coordinate Mapping

Given screen pixel coordinate `FRAGCOORD.xy` (top-left origin) and `pixel_size` (screen pixels per game pixel):
- Game pixel index: `g = floor(FRAGCOORD.xy / pixel_size)`
- Game pixel center: `p = floor(FRAGCOORD.xy / pixel_size) + 0.5`
- Screen size in game pixels: `size = screen_resolution / pixel_size`

## 3. Exact Formulas for All 8 Transitions

1. **Fade**
   - `alpha = progress`
   - Output: `vec4(0, 0, 0, alpha)`

2. **Stepped Fade** (`steps = 4`)
   - `alpha = floor(progress * steps) / steps` -> `0.0, 0.25, 0.5, 0.75, 1.0`
   - Output: `vec4(0, 0, 0, alpha)`

3. **Bayer Dither** (`block = 2.0`)
   - Block coordinate: `b = ivec2(floor(FRAGCOORD.xy / (pixel_size * block)))`
   - Threshold: `threshold = (BAYER8[b.y % 8][b.x % 8] + 0.5) / 64.0`
   - Black when `progress > threshold`, else clear.
   - 8x8 Bayer Matrix:
     ```text
      0, 32,  8, 40,  2, 34, 10, 42
     48, 16, 56, 24, 50, 18, 58, 26
     12, 44,  4, 36, 14, 46,  6, 38
     60, 28, 52, 20, 62, 30, 54, 22
      3, 35, 11, 43,  1, 33,  9, 41
     51, 19, 59, 27, 49, 17, 57, 25
     15, 47,  7, 39, 13, 45,  5, 37
     63, 31, 55, 23, 61, 29, 53, 21
     ```

4. **Pixelate**
   - `k = floor(progress * 6.0)`
   - If `k >= 5.0`: pure black `(0, 0, 0, 1)`.
   - Else (`k` in `0..4`): block size `b = 2^k` (`1, 2, 4, 8, 16` game pixels).
   - Sample single center pixel (no averaging!):
     `src = min(floor(g / b) * b + floor(b * 0.5), size - 1.0) + 0.5`
   - Fetch nearest screen texture at `src * pixel_size / screen_resolution`.

5. **Iris** (`center` in `[0, 1]^2`)
   - `c = center * size`
   - `r_max = max(|c - (0,0)|, |c - (W,0)|, |c - (0,H)|, |c - (W,H)|)`
   - Black when `length(p - c) > (1.0 - progress) * r_max`, else clear.

6. **Diagonal Wipe** (`step_size = 6.0`, `reverse` bool)
   - `step_p = floor(g / step_size) * step_size`
   - `w = (step_p.x + step_p.y + step_size) / (size.x + size.y)`
   - Black when `reverse ? (w > 1.0 - progress) : (w < progress)`, else clear.

7. **Diamonds** (`tile = 12.0`)
   - `cell = floor(p / tile)`
   - `f = (p - cell * tile) / tile - 0.5` (range `[-0.5, 0.5]`)
   - `cells = ceil(size / tile)`
   - `delay = (cell.x + cell.y) / max(cells.x + cells.y - 2.0, 1.0)`
   - Black when `abs(f.x) + abs(f.y) < progress * 2.0 - delay`, else clear.

8. **Shutters** (`bar = 8.0`)
   - `y = floor(FRAGCOORD.y / pixel_size)`
   - Black when `(y mod bar) < progress * bar`, else clear.

## 4. Palette-Safety Benchmark (25-Color Dungeon Room)
- **Plain Fade**: +24 new colors halfway; **+751** new colors over 33-tick fade-out.
- **Stepped Fade (4 steps)**: **+72** new colors over 33 ticks.
- **Bayer Dither, Pixelate, Iris, Diagonal Wipe, Diamonds, Shutters**: **0** new colors.
