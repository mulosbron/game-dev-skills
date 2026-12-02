---
name: boids-flocking
description: Add emergent 2D flocking birds and schools of fish to any 2D game using Craig Reynolds boids, pendulum goals, soft walls, oval threat-fleeing, and hysteresis-stabilized sprite facing/pitch. Activates when adding ambient wildlife, flocks of birds, schools of fish, or boids steering to Godot, Unity, HTML5/JS, or Python 2D games.
---
# 2D Boids Flocking Birds & Schools of Fish

Implement natural, non-keyframed flocks of small birds and schools of fish in 2D games using three neighbor steering rules, a pendulum-swinging goal with per-agent lag, soft boundary walls, oval threat avoidance for fish, and anti-flicker facing/pitch selection.

## Mandatory Pre-Code Discovery Protocol

Before writing any code or generating assets, inspect the user's project and clarify placement:

1. **Inspect the existing codebase**:
   - Game engine and version (Godot 4, Unity, Phaser/Canvas, Pygame, custom).
   - Fixed tick / physics rate (reference constants assume **60 Hz**, `dt = 1/60`).
   - Art resolution, visible viewport bounds, and coordinate conventions (reference assumes art pixels, `y` down, `384 x 216` view inside a `480 x 268` scene).
   - Sprite rendering pipeline, Z-index / layering order, and foreground elements (trees, reeds, grass) that sit in front of the sky or water.
2. **Preserve existing art and numbers**: Fit the system into existing project architecture and scale radii, speeds, and steering caps proportionally to sprite size.
3. **Ask the user before proceeding**:
   - Where the bird flock and fish school should live (sky region, water box, water surface `y`).
   - Whether to use existing sprites or generate new art before adding any assets.

## Core Architecture (Two-Pass Tick)

Run at fixed 60 Hz (`_physics_process` in Godot, `FixedUpdate` with `Time.fixedDeltaTime = 1/60` in Unity, fixed-step accumulator elsewhere). Use plain arrays and a loop—no physics engine bodies.

1. **Pass 1 — Compute all steering forces**:
   - For each agent `i`, scan neighbors within `radius` (use a uniform spatial grid with cell size = `radius` when scaling to hundreds of agents).
   - Accumulate **Separation** (within `sep_radius * space[i]`, weighted `1/distance`, i.e., `d / d2`), **Alignment** (average neighbor velocity), and **Cohesion** (toward neighbor centroid).
   - Convert each rule to a **Reynolds steering force**: `cap(unit(dir) * vmax - v[i], acc)`.
   - Evaluate the **Pendulum Goal** at `t - lag[i]` with per-agent wobble (wobble is positional only, excluded from goal velocity). Blend goal velocity with a linear pull when distance exceeds `slack`:
     `want = cap(gv + to * max(dist - slack, 0) * 1.5 / max(dist, 1e-9), vmax)`
     `f += w_goal * cap(want - v[i], acc)`
   - Add **Soft Walls** (linear ramp `0..3` starting `margin` px inside wall, `1x` at wall, `3x` beyond).
   - For fish, check **Oval Threat Flee** (`sqrt(dx^2 + (0.75 * dy)^2) < 40`): mark `scared[i] = true` and steer toward `unit(p[i] - threat) + (0, 0.6)` at `vmax * 1.5`.
   - Cap the summed force at `2 * acc`.
2. **Pass 2 — Integrate all positions after all forces are computed**:
   - `v[i] += force[i] * dt`
   - Clamp speed to `[vmin, top[i] * (1.4 if scared[i] else 1.0)]`
   - `p[i] += v[i] * dt`
3. **Warm-up**: Step the simulation **18 seconds** (1,080 ticks at 60 Hz) before rendering the first visible frame so the flock is already organically dispersed along the pendulum arc.

## Reference Presets (10 px Birds, 11 px Fish, 384 x 216 View)

