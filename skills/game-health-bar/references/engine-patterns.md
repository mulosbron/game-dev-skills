# Engine Integration Patterns

The state machine has no engine dependencies. Keep the timing math identical across engines and wire only the frame tick (`dt`) and the 4 draw layers (frame, empty, trail, heal chunk, fill).

## Godot 4

- Copy or adapt `references/godot-health-bar.md` onto a `Control` node sized to your existing HUD bar.
- Run `advance(delta)` in `_process(delta)` and call `queue_redraw()`.
- Draw back to front inside `_draw()` using `draw_rect()` offset by `shake`.
- Read `health_bar.pulse` from a screen-edge `ColorRect` shader or an `AudioStreamPlayer` heartbeat controller.
- Keep `advance(delta)` separate from `_process(delta)` so unit tests can step the bar deterministically with `bar.advance(1.0 / 60.0)`.

## Unity (C# / uGUI)

- Stack three `UnityEngine.UI.Image` objects inside a parent container (`RectTransform`) whose anchored position receives the `shake` offset:
  1. `frameImage` + `emptyImage` (background)
  2. `trailImage` (`Image.Type.Filled`, `FillMethod.Horizontal`, pale trail color)
  3. `healImage` (`Image.Type.Filled`, `FillMethod.Horizontal`, white heal color)
  4. `fillImage` (`Image.Type.Filled`, `FillMethod.Horizontal`, dynamic health/flash color)
- Expose all settings as `[SerializeField]` fields on a `MonoBehaviour` and run `Advance(Time.deltaTime)` in `Update()`.
- Apply `trailImage.fillAmount = trail`, `healImage.fillAmount = healTo`, and `fillImage.fillAmount = fill`.
- Scale `shakePx` by `barRectTransform.rect.width / 1160f`.
- Expose `public float Pulse { get; private set; }` for vignette post-processing or heartbeat audio.

## HTML5 Canvas / Phaser / PixiJS (JS/TS)

- Store the bar state in a plain class with `damage(amount)`, `heal(amount)`, and `advance(dt)` (where `dt` is in seconds, e.g., `deltaMs / 1000`).
- In the render step, translate or add `(shake.x, shake.y)` to `(x, y)` and draw:
  1. Frame rect (`x - border, y - border, w + 2*border, h + 2*border`)
  2. Empty rect (`x, y, w, h`)
  3. Trail rect (`x, y, w * trail, h`)
  4. Heal chunk rect (`x, y, w * healTo, h`)
  5. Fill rect (`x, y, w * fill, h`)
- In Phaser, you can also use four stacked `Phaser.GameObjects.Rectangle` objects inside a `Phaser.GameObjects.Container` and update `.width` and container `.setPosition(baseX + shake.x, baseY + shake.y)`.

## Pygame / Love2D / Custom 2D Engines

- Keep `HealthBar` as a pure logic class (identical to `scripts/verify_health_bar.py`) so it can be unit-tested headlessly without initializing a display window.
- Compute pixel widths as `round(inner_width * fraction)` and draw four axis-aligned rectangles back to front at `(base_x + round(shake_x), base_y + round(shake_y))`.
- If the bar uses custom sprite art (9-slice frame, textured fill), clip or mask the fill/trail/heal sprites to `inner_width * fraction` instead of stretching them horizontally.
