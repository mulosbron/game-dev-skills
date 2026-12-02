# Common Pitfalls, Debug Overlay & Verification Benchmarks

## Common Pitfalls

1. **Walls at screen edges**: Putting soft or hard walls around the viewport causes the flock to press and bunch up along the edges like glass. Use a pendulum goal that extends past the screen edges instead; only use walls for real physical barriers (the water surface floor for birds, the water basin for fish).
2. **Constant-speed circular/loop goal**: A uniform-speed path keeps birds at full speed until they hit the end and snap-reverse abruptly. A cosine pendulum (`cx + A cos(u)`) slows naturally into turns, climbs (`-C cos^2(u)`), hangs briefly, and swoops back.
3. **Minimum speed (`vmin`) too high**: Prevents birds from slowing down into pendulum turns, causing wide, stiff arcs instead of natural swoops. Keep `vmin = 25 px/s` (scaled with sprite size).
4. **Identical agents**: Giving every agent the same top speed, personal space, and goal lag produces artificial military rows. Always randomize `top[i]`, `space[i]`, `lag[i]`, and wobble phase per agent.
5. **Too much cohesion**: High `w_coh` relative to `w_sep` and `w_ali` collapses the flock into a tight ball. For birds keep `w_coh (0.4)` well below `w_sep (1.5)` and `w_ali (0.9)`.
6. **Unbuffered sprite flipping**: Flipping immediately on `vx` sign change causes mid-turn flickering when `vx` hovers near zero. Predicting flips from steering force flips some birds prematurely. Always require `6 px/s` opposite speed + `12 ticks` hold.
7. **Sequential in-place updates**: Moving agent `i` before computing agent `j`'s forces introduces index-order bias. Always run a two-pass tick (all forces first, then all position/velocity updates).
8. **Missing warm-up**: Spawning agents at a cluster and showing tick 0 reveals an unnatural burst. Always pre-step 18 seconds (1,080 ticks at 60 Hz) off-screen.
9. **Wrong foreground layering**: If birds should pass behind trees or foreground grass, draw birds first, then overdraw the foreground tree/grass mask on top.

---

## Debug Overlay Specification

Implement a toggleable debug mode (e.g., `Space` key) focused on agent `0`:
- **Neighbor circle**: Thin circle of radius `radius` centered on agent `0`.
- **Personal space circle**: Dashed/inner circle of radius `sep_radius * space[0]`.
- **Neighbor dots**: Highlight every agent currently inside `radius`.
- **Force arrows** (scaled visually from agent `0`'s position):
  - Red: Separation (`w_sep * f_sep`)
  - Blue: Alignment (`w_ali * f_ali`)
  - Green: Cohesion (`w_coh * f_coh`)
  - Amber/Yellow: Goal pull (`w_goal * f_goal`)
  - Magenta: Threat flee (`w_flee * f_flee`, when active)
- **Goal marker**: Small crosshair at agent `0`'s current `(gx, gy)` pendulum point.

---

## Reference Benchmarks (Godot 4.6 & Python Reference)

Protocol: **18 s warm-up** (1,080 ticks), followed by **12 s measurement** (720 ticks) at `dt = 1/60`.

| Check | Expected Value (Reference) | Notes |
|---|---|---|
| Closest bird pair (rules ON) | ~`1 to 5 px` (`4.3 px` reference seed) | Confirms separation prevents overlap |
| Closest bird pair (rules OFF: `w_sep=w_ali=w_coh=0`) | `< 0.1 px` (`0.06 px` reference) | Off-switch test: pure path following |
| Bird mean speed (all birds & ticks) | ~`108 px/s` | Healthy pendulum average |
| Bird flock mean speed at turns (`mean vx` sign change) | ~`53 px/s` | Slows smoothly into turns |
| Bird flock peak mean speed | ~`151 px/s` | Accelerates through mid-swing |
| Bird minimum speed (any bird, any tick) | `>= 25.0 px/s` | Clamped by `vmin` |
| Turns per 12 s (6 s period) | `4` | 2 reversals per period |
| Sprite flips per bird in 12 s | ~`4.0` | Median `1 tick` after `vx` sign change (max ~5) |
| Backward-facing draws above `20 px/s` | `0` | Anti-flicker / anti-lag safety check |
| Fish scared by threat skim (`x: 420->200`, `y=176`, `1.5 s`, starting at `t=5 s`) | ~`17 / 20` fish | Simultaneous or peak scared count |
| Fish school depth delta at `+1.4 s` vs no-threat run | ~`+15 px` deeper (`+y`) | Downward bias `(0, 0.6)` works |
| Fish school recovery at `+5.0 s` vs no-threat run | within ~`7 px` | Smooth return to pendulum path |
