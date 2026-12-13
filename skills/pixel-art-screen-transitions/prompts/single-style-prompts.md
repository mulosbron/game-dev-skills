# Single-Style Agent Prompts

Copy any single section below to instruct a coding agent to add just one specific transition style using the shared 84-tick controller.

---

## 1. Fade
Add a plain Fade screen transition (`alpha = progress`) on a full-screen cover above the UI, driven by an 84-tick (60 Hz) pause/scene-swap controller (33 cover, 9 black with scene swap on tick 34, 33 uncover, 9 wait). Inspect my project first and route existing scene changes through it.

## 2. Stepped Fade
Add a 4-step Stepped Fade screen transition (`alpha = floor(progress * 4.0) / 4.0`) on a full-screen cover above the UI, driven by the 84-tick pause/scene-swap controller. Inspect my project first and route existing scene changes through it.

## 3. Bayer Dither (Recommended Default)
Add a palette-safe 8x8 Bayer Dither screen transition using 2x2 game-pixel blocks (`pixel_size` aligned) on a full-screen cover above the UI, driven by the 84-tick pause/scene-swap controller. Inspect my project first to determine `pixel_size` and route existing scene changes through it.

## 4. Pixelate
Add a palette-safe Pixelate screen transition (`k = floor(progress * 6.0)`, blocks of `2^k` for `k=0..4` copying the block's middle pixel with nearest filtering — never averaging — and solid black for `k>=5`) on a top-layer cover, driven by the 84-tick pause/scene-swap controller.

## 5. Iris
Add a palette-safe pixel-grid Iris screen transition that closes on the player's screen position in the old room and opens around the player's screen position in the new room, starting from the farthest screen corner, driven by the 84-tick pause/scene-swap controller.

## 6. Diagonal Wipe
Add a palette-safe Diagonal Wipe screen transition in 6-game-pixel stairs sweeping top-left to bottom-right (`w < progress` when covering, `w > 1.0 - progress` with `reverse=true` when uncovering so it exits bottom-right instead of bouncing), driven by the 84-tick pause/scene-swap controller.

## 7. Diamonds
Add a palette-safe Diamonds screen transition using 12-game-pixel tiles with a wave delay from top-left (`0`) to bottom-right (`1`), driven by the 84-tick pause/scene-swap controller.

## 8. Shutters
Add a palette-safe Shutters screen transition using 8-game-pixel horizontal bands closing one row at a time (`mod(y, 8.0) < progress * 8.0`), driven by the 84-tick pause/scene-swap controller.
