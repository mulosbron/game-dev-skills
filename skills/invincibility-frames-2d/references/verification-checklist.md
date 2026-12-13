# Invincibility Frames Verification Checklist

Run these checks (automated tests where the engine supports stepping ticks, plus visual inspection) before marking an i-frames implementation complete.

## 1. Core Timer & Damage Rules
- [ ] **Tick 0 hit lands**: Calling `hit()` when vulnerable (`k == -1`) returns `true`, sets `k = 0`, and applies the look immediately on tick `0`.
- [ ] **Mid-window hit ignored**: Calling `hit()` on tick `30` (or any `0 <= k < 90`) returns `false` and **does not** reset `k`.
- [ ] **Exact boundary on tick 90**: Player remains invincible through tick `89`; on tick `90`, `k` resets to `-1` before damage checks, so a hit on tick `90` returns `true` and starts a new window.
- [ ] **Persistent overlap**: An enemy staying inside the hurtbox from tick `0` through tick `90` does not deal damage on ticks `1..89`, and deals damage again on tick `90`.

## 2. Hit Stop Rules
- [ ] **Freeze duration**: With `hit_stop_ticks = 4`, the game pauses on ticks `0..3` and resumes on tick `4`.
- [ ] **Timer continues during hit stop**: The i-frame window still ends on tick `90` (not `94`).
- [ ] **Zero hit stop**: Setting `hit_stop_ticks = 0` never pauses the game.

## 3. Sprite Restoration & Animation Integrity
- [ ] **Exact restoration on tick 90**: `visible`, `alpha`/`modulate`, `offset`/`localPosition`, `scale`, and `material` match their exact pre-hit values, and all extra overlays (`bubble`, `sparkles`) are cleared.
- [ ] **Pre-existing properties preserved**: If the sprite started with custom alpha (e.g. `0.8`) or custom scale (e.g. `(2, 2)`), tick `90` restores those custom values—not hardcoded defaults.
- [ ] **Animation untouched**: An `AnimatedSprite2D` / animated sprite advances frame-for-frame identically to an unhit reference sprite under every look.

## 4. Disabled / Edge-Case Modes
- [ ] **`Look.NONE`**: Every hit lands (`hit()` always returns `true`) and nothing on the sprite changes.
- [ ] **`duration_ticks = 0`**: Every hit lands and nothing on the sprite changes.

## 5. Look-Specific Accuracy (Ticks 0..89)
- [ ] **Blink**: Visible on ticks `0..3, 8..11, ...`; hidden on `4..7, 12..15, ...`.
- [ ] **See-Through**: Alpha multiplied by `0.45` on all ticks `0..89`.
- [ ] **Fade**: Alpha matches `0.25 + 0.75 * (0.5 + 0.5 * cos(2 * pi * k / 15))`.
- [ ] **Flash Red / White / Dark**: Active on ticks `0..4, 10..14, ...`; off on `5..9, 15..19, ...`. Outline pixels (`0.3R + 0.59G + 0.11B <= 60`) preserved for Flash Red and Rainbow, filled for Flash White and Dark.
- [ ] **Rainbow**: Cycles through all 6 colors every 3 ticks (`18`-tick cycle).
- [ ] **Jitter**: Horizontal offset cycles `[-1, 1, 0, 1, -1, 0]` every 2 ticks without moving the hurtbox.
- [ ] **Squash**: `s = round(2 * sin(2 * pi * k / 20))`; feet stay anchored on the ground.
- [ ] **Outline & Echo**: Rings render cleanly outside sprite bounds (including on `flip_h` / `flip_v` sprites) without clipping.
- [ ] **Bubble**: Grows from 60% to 100% over ticks `0..7` and blinks every 4 ticks on ticks `66..89`.
- [ ] **Sparkles**: 4 stars orbit on `25 x 9` px ellipse, swap big/small every 6 ticks, and sort in front when `sin(angle) > 0` and behind when `sin(angle) <= 0`.
