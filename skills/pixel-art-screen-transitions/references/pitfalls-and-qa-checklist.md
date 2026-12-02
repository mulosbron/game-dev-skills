# Common Pitfalls & QA Verification Checklist

## 6 Common Pitfalls

1. **Averaging blocks when pixelating**
   - *Bug*: Box-blurring or linear-filtering blocks creates blended intermediate colors not in your palette.
   - *Fix*: Sample a single pixel per block (`min(floor(p / b) * b + floor(b * 0.5), size - 1.0) + 0.5`) with `filter_nearest`.
2. **Working in window pixels on a scaled-up game**
   - *Bug*: Dither checkerboards and wipe stairs shrink to sub-game-pixel noise on 3x/4x windows.
   - *Fix*: Divide coordinates by `pixel_size` before computing blocks, stairs, or bands.
3. **Not pausing the game during the transition**
   - *Bug*: The player can walk back into the door, fall into a pit, or take damage while the screen is black.
   - *Fix*: Pause the game on tick 0 (`get_tree().paused = true` / `Time.timeScale = 0`) and keep it paused for all 84 ticks.
4. **Loading the scene during the fade-out**
   - *Bug*: Synchronous scene load hitches freeze the transition halfway across the screen.
   - *Fix*: Load strictly on tick 34 while `progress == 1.0` (all black).
5. **Reversing a diagonal wipe on uncover**
   - *Bug*: Playing the wipe backwards makes the black edge bounce back toward the top-left.
   - *Fix*: Pass `reverse = true` during uncover (`w > 1.0 - progress`) so the black exits through the bottom-right.
6. **Drawing below the HUD/UI**
   - *Bug*: Health bars and menus float over a black screen.
   - *Fix*: Place the cover on `CanvasLayer` layer `100` (Godot) or highest overlay sort order (Unity).

## QA Acceptance Checklist

- [ ] **Input lock**: Player cannot move from the change request (tick 0) until tick 85 (84 ticks paused).
- [ ] **Scene swap timing**: New scene loads strictly during full black (tick 34) and never pops in early.
- [ ] **Re-entrancy guard**: Calling `change_scene()` while a transition is active returns `false` and does not restart or corrupt state.
- [ ] **Zero off-palette colors**: Styles 3–8 (Bayer dither, Pixelate, Iris, Diagonal wipe, Diamonds, Shutters) produce 0 colors outside `{original_frame_colors} U {#000000}`.
- [ ] **Zero-progress identity**: At `progress == 0`, `cover.visible == false` and output is 100% identical to no transition.
- [ ] **Iris tracking**: Iris closes on the player's screen position in the old room and opens around the player's screen position in the new room.
- [ ] **Toggleable**: Disabling transitions cleanly restores instant room switching.
