---
name: 2d-hit-feedback-tester
description: Build and run automated tick-counting tests or debug dummy scenes to verify 2D hit feedback frame-by-frame (freeze counts, flash frames, cubic knockback distance and wall stop, whole-pixel camera shake sequence, particle spawn timing, damage number rise/blink, killing-blow slow-mo, and zero-config no-op). Use when verifying combat feedback or debugging timing bugs.
---

> **Nested sub-skill of [`hit-feedback`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# 2D Hit Feedback Tester

Verify every hit feedback reaction deterministically at the fixed physics tick level so timing bugs never slip into combat.

## When to Use

- After integrating hit feedback into a Godot, Unity, or custom 2D project.
- When hit stop feels uneven, camera shake leaves a residual offset, knockback clips into walls, or damage numbers fail to blink out.
- When the user asks for an automated test suite or a debug scene to inspect hit feel.

## Verification Strategy

1. **Automated tick-counting test (preferred)**: Step the physics loop manually (or run headless) and assert all 8 criteria below.
   - Python reference verifier: `python3 tools/hit_feel_verifier.py`
   - Godot 4 test script: `scripts/godot4/test_hit_feel.gd`
2. **Debug dummy scene (fallback)**: If the engine cannot run headless tick tests, create a minimal debug scene with one attacker, one dummy enemy, a wall `6` px behind the enemy, and hotkeys for normal hit, killing blow, and zero-config hit, logging tick metrics to console.

## Mandatory Acceptance Criteria (60 Hz Baseline)

1. **Hit stop**: Attacker and target each skip exactly `5` updates on a normal hit, and `9` updates on a killing blow.
2. **Hit flash**: Target flash parameter is `1.0` on frame `0` (hit frame) and frame `1`, and `0.0` on frame `2`.
3. **Knockback & wall stop**: Target does not move during the freeze. Over `8` ticks after the freeze ends, target moves `12.0` px total and `3.96` px on the first tick. With a wall `6` px behind the target, total movement clamps at `6.0` px.
4. **Camera shake**: Camera offset `x` per tick from contact is `3, -2, 2, -1, 1, -1, 0` and `(0, 0)` from tick `10` onward (returning cleanly to baseline offset).
5. **Particles**: `10` particles spawn on the first tick after the freeze (`age == stop + 1`) at the contact point; `28` spawn on a killing blow.
6. **Damage number**: Exists for `46` frames, sits `9` px higher after `10` frames, and is hidden on frames `41`, `43`, and `45`.
7. **Killing blow slow-mo**: Time scale switches to `0.3` for `12` ticks after the freeze, then returns to `1.0`.
8. **Zero-setting no-op**: With every effect setting at `0` (and `kill_slow = 1.0`), a hit changes nothing except health.

## Post-Test Handoff

After all checks pass, report the exact parameter values configured in the project and the file path/inspector location where the user can tweak them.
