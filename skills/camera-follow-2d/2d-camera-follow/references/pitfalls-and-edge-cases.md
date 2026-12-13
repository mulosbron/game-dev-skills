# 2D Camera Follow: Pitfalls and Edge Cases

## 1. Frame-Rate-Dependent Smoothing
- **Bug**: `cam += (goal - cam) * 0.04` closes twice as fast at 120 fps as at 60 fps.
- **Fix**: Always use exponential decay `1 - exp(-rate * dt)` or the engine's built-in delta-scaled smoothing.

## 2. Execution-Order Shimmer (1-Frame Lag)
- **Bug**: Running the camera in `_process` / `Update` while the player moves in `_physics_process` / `FixedUpdate` (or updating the camera before the player) causes visible jitter on sprite edges.
- **Fix**: Run the camera in the same step *after* the player moves. In Godot, set `process_callback = 0` (Physics) and either parent the `Camera2D` to the player or give it a higher `process_physics_priority`. In Unity, place `[DefaultExecutionOrder(-100)]` on focus scripts so they update before `CinemachineBrain`.

## 3. Sub-Pixel Jitter in Pixel Art
- **Bug**: Smooth cameras land on fractional pixel coordinates. Snapping only the camera (without snapping the player or rendering at native screen resolution) makes the player sprite vibrate by 1 pixel.
- **Fix**: Ask the user which look they want:
  1. **Crisp pixel grid**: Snap both camera and world rendering to whole pixels (accepts slight stepping).
  2. **Smooth sub-pixel motion**: Render the viewport at full screen resolution so the camera glides smoothly between game pixels.

## 4. Aim Offset Feedback Loop (World vs Screen Cursor)
- **Bug**: Because `cursor_world` moves when the camera moves, holding the mouse still causes `goal = player + 0.45 * (cursor_world - player)` to settle at `0.45 / (1 - 0.45) = 0.818` (~82%) of the cursor's offset from screen center.
- **Fix**: If the designer wants an exact `0.45` screen-space offset, compute:
  `goal = player + 0.45 * (cursor_screen - screen_center)` (scaled to world units).

## 5. Dead Zone Too Large
- **Bug**: A dead zone covering most of the screen forces the player to walk to the edge before the camera reacts, hiding oncoming hazards.
- **Fix**: Keep the full dead zone box near one-third of the viewport (`44 x 36 px` in a `128 x 128 px` view -> margins `0.34375` horizontal, `0.28125` vertical).

## 6. Look-Ahead Flip-Flopping
- **Bug**: Rapidly tapping left/right swings the whole camera violently.
- **Fix**: Ease the lead vector (`rate = 3.4 / s`), never the raw camera position. Optionally require a small movement threshold before flipping direction.

## 7. Points of Interest Fighting Each Other
- **Bug**: Two POIs placed closer together than their pull radius tug the camera back and forth.
- **Fix**: Sum the weighted pulls additively and place POIs farther apart than `far` (`60 px` at 128 px baseline).

## 8. Two Targets Zooming Forever & Pixel-Art Scaling
- **Bug**: If the second target runs far away, the camera zooms out infinitely.
- **Fix**: Clamp view width to `[min_view, max_view]` (baseline `128..240 px`) and drop the second target past a user-confirmed max distance. For pixel art, ask whether soft non-integer zoom is acceptable or if zoom should step in whole integers.

## 9. Overwriting Screen Shake
- **Bug**: Directly setting `camera.offset = follow_offset` wipes out screen shake.
- **Fix**: Keep follow position on `global_position` (or additively combine `follow_offset + shake_offset`).
