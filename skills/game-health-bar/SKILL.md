---
name: game-health-bar
description: Upgrade or build a 2D game health bar HUD with seven stackable game-feel tricks - smooth drain, damage trail, hit shake and flash, heal trail, health-based color ramp, low HP pulse warning, and a weighted last sliver. Use whenever the user asks to improve a health bar, add HP bar juice or animations, implement a damage trail, heal preview, low HP warning, or build a responsive health HUD in Godot, Unity, Phaser, Canvas, Pygame, or a custom engine.
---

# Game Health Bar

Upgrade an existing 2D game health bar (or build one from scratch) with seven stackable visual feedback tricks driven purely by elapsed time since the last hit and heal. Every trick is controlled by a single settings block and can be turned off cleanly (`0` or `false`) to restore plain snap behavior.

## When to Use

- The user wants a static HP bar or HP text to feel punchier when taking damage or healing.
- The user asks for specific HUD tricks: smooth drain, Souls/fighting-game damage trail, hit shake or flash, potion heal preview, color-by-health ramp, low HP heartbeat pulse, or a "lying" last sliver.
- The user wants a verified, engine-agnostic health bar implementation (Godot 4, Unity, Phaser, HTML5 Canvas, Pygame, or custom 2D engine).

## Steps

### 1. Inspect the Project Before Writing Code

Identify the target codebase before modifying anything:

- Engine, language, and UI rendering method (e.g., Godot `Control._draw`, Unity `UI.Image`, Canvas 2D, Pygame).
- Where player HP and max HP live, and where damage and healing events occur.
- How the current HUD draws the health bar, including its size, position, colors, and art assets.

Preserve the existing bar instead of adding a second one, keeping its size, position, and art.

- If the bar displays numeric HP text (e.g., `40 / 100`), ask the user before enabling the sliver trick, because a mismatched number looks like a bug.
- If the project has no health bar yet, ask the user where on screen it should be placed before creating one.

### 2. Centralize Settings with Clean Off-Switches

Place every timing, threshold, shake amplitude, sliver parameter, and color in one settings block (e.g., `@export` vars, Inspector fields, or a config object). Every trick must accept `0` or `false` to disable it cleanly so turning all tricks off reproduces a plain snapping bar.

Read `references/math-and-timings.md` for all exact constants, easing equations, default RGB colors, and language-agnostic pseudocode.

### 3. Implement the Core Model and Layer Order

Follow this architecture regardless of engine:

- Track three normalized lengths in `[0, 1]`: `fill`, `trail` (pale damage chunk behind fill), and `heal_to` (white heal chunk ahead of fill).
- Draw strictly back to front: frame, empty background, `trail`, `heal_to` chunk, `fill`.
- Keep `damage(amount)` and `heal(amount)` minimal: update `hp`, snapshot starting lengths (`from`, `trail_from`, `heal_to`), and reset `since_hit = 0` or `since_heal = 0`. Initialize both timers to a large number (e.g., `999.0`) so no animation plays on spawn.
- Compute `fill`, `trail`, `heal_to`, `shake`, `flash`, and `pulse` every frame from elapsed time (`dt`).
- Pass every HP-to-length conversion through a single `bar_fraction(hp)` function so the sliver trick stays consistent across fill, trail, and heal chunk.
- Scale horizontal shake amplitude proportionally to the bar's actual pixel width (`28 px` is calibrated for a `1160 px` wide bar; vertical shake is `1/3` of horizontal).
- Expose `pulse` (a float in `[0, 1]`) publicly so screen-edge vignettes, camera effects, or heartbeat audio can subscribe to it.

For engine-specific wiring (Godot 4, Unity, Canvas/Phaser, Pygame), consult `references/engine-patterns.md`. For Godot 4 projects, adapt the complete reference script in `references/godot-health-bar.md`.

### 4. Verify at Fixed 60 FPS

Verify the implementation deterministically using fixed `dt = 1.0 / 60.0` steps (no wall-clock timers), or add temporary debug hotkeys (`-30` damage and `+60` heal) if automated tests are impractical.

Run `scripts/verify_health_bar.py` as a reference oracle to inspect exact expected frame values, and confirm all nine behaviors in the target engine:

1. All tricks off: `30` damage snaps `fill` to `0.70` on frame 1 with no trail, flash, or shake.
2. Drain only: `fill` reaches `~0.81` at frame 15 (`0.25 s`) and `0.70` at frame 30 (`0.50 s`).
3. Damage trail on: `fill` snaps to `0.70` on frame 1; `trail` holds `1.0` for `0.20 s` and reaches `0.70` by `0.45 s`.
4. Hit feedback: flash lasts the first `4` frames (`< 0.07 s`); shake lasts `0.30 s` (peaking at `~19 px` on a `1160 px` bar at 60 fps).
5. Heal trail: from `10 HP`, `+60` heal sets `heal_to` to `0.70` immediately; `fill` waits `0.15 s` and reaches `0.70` at `0.65 s`.
6. Color ramp: green at `70%`, yellow at `40%`, red at `10%`, blending smoothly over `6%` bands below `50%` and `25%`.
7. Low HP warning: `pulse` is `0` at `70%` and `40%`, peaks every `24` frames at `10%`, and returns to `0` at `0 HP`.
8. Sliver on (`40 HP` in `10%`): `100`, `70`, `40`, `10 HP` map to `100%`, `55%`, `10%`, `2.5%`; two hits of `30` trigger the low HP warning while a plain bar stays at `40%`.
9. Reset check: turning every trick off restores the original plain bar behavior.

## Gotchas

- **Drain hides damage trail**: A slow drain keeps the fill on top of the pale trail chunk. Always snap `fill` to `target` when `trail_time > 0`.
- **Hit during a heal**: Taking damage while healing must clamp `heal_to = min(heal_to, bar_fraction(hp))`, otherwise the white chunk promises HP the player no longer has.
- **Pulse on game over**: Gate the low HP pulse on `hp > 0` as well as `fill < low_hp_at`, or the HUD keeps pulsing after death.
- **Numbers on a sliver bar**: Showing `"10 / 100"` or `"40 / 100"` over a 10%-wide sliver looks broken to players. Only enable the sliver trick on numberless bars.
- **Muddy green-to-red blend**: Never interpolate directly from green to red. Always route green -> yellow -> red across separate transition bands.
