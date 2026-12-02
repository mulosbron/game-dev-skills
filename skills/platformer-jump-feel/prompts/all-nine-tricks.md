# Master Agent Prompt: Add Nine Jump Feel Tricks to My Platformer

Paste this prompt into Claude Code, Codex, Cursor, or any coding agent.

---

My 2D platformer's jump works but feels stiff and unfair. Add these nine tricks, most of them from Celeste's player code: variable jump height, fast fall, apex hang, coyote time, jump buffering, corner correction, ledge correction, wall jump reach, and squash and stretch with dust.

Before you write code, look at my project: the engine and language, the player controller, how it detects the ground and reads input, whether movement runs in a fixed physics step, my tile size, and how the sprite is attached to the body. Fit this into the existing controller instead of writing a second one. Keep my run speed. If I have no player controller yet, ask me before inventing one. If I already have some of these tricks, keep them and tell me how mine differ.

## How It Works

- **Variable jump**: For `0.2 s` after a jump starts, while jump is held, keep rising at full jump speed. Releasing ends it, and so does hitting a ceiling. Skip gravity on the jump tick.
- **Fast fall**: While moving down, multiply both gravity and top fall speed by `2`.
- **Apex hang**: While jump is held and `abs(velocity.y) < 40 px/s` (scaled), use half gravity.
- **Coyote time**: Allow jumping for `0.1 s` (6 ticks at 60 tps) after leaving the ground. Close the window when a jump starts.
- **Jump buffer**: Remember a jump press for `0.1 s` (6 ticks at 60 tps) and fire on the first tick a jump is possible. Consume it on jump, and clear it on death, respawn, and menu close.
- **Corner correction**: An airborne upward move blocked by under `4 px` (scaled) of a ceiling corner shifts the body sideways past it (only in the direction of horizontal travel, or either way if moving straight up).
- **Ledge correction**: An airborne sideways move blocked by under `4 px` (scaled) of a ledge lifts the body onto it. Never run on the ground.
- **Wall jump reach**: In the air, when a normal jump is not possible and a wall is within `3 px` (scaled), kick away at `130 px/s` (scaled) for `0.16 s` (10 ticks) while ignoring left/right input, with normal upward jump speed.
- **Squash, stretch, and dust**: Stretch sprite to `(0.6, 1.4)` on jump, squash on landing by `k = min(fall / 240, 1)` to `(lerp(1, 1.6, k), lerp(1, 0.4, k))`, ease back at `1.75 / s`. Emit dust at the feet on jumps and landings `>= max_fall / 2`. Scale only the sprite from the feet; never scale the collision box.

## Numbers (Celeste 8 px Scale, 60 tps)

Multiply pixel speeds, gravity, and distances by `tile_size / 8`; keep times unchanged:

- Plain jump: `105 px/s` up, `900 px/s^2` gravity, `160 px/s` max fall.
- Variable jump: `0.2 s` (off: `0`).
- Fast fall: factor `2` (off: `1`).
- Apex hang: `40 px/s` threshold (off: `0`).
- Coyote time and jump buffer: `0.1 s` each (off: `0`).
- Corner and ledge correction: `4 px` each, whole numbers (off: `0`).
- Wall jump: `3 px` reach (off: `0` touching only), `130 px/s` kick, `0.16 s` lock (off: `0`).
- Squash: enabled `true` (off: `false`).

## Verification

Write an automated fixed-tick test with scripted input or a debug HUD with keys `1`-`9` to toggle each trick live. Verify all scaled heights, tick windows, non-boundary overlaps (`3.5 px` vs `4.5 px`, `2.5 px` vs `3.5 px`), squash recovery (14 ticks from `160 px/s` landing), and that turning everything off restores the plain jump with no double jump. Then report which values you used and where I can tweak them.
