# Multi-Engine Adaptation Guide

None of the six death effects are Godot-specific. Each death is a game-time accumulator plus four shader parameters (`flash`, `ghost`, `dissolve`, `floor_y`), a sprite angle, a Y offset, an alpha value, and lightweight particle draws.

## Unity (2D URP / Built-in)

- **Components:** `SpriteRenderer` with an instanced `Material` (use `spriteRenderer.material`, not `sharedMaterial`, so each dying enemy has independent uniforms) and a `DeathController : MonoBehaviour`.
- **Time source:** Accumulate `age += Time.deltaTime` (already scaled by `Time.timeScale` for slow-motion hit-stop).
- **Origin/Pivot:** Set sprite import Pivot to **Bottom Center** (`(0.5, 0)`). For **Knockdown**, either rotate a child pivot placed at `(0, bounds.size.y * 0.5f)` or compute the center offset in pixels/units and apply `half_y = abs(w/2 * sin(a)) + abs(h/2 * cos(a))`.
- **Floor clip (Sink):** Either pass `floor_y` in world units to the custom HLSL/Shader Graph fragment shader (`if (IN.worldPos.y <= _FloorY) discard;` - note Unity's +Y is up, opposite Godot's +Y down) or place a `SpriteMask` above the floor line with `MaskInteraction = VisibleInsideMask`.
- **Sorting:** Render smoke, dust, and ember particles at `sortingOrder = spriteRenderer.sortingOrder + 1`.
- **Y-Axis Sign Flip:** Because Unity +Y points up:
  - Sink offset: `y = standY + (hopSpeed * age - 0.5f * sinkGravity * age * age)`
  - Ghost rise: `y = standY + ghostHeight * Mathf.Pow(v, 1.6f)`

## Phaser 3 / HTML5 Canvas

- **Time source:** Accumulate `age += dtSeconds` scaled by your game's time-scale factor.
- **Shaders (WebGL):** Implement a custom `PostFXPipeline` or `SpriteFX` fragment shader with uniforms `uFlash`, `uGhost`, `uDissolve`, `uFloorY`, `uHit`, `uDmin`, `uDmax`.
- **Canvas 2D Fallback (no shaders):**
  - **Flash:** Draw sprite to an offscreen scratch canvas, composite `source-in` with `#FFFFFF`, then blit.
  - **Ghost:** Tint on offscreen canvas with pale blue `#6E96BE` + luminance blend, draw with `ctx.globalAlpha = (1 - 0.4 * k) * (1 - Math.pow(v, 1.3))`.
  - **Sink:** Use `ctx.save(); ctx.beginPath(); ctx.rect(0, 0, canvas.width, floorY); ctx.clip();` before drawing the sprite, then `ctx.restore()`.
  - **Dissolve:** Precompute pixel dissolve values `v` once on `die()` into an array of `(x, y, rgba, v)` pixels and blit only pixels with `v > threshold` (fast for 16-64 px pixel art).
- **Draw Order:** Draw enemy sprite first, then draw smoke blobs, landing dust, and embers on top.

## Pygame

- **Time source:** Accumulate `age += dt * time_scale` where `dt = clock.get_time() / 1000.0`.
- **Flash:** Create a white silhouette via `pygame.mask.from_surface(surf).to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))`.
- **Knockdown:** Use `pygame.transform.rotate(surf, -angle)` (note Pygame positive angle is counter-clockwise), then position `rect.bottom = floor_y + int(sink - lift)`.
- **Sink:** Use `screen.set_clip(pygame.Rect(0, 0, screen.get_width(), int(floor_y)))` around `screen.blit(...)`, then reset `screen.set_clip(None)`.
- **Dissolve:** Use `pygame.surfarray` or a cached per-pixel threshold list built on `die()` to erase pixels where `v <= threshold` and color edge pixels within `+0.035` / `+0.075`.
- **Ghost:** Multiply/blend RGB toward `(110, 150, 190)` preserving luminance via `surfarray`, then call `surf.set_alpha(int(alpha * 255))`.

## Custom 2D Engines

1. Keep `die(style, hit_point)` decoupled from entity destruction; emit a `gone` callback/event.
2. Check your coordinate convention (+Y down vs. +Y up) before applying sink gravity, ghost rise, and knockdown bounce.
3. Always verify with `scripts/verify_death_timings.py --sprite-size <H>` to confirm your engine's tick checkpoints match the reference timings.
