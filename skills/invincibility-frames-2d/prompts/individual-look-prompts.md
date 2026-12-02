# Individual Look Prompts (Ready to Paste)

Use any single prompt below when you already know which visual look you want your coding agent to implement. Every prompt preserves the exact 90-tick @ 60 Hz timer, hurtbox safety, optional 4-tick hit stop, and full sprite state restoration.

---

## 1. Blink
> Add 90-tick (1.5 s @ 60 Hz) invincibility frames to my player using the **Blink** look. Inspect my project first, keep the hurtbox active and ignore hits while safe (do not restart the timer), advance the timer before damage checks, support optional 4-tick hit stop, and save/restore sprite visibility without touching animation frames. Show the sprite when `(k // 4) % 2 == 0` and hide it when `(k // 4) % 2 == 1`, restoring exact pre-hit visibility on tick 90.

## 2. See-Through
> Add 90-tick (1.5 s @ 60 Hz) invincibility frames to my player using the **See-Through** look. Inspect my project first, keep the hurtbox active and ignore hits while safe (do not restart the timer), advance the timer before damage checks, support optional 4-tick hit stop, and save/restore sprite alpha without touching animation frames. Multiply sprite alpha by `0.45` on ticks `0..89`, restoring exact pre-hit alpha on tick 90.

## 3. Fade In and Out
> Add 90-tick (1.5 s @ 60 Hz) invincibility frames to my player using the **Fade In and Out** look. Inspect my project first, keep the hurtbox active and ignore hits while safe, advance the timer before damage checks, support optional 4-tick hit stop, and save/restore sprite alpha. On ticks `0..89`, multiply alpha by `0.25 + 0.75 * (0.5 + 0.5 * cos(2 * pi * k / 15))` (4 pulses/sec between 100% and 25%), restoring exact pre-hit alpha on tick 90.

## 4. Flash Red
> Add 90-tick (1.5 s @ 60 Hz) invincibility frames to my player using the **Flash Red** look. Inspect my project first, keep the hurtbox active and ignore hits while safe, advance the timer before damage checks, support optional 4-tick hit stop, and save/restore sprite material. Using a sprite shader, when `(k // 5) % 2 == 0` tint non-outline opaque pixels (`0.3R + 0.59G + 0.11B > 60` out of 255) 60% toward `(240, 46, 46)` while leaving dark outlines untouched. Restore pre-hit material on tick 90.

## 5. Flash White
> Add 90-tick (1.5 s @ 60 Hz) invincibility frames to my player using the **Flash White** look. Inspect my project first, keep the hurtbox active and ignore hits while safe, advance the timer before damage checks, support optional 4-tick hit stop, and save/restore sprite material. Using a sprite shader, when `(k // 5) % 2 == 0` fill every opaque pixel (including outline) with `(255, 255, 250)`. Restore pre-hit material on tick 90.

## 6. Dark Flicker
> Add 90-tick (1.5 s @ 60 Hz) invincibility frames to my player using the **Dark Flicker** look. Inspect my project first, keep the hurtbox active and ignore hits while safe, advance the timer before damage checks, support optional 4-tick hit stop, and save/restore sprite material. Using a sprite shader, when `(k // 5) % 2 == 0` fill every opaque pixel (including outline) with `(28, 22, 44)`. Restore pre-hit material on tick 90.

## 7. Rainbow
> Add 90-tick (1.5 s @ 60 Hz) invincibility frames to my player using the **Rainbow** look. Inspect my project first, keep the hurtbox active and ignore hits while safe, advance the timer before damage checks, support optional 4-tick hit stop, and save/restore sprite material. Using a sprite shader, tint non-outline opaque pixels (`0.3R + 0.59G + 0.11B > 60`) 60% toward `(255,70,70)`, `(255,170,50)`, `(250,230,60)`, `(90,220,90)`, `(70,170,255)`, `(190,110,255)`, cycling 3 ticks each (`(k // 3) % 6`). Restore pre-hit material on tick 90.

## 8. Jitter
> Add 90-tick (1.5 s @ 60 Hz) invincibility frames to my player using the **Jitter** look. Inspect my project first, keep the hurtbox active and ignore hits while safe, advance the timer before damage checks, support optional 4-tick hit stop, and save/restore sprite offset/position (without moving the collider). On ticks `0..89`, apply horizontal art-pixel offset `[-1, 1, 0, 1, -1, 0][(k // 2) % 6]` px. Restore exact pre-hit offset on tick 90.

## 9. Squash Pulse
> Add 90-tick (1.5 s @ 60 Hz) invincibility frames to my player using the **Squash Pulse** look. Inspect my project first, keep the hurtbox active and ignore hits while safe, advance the timer before damage checks, support optional 4-tick hit stop, and save/restore sprite scale and offset/position (without moving the collider). On ticks `0..89`, compute `s = round(2 * sin(2 * pi * k / 20))`, scale width to `(w + s) / w` and height to `(h - s) / h`, and adjust vertical offset so the feet remain planted on the ground. Restore exact pre-hit scale and offset on tick 90.

## 10. Outline
> Add 90-tick (1.5 s @ 60 Hz) invincibility frames to my player using the **Outline** look. Inspect my project first, keep the hurtbox active and ignore hits while safe, advance the timer before damage checks, support optional 4-tick hit stop, and save/restore sprite material. Using a sprite shader that expands the quad by 1 texel (and uses Full Rect mesh in Unity), draw a 1 px Manhattan-distance ring outside opaque pixels colored `(236, 52, 52)` when `(k // 5) % 2 == 0` and `(255, 210, 64)` otherwise. Restore pre-hit material on tick 90.

## 11. Echo Ring
> Add 90-tick (1.5 s @ 60 Hz) invincibility frames to my player using the **Echo Ring** look. Inspect my project first, keep the hurtbox active and ignore hits while safe, advance the timer before damage checks, support optional 4-tick hit stop, and save/restore sprite material. Using a sprite shader that expands the quad dynamically, set `a = k % 12` and draw a 1 px Manhattan-distance ring at `1 + a // 2` px outside opaque pixels in `(255, 255, 240)` with alpha `255 * (1 - a / 12) ^ 0.7`. Restore pre-hit material on tick 90.

## 12. Shield Bubble
> Add 90-tick (1.5 s @ 60 Hz) invincibility frames to my player using the **Shield Bubble** look. Inspect my project first, keep the hurtbox active and ignore hits while safe, advance the timer before damage checks, support optional 4-tick hit stop, and clear overlays on tick 90. Draw a pixel-art bubble overlay around the sprite with target radius `big = max(w, h) // 2 + 3` px that grows from 60% to 100% via smoothstep over the first 7 ticks and blinks every 4 ticks during the final 24 ticks (`k >= duration_ticks - 24`).

## 13. Sparkles
> Add 90-tick (1.5 s @ 60 Hz) invincibility frames to my player using the **Sparkles** look. Inspect my project first, keep the hurtbox active and ignore hits while safe, advance the timer before damage checks, support optional 4-tick hit stop, and clear overlays on tick 90. Orbit 4 pixel-art plus-shaped stars (alternating big 9x9 and small 7x7 every 6 ticks) on a `25 x 9` px ellipse at 1 lap per 48 ticks, rendering each star in front of the sprite when `sin(angle) > 0` and behind when `sin(angle) <= 0`.
