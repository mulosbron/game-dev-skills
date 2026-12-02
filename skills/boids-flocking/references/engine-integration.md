# Engine Integration & Spatial Grid Notes

## Fixed Timestep Requirement
The steering caps (`500` and `200 px/s^2`), facing hold (`12 ticks`), and pendulum lag assume **60 Hz** (`dt = 1/60`):
- **Godot 4**: Step inside `_physics_process(delta)` with `physics/common/physics_ticks_per_second = 60`.
- **Unity**: Step inside `FixedUpdate()` with `Time.fixedDeltaTime = 1f / 60f`.
- **HTML5 / Canvas / Custom Loop**: Use a fixed-timestep accumulator (`acc += frame_dt; while (acc >= 1/60) { step(t, 1/60); t += 1/60; acc -= 1/60; }`).

## No Physics Engine Needed
Do not spawn `RigidBody2D` / `CharacterBody2D` / `Area2D` nodes per bird or fish. Store agent state in flat parallel arrays (`px`, `py`, `vx`, `vy`, `fx`, `fy`, `top`, `space`, `lag`, `scared`) and render sprites directly via `Node2D._draw()` (Godot), `SpriteRenderer` / `Graphics.DrawMeshInstanced` (Unity), or `CanvasRenderingContext2D.drawImage` (Web).

## Scaling to Hundreds of Agents (Spatial Hash Grid)
With `N = 24` birds, brute-force is `24 * 23 = 552` checks/tick—trivially fast.
When `N >= 100`:
1. Set `cell_size = radius` (neighbor radius).
2. Clear the grid at the start of `step()`.
3. Insert each agent `i` into cell `(floor(px[i] / cell_size), floor(py[i] / cell_size))`.
4. For each agent `i`, only inspect agents in the `3 x 3` neighborhood of cells `(cx + dx, cy + dy)` for `dx, dy in {-1, 0, 1}`.
5. This reduces complexity from `O(N^2)` to `O(N * k)` where `k` is local density, while producing identical physics results.

## Cross-Engine Determinism Note
A Python port using IEEE-754 double precision matches Godot 4.6's GDScript floats bit-for-bit for the first ~2.93 s, after which 1-ULP differences in `sin`/`cos` cause individual agent trajectories to diverge while aggregate statistics (mean/turn/peak speeds, flip counts, minimum separation, and flee depth) remain identical.
