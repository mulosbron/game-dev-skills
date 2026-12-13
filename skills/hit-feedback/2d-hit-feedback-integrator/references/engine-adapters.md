# Engine Adapters Reference

The counter logic, easing curves, and tick schedules are identical across engines. Only four integration seams differ by engine: **fighter freezing**, **white silhouette flash**, **knockback with collision**, and **additive camera shake**.

## Godot 4

- **Tick order**: Set `process_physics_priority = -100` on the `HitFeel` node so it runs before fighter `_physics_process` callbacks. This guarantees the freeze lasts the exact same number of ticks every time.
- **Fighter freeze**: Set `fighter.process_mode = Node.PROCESS_MODE_DISABLED` to freeze and restore `Node.PROCESS_MODE_INHERIT` when the fighter's freeze counter reaches `0`.
- **Hit flash**: Assign a `ShaderMaterial` using `scripts/godot4/hit_flash.gdshader` and toggle `set_shader_parameter("flash", 1.0)` / `0.0`.
- **Knockback**: If `target is PhysicsBody2D`, call `target.move_and_collide(step)` so walls stop the push. Temporarily suppress enemy AI steering during knockback ticks.
- **Camera shake**: Apply shake as an additive delta to `camera.offset` (track the last applied shake vector, subtract it before adding the new one) so existing camera offsets are preserved.
- **Particles & drawing**: Spawn one-shot `CPUParticles2D` with `TEXTURE_FILTER_NEAREST` and `finished.connect(p.queue_free)`. Draw impact spark and slash trail in `_draw()` at high `z_index` (e.g., `100`).

## Unity (2D)

- **Tick order**: Run `HitFeelManager` in `FixedUpdate()` with an earlier Script Execution Order (e.g., `-100`) than fighter controllers.
- **Fighter freeze**: Disable the fighter's active gameplay `MonoBehaviour` scripts and cache/set `Animator.speed = 0f` (and pause `Rigidbody2D.simulated` or zero/cache velocity during freeze). Restore them when the fighter's freeze counter reaches `0`. Never set `Time.timeScale = 0f` for hit stop.
- **Hit flash**: Use a custom 2D sprite shader (`scripts/unity/HitFlash.shader`) with a `_Flash` float property and update it via `MaterialPropertyBlock` to avoid material instancing bloat.
- **Knockback**: Move via `Rigidbody2D.MovePosition` with a `Physics2D.Cast` / `CircleCast` clamp or `Rigidbody2D.Cast` sweep so the enemy stops flush against colliders.
- **Camera shake**: Apply whole-pixel offset (converted to world units via `1f / pixelsPerUnit`) on a child shake pivot or additive offset on the camera rig, returning cleanly to `Vector3.zero`.
- **Killing blow slow-mo**: Set `Time.timeScale = killSlow` (e.g., `0.3f`) after the freeze ends, and count the `12` slow ticks using unscaled or fixed-step tracking according to how your `FixedUpdate` handles `fixedDeltaTime`.

## Custom / Web / SDL / Love2D Engines

- **Tick order**: Advance `hit_feel.step()` at the start of every fixed 60 Hz update tick before calling `entity.update(dt)`.
- **Fighter freeze**: Maintain `freeze_ticks[entity_id]`. Before updating any fighter, check `if freeze_ticks[id] > 0: continue`. Decrement via the hit manager.
- **Hit flash**: Render the sprite with a 1-uniform white-mix fragment shader or a pre-baked white silhouette mask preserving source alpha.
- **Knockback**: Pass `step` through your tilemap/AABB `move_and_slide` or swept collision resolver.
- **Camera shake**: Add `(shake_x, shake_y)` to the integer camera scroll position during rendering; reset to `(0, 0)` when `shake_age >= shake_ticks`.
