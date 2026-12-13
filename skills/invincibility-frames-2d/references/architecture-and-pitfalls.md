# Architecture, Pseudocode & Common Pitfalls

## Reference Pseudocode

```python
k = -1                          # ticks since the accepted hit, -1 = not protected

def hit():
    if k >= 0: return False      # already protected: ignore the damage
    if no look or duration <= 0: return True
    remember the sprite's own settings
    k = 0
    pause the game for min(hit_stop, duration) ticks
    apply(k)
    return True

def physics_tick():              # keeps running while the game is paused
    global k
    if k < 0: return
    k += 1
    if k >= hit_stop: unpause
    if k >= duration: cancel()
    else: apply(k)

def cancel():
    put the remembered settings back, remove overlays, unpause
    k = -1
```

## Engine-Specific Notes

### Godot 4 (Tested in 4.6.1 — Forward+ & Compatibility)
- Run the timer in `_physics_process` with `process_physics_priority = -1000` so `k` advances before any damage/hurtbox logic in the same tick.
- During hit stop, set `get_tree().paused = true` and `process_mode = Node.PROCESS_MODE_ALWAYS` so the i-frame timer continues counting while the game world pauses.
- Use a `canvas_item` shader for tints, fills, and rings. Grow the vertex quad when `mode == 3` (`RING`) so `OUTLINE` and `ECHO` draw cleanly outside the sprite without padding the texture.
- Works identically on `Sprite2D` and `AnimatedSprite2D`.

### Unity (Tested in 6000.3.18f1 — Built-in Render Pipeline)
- Set **Fixed Timestep** to `1/60` (`0.0166667`) in `Project Settings > Time`.
- Use `[DefaultExecutionOrder(-1000)]` and step in `FixedUpdate()`.
- **Three key differences from Godot**:
  1. **Child GameObject for SpriteRenderer**: `SpriteRenderer` has no `offset` property, so `Jitter` and `Squash` move `transform.localPosition` and `transform.localScale`. Place the `SpriteRenderer` and `IFrames` component on a child of the player so the player's collider does not shift.
  2. **Mesh Type = Full Rect**: `Outline` and `Echo` grow the sprite quad in the vertex shader. Set the sprite's import setting **Mesh Type** to **Full Rect** (the default `Tight` clips the quad to the opaque art).
  3. **Hit stop in real time**: Because `FixedUpdate` stops when `Time.timeScale = 0`, hit-stop ticks are counted in `Update()` using `Time.unscaledDeltaTime`. Both engines freeze for 4 ticks and end on tick 90.
- *Untested in source*: URP, Linear color space, and Animator-driven sprites (verify material/color overrides if your Animator keys `SpriteRenderer.color`).

## 5 Common Pitfalls to Avoid

1. **Turning the hurtbox off during i-frames**
   - *Bug*: An enemy standing inside the hurtbox hits the player the exact tick the collider re-enables (or overlap events miss/double-count).
   - *Fix*: Keep the collider enabled and ignore damage inside `hit()`.
2. **Restarting the timer on every touch**
   - *Bug*: A touching enemy continuously resets the 90-tick timer, making the player invincible forever.
   - *Fix*: Return `false` immediately when `k >= 0` without modifying `k`.
3. **Blinking by swapping animation frames**
   - *Bug*: Swapping to a blank or flash frame restarts or stutters the walk/idle cycle.
   - *Fix*: Toggle visibility, alpha, shader uniforms, or child overlays—never touch the animation frame.
4. **Forgetting to restore sprite state**
   - *Bug*: Alpha, tint material, offset, or scale drifts or remains stuck after the window ends (or overwrites custom game state).
   - *Fix*: Snapshot sprite state on `hit()`, restore it at the start of every `_show()`/`Show()`, and re-apply the look only while `k >= 0`.
5. **Strobing every single tick**
   - *Bug*: Flipping visibility or color every tick at 60 Hz looks blurry, unreadable, and harsh on the eyes.
   - *Fix*: Use 4-tick steps for blink and 5-tick steps for flashes.
