# Add invincibility frames to my game

When my player gets hit, I want them to be safe for a short moment and to show it clearly, so one enemy can't drain my health bar in a second and players always know when they can be hurt again. Build the timer, then the look I pick.

Before you write code, look at my project: the engine, how the player takes damage, whether it runs on a fixed tick, and how the player's sprite is drawn and animated. Hook this into my existing damage code, and keep my damage amounts and any i-frame window I already have. Ask me which look I want before building more than one. The options are below.

## How it works

- After a hit the player can't be hurt for 90 ticks (1.5 s at 60 ticks a second), counted from the hit tick k = 0.
- A hit inside the window does nothing and does not restart the timer. A hit on tick 90 lands and starts a new window.
- Keep the hurtbox on and ignore the damage while safe, instead of switching the collider off and on (that misses or double-counts an enemy already inside it). An enemy still touching on tick 90 hits again on tick 90, as it should.
- In each tick, advance the timer before checking damage, so a hit on tick 90 lands.
- Optional 4 tick hit stop at the hit: the game freezes, the i-frame timer keeps counting.
- Save the sprite properties the look changes (visibility, alpha, offset, scale, material) at the hit. Each tick, put them back, then apply the look for tick k. On tick 90 they are restored for good. A look changes colour, alpha, offset, size or draws something extra, never the animation frame.
- Pixels are art pixels (texels), not screen pixels. Opaque means alpha above 0.

## Numbers that matter

Outline pixels below mean brightness 0.3 R + 0.59 G + 0.11 B at or below 60 (of 255); tints leave them alone.

- Blink: hidden when (k // 4) % 2 == 1.
- See-through: alpha x 0.45. Fade in and out: alpha x 0.25 + 0.75 * (0.5 + 0.5 * cos(2 pi k / 15)).
- Flash red: when (k // 5) % 2 == 0, non-outline rgb * 0.4 + (240, 46, 46) * 0.6.
- Flash white: when (k // 5) % 2 == 0, every opaque pixel (255, 255, 250). Dark flicker: the same with (28, 22, 44).
- Rainbow: non-outline tint 60% toward (255,70,70), (255,170,50), (250,230,60), (90,220,90), (70,170,255), (190,110,255), 3 ticks each.
- Jitter: x offset (-1, 1, 0, 1, -1, 0)[(k // 2) % 6] px.
- Squash pulse: s = round(2 sin(2 pi k / 20)), width + s, height - s, feet in place.
- Outline: 1 px ring outside the opaque pixels, (236, 52, 52) when (k // 5) % 2 == 0, else (255, 210, 64).
- Echo ring: age a = k % 12, ring at 1 + a // 2 px out, (255, 255, 240), alpha 255 (1 - a / 12) ^ 0.7.
- Shield bubble: radius max(w, h) // 2 + 3, grows from 60% over 7 ticks, blinks every 4 ticks in the last 24.
- Sparkles: 4 stars on a 25 x 9 px ellipse, one lap per 48 ticks, in front when sin(angle) > 0.

## Pseudo code

```
on_hit():
    if k >= 0: return false          # still safe: ignore, don't restart
    saved = sprite.state(); k = 0
    apply_look(0)                    # the look shows on the hit tick itself
    return true                      # caller subtracts health

tick():                               # once per physics tick
    if k < 0: return
    sprite.restore(saved)
    k += 1
    if k >= 90: k = -1; return
    apply_look(k)

apply_look(k):
    match look:
        blink:       sprite.visible = saved.visible and (k // 4) % 2 == 0
        see_through: sprite.alpha = saved.alpha * 0.45
        flash_red:   shader.mode = TINT if (k // 5) % 2 == 0 else OFF; shader.color = (240, 46, 46)
        jitter:      sprite.offset.x = saved.offset.x + [-1, 1, 0, 1, -1, 0][(k // 2) % 6]
        ...          # the rest from the numbers above
```

Godot: tick in `_physics_process`, tints in a canvas_item shader. Unity: `FixedUpdate` at 60 Hz and a sprite shader; move a child object for jitter and squash, since a SpriteRenderer has no offset. Outline and echo draw outside the sprite: grow the quad in the vertex shader, or pad the art.

## Pitfalls

- Turning the hurtbox off for the window: an enemy inside it hits the player the tick it comes back on.
- Restarting the timer on every touch: a touching enemy keeps the player safe forever.
- Blinking by swapping animation frames: the walk cycle restarts and stutters.
- Not restoring the sprite's own alpha, material, offset or scale at the end.
- Flipping every tick: at 60 a second it's too fast to read. Steps of 4 or 5 ticks read as flicker.

## Check that it works

- A hit on tick 0 lands, a hit on tick 30 does nothing, a hit on tick 90 lands again.
- The chosen look matches its rule on ticks 0 to 89 (write a small test that steps ticks if the engine allows it).
- On tick 90 the sprite is exactly as before, and the animation never skipped a frame.
- Look turned off: every hit lands and nothing on the sprite changes.

Source: https://www.spritecook.ai/blog/invincibility-frames-2d-blink-flash
