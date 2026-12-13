---
name: jump-forgiveness-windows
description: Add fixed-tick coyote time and jump buffering to a 2D platformer controller. Use when players complain that pressing jump right after walking off a ledge or just before landing fails to trigger a jump.
---

# Jump Forgiveness Windows

Add timing forgiveness to 2D platformer jumps using fixed-tick counters for coyote time and jump buffering.

## When to Use

- Pressing jump a split second after leaving a ledge drops the player into a pit.
- Pressing jump just before touching the ground gets ignored instead of chaining the next jump.
- Existing timers behave inconsistently across 60 Hz, 120 Hz, and 144 Hz displays.

## Steps

1. **Define tweakable settings** (independent of tile size):
   - `coyote_time = 0.1` s (6 ticks at 60 tps; off: `0`)
   - `jump_buffer = 0.1` s (6 ticks at 60 tps; off: `0`)
2. **Initialize two tick counters** to a large sentinel `BIG` (e.g. `9999`):
   - `air_ticks = BIG`
   - `press_ticks = BIG`
3. **Update counters every fixed physics tick**:
   - `air_ticks = 0 if on_ground() else air_ticks + 1`
   - `press_ticks = 0 if jump_pressed_this_tick() else press_ticks + 1`
   - In engines with separate render and physics loops (such as Unity `Update` vs `FixedUpdate`), latch the jump press boolean in `Update` and consume/clear it inside `FixedUpdate`.
4. **Evaluate eligibility**:
   - `can_jump = air_ticks <= round(coyote_time * tps)`
   - `wants_jump = press_ticks <= round(jump_buffer * tps)`
   - If `wants_jump and can_jump`, trigger `jump()`.
5. **Consume both windows inside `jump()`**:
   - Set `air_ticks = BIG` and `press_ticks = BIG` immediately when a jump starts.
6. **Reset buffer on state transitions**:
   - Clear `press_ticks = BIG` on player death, respawn, level transition, and menu close.
7. **Verify**:
   - Coyote: pressing jump 6 ticks after leaving the ground jumps; 7 ticks after does not.
   - Buffer: pressing jump 6 ticks before landing fires on the landing tick; 7 ticks before does not.
   - A second press in midair within 0.1 s of takeoff never grants a double jump.

## Gotchas

- Never check only "left ground less than 0.1 s ago" without closing `air_ticks` on jump start, or players get a free double jump.
- Never count rendered frames; 6 frames is 0.1 s at 60 fps but only 0.04 s at 144 fps.
- Always clear `press_ticks` when closing a pause menu so the confirm button does not make the character jump.