| Parameter | Birds (Swallows) | Fish (School) |
|---|---|---|
| Count | 24 | 20 |
| Neighbor radius | 30 px | 34 px |
| Personal space (`sep_radius`) | 12 px | 12 px |
| Weights (sep / ali / coh) | 1.5 / 0.9 / 0.4 | 1.8 / 2.5 / 0.7 |
| Weights (goal / walls / flee) | 2.4 / 2.6 / 0.0 | 1.3 / 3.0 / 3.5 |
| Speed (`vmin` to `vmax`) | 25 to 200 px/s | 25 to 56 px/s |
| Steering cap (`acc`) | 500 px/s² | 200 px/s² |
| Goal slack | 22 px | 16 px |
| Pendulum (`A`, `period`, `B`, `C`) | 160 px, 6 s, 28, 20 | 95 px, 12 s, 9, 0 |
| Scene center (`cx`, `cy`) | 255, 106 | 285, 206 |
| Lag cap `L` (`min(r^1.6, 0.8) * L`) | 1.34 s | 1.5 s |
| Goal wobble amplitude | 4.0 px | 1.5 px |
| Soft walls & margin | Floor `y <= 165` (margin 6) | Box `x: 172..398, y: 184..230` (margin 9) |

Per-agent randomization (fresh uniform `r` in `[0, 1)` for each property):
- `top[i] = vmax * (0.8 + 0.4 * r)`
- `space[i] = 0.7 + 0.6 * r`
- `lag[i] = min(r^1.6, 0.8) * L`
- `wob_k[i]` integer in `{2, 3, 4}`, `wob_px[i]` and `wob_py[i]` uniform in `[0, 2*pi)`

**Scaling to larger art**: Multiply all spatial lengths (`radius`, `sep_radius`, `slack`, `A`, `B`, `C`, `wander`, `margin`, `flee_radius`), speeds (`vmin`, `vmax`), and acceleration (`acc`) by `scale = target_sprite_px / reference_sprite_px`. Use `tools/scale_params.py` to generate scaled configs automatically.

## Facing, Pitch & Layering

- **Facing**: Flip horizontally only when `vx` exceeds `6 px/s` in the opposite direction, then hold for at least **12 ticks**. Never predict flips from steering force (causes premature flips).
- **Pitch**: Discrete looks at `-15°`, `0°`, `+15°`. Change pitch only when heading crosses **4° past halfway** (`11.5°` outward from `0°`, `3.5°` inward back to `0°`).
- **Foreground masking**: To make birds fly behind foreground trees/grass, draw the birds, then overdraw the foreground tree/grass pixels on top.

## Verification Checklist

Always build a debug overlay for one focal agent (neighbor circle, neighbor dots, color-coded rule force arrows) and verify against these benchmarks (18 s warm-up + 12 s run):

1. **Off-switch check**: Rules ON keeps closest bird pair a few px apart (1–5 px; 4.3 px reference); setting `w_sep = w_ali = w_coh = 0` collapses them within `0.1 px`.
2. **Bird speed profile**: Mean ~`108 px/s`, turn mean ~`53 px/s`, peak mean ~`151 px/s`, minimum never below `25 px/s`.
3. **Flip stability**: 4 turns per 12 s; each bird flips ~4 times, median 1 tick after `vx` sign change, never drawn backward above `20 px/s`.
4. **Fish flee & recovery**: A threat moving `x: 420 -> 200` along `y = 176` over `1.5 s` starting at `t = 5 s` scares ~17/20 fish, pushes school centroid ~15 px deeper at `+1.4 s`, and recovers within ~7 px by `+5 s`.

## Bundled References & Tools

- Read `references/parameters-and-math.md` for exact equations and variable definitions.
- Read `references/pitfalls-and-debugging.md` for common failure modes and debug overlay specs.
- Read `references/engine-integration.md` for Godot 4, Unity, Web/Canvas, and spatial grid guidance.
- Run `scripts/quick_verify.py` (or `scripts/python/verify_benchmarks.py`) to validate math and benchmarks headlessly.

---

## Integrated Skillset (sub-skills, scripts & tools)


| Sub-skill | Use it for |
|---|---|
| [`boids-pixel-sprite-animator`](boids-pixel-sprite-animator/SKILL.md) | Design and generate tiny 2D pixel-art bird (~10 px) and fish (~11 px) sprite sheets with 3 pitch angles (-15, 0, +15 degrees via whole-pixel column shifts) and 4-frame wing-flap / tail-swish animations, plus foreground… |

**Bundled resources:** `references/` · `scripts/` · `tools/`

Original skillset overview: [`SKILLSET-README.md`](SKILLSET-README.md). Read the matching sub-skill before running its tools; tool CLIs are relative to this skill folder.
