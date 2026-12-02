# Add coyote time, jump buffering and corner correction to my platformer

My 2D platformer's jump only works if the character is on the ground on the exact tick I press the button. Add three bits of forgiveness that players never notice but that make the controls feel fair: coyote time, jump buffering and corner correction.

Before you write code, look at my project: the engine and language, the player controller, how it detects the ground, where it reads input, and whether movement runs in a fixed physics step. Fit this into the existing controller instead of writing a second one. Keep my current speeds, gravity and jump height. If I have no player controller yet, ask me before inventing one.

## How it works

- Coyote time: the character still counts as grounded for a short time after leaving the ground, so a jump pressed just after running off a ledge works.
- Jump buffering: a jump press is remembered for a short time, so a press made just before landing fires on the tick the character lands.
- Corner correction: when a move in the air is blocked by a corner by only a few pixels, shift the body past it. A ledge the feet clip from the side lifts the body up. A ceiling corner the head clips on the way up slides the body sideways.

## Numbers that matter

- Coyote time: 0.1 s (6 ticks at 60 ticks a second).
- Jump buffer: 0.1 s.
- Corner size: 4 px, a whole number. That was tested on 32 px tiles, and Celeste uses 4 px on 8 px tiles, so anything from an eighth to half of my tile size is in range. An overlap of exactly the corner size is not corrected, only less than it.
- Expose all three as settings I can tweak. Setting one to 0 must turn that trick off.

## Pseudo code

```text
# state
air_ticks   = BIG      # fixed ticks since the body last stood on the ground (BIG: a body spawned in the air cannot jump)
press_ticks = BIG      # fixed ticks since jump was last pressed

every fixed physics tick:
    air_ticks   = 0 if on_ground() else air_ticks + 1
    press_ticks = 0 if jump_pressed_this_tick() else press_ticks + 1

    can_jump   = air_ticks   <= round(coyote_time * ticks_per_second)
    wants_jump = press_ticks <= round(jump_buffer * ticks_per_second)
    if can_jump and wants_jump:
        velocity.y = -jump_speed
        air_ticks   = BIG          # one jump per time on the ground
        press_ticks = BIG          # one jump per press
    else if not on_ground():
        apply gravity

    set horizontal velocity from input
    correct_corners()
    move the body with collisions

function correct_corners():
    if on_ground(): return
    side = (velocity.x * dt, 0)
    if side.x != 0 and blocked(position, side):
        for px in 1..corner_px:                      # ledge: lift onto it
            lift = (0, -px)
            if not blocked(position, lift) and not blocked(position + lift, side):
                position += lift
                break
    rise = (0, velocity.y * dt)
    if rise.y < 0 and blocked(position, rise):       # ceiling: slide around it
        ways = [sign(velocity.x)] if velocity.x != 0 else [-1, +1]
        for px in 1..corner_px:
            for way in ways:
                shift = (way * px, 0)
                if not blocked(position, shift) and not blocked(position + shift, rise):
                    position += shift
                    return
```

`blocked(from, motion)` is "would the body hit something if it moved by motion from there". Godot: `test_move`. Unity: `Rigidbody2D.Cast` or `Physics2D.BoxCast`. Custom tile engine: the box against tiles check.

## Pitfalls

- Coyote time must not give a double jump. Close the window the moment a jump starts.
- Clear the buffered press when it is used, and also on death, respawn and when a menu or pause closes.
- Count fixed physics ticks or seconds, never rendered frames. Otherwise the windows shrink at high frame rates.
- If input is read in a per-frame update but movement runs in a fixed step (Unity), latch the press in the per-frame update and consume it in the fixed step, or presses get lost.
- Only correct corners in the air. On the ground it turns small bumps into stairs.
- Check that the body can make the shift itself, and that the move is free afterwards. Both checks, or it can be pushed into another collider.
- Ceiling: only slide the way the character is already moving, or either way when it is not moving sideways. Moving into the block should bonk.
- If the controller has variable jump height, wall jumps or a dash, keep them working and say how the three tricks interact with them.

## Check that it works

Write a small automated test with scripted input if the engine allows it, otherwise add a debug mode I can play. Count ticks the way the pseudo code does: "6 ticks after leaving" is the tick on which `air_ticks` becomes 6, and the landing tick is the first tick that starts with the body on the ground. In Godot, an action pressed from a script during a physics tick only counts as just pressed on the next tick, so measure that in the test. Expected results at 60 ticks a second with the numbers above:

- Run off a ledge and press jump 6 ticks after leaving it: jumps. 7 ticks after: does not.
- Fall onto ground and press jump 6 ticks before the landing tick: the jump fires on landing. 7 ticks before: does not.
- Jump, then press again 3 ticks later in the air: no second jump.
- Move sideways in the air into a ledge whose top is 3 px above the feet: ends up standing on it. 5 px above: slides down the wall.
- Jump straight up with the head overlapping the end of a ceiling block by 3 px: slides past and keeps rising. 5 px: bonks.
- With all three settings at 0 the old behavior is back, and a normal jump from the ground still works.

Then tell me which values you used and where I can tweak them.

---
Source: SpriteCook - https://www.spritecook.ai/blog/coyote-time-jump-buffering-corner-correction
