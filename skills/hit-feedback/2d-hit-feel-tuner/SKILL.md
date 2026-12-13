---
name: 2d-hit-feel-tuner
description: Scale and tune 2D hit feedback parameters (hit stop, knockback, screen shake, particles, spark rays, slash trail, damage numbers, killing blow slow-mo) for different art resolutions, sprite sizes, physics tick rates, and attack weights (light combo, standard, heavy, killing blow). Use when the user asks to tune game feel, adjust hit stop for fast combos, scale hit feedback to HD/non-pixel art, or disable specific effects.
---

> **Nested sub-skill of [`hit-feedback`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# 2D Hit Feel Tuner

Adapt the SpriteCook 60 Hz / 320x180 / 60 px sprite baseline to any 2D game's art scale, tick rate, and combat pacing.

## When to Use

- The user's art resolution or sprite height differs from 320x180 px / 50-70 px sprites.
- The game runs at a physics tick rate other than 60 Hz (e.g., 30 Hz, 50 Hz, 120 Hz).
- Fast multi-hit combos feel sluggish and need lighter hit stop than heavy attacks.
- The user wants to isolate or disable individual effects to A/B test game feel.

## Scaling Rules

1. **Pixel scale factor**: `px_scale = target_sprite_height_px / 60.0`.
   - Scale `knock_px`, `shake_px`, `spark_rays`, particle speeds/gravity/damping/sizes, and damage number rise/drift/offset by `px_scale`.
   - Keep `shake_px` rounded to whole pixels in pixel-art games.
2. **Tick scale factor**: `tick_scale = target_tick_rate_hz / 60.0`.
   - Scale `stop_ticks`, `stop_ticks_kill`, `flash_ticks`, `knock_ticks`, `shake_ticks`, `spark_ticks`, `trail_ticks`, `number_ticks`, and `kill_slow_ticks` by `tick_scale` (round to nearest integer, minimum `1` when enabled).
   - Keep `particle_lifetime_s = 0.26` in seconds (tick-rate independent).
3. **Deterministic CLI**: Run `python3 tools/hit_feel_scaler.py --sprite-height <px> --tick-rate <hz> --weight <light|standard|heavy> --format <json|godot|unity>` instead of doing manual arithmetic.

## Attack Weight Guidelines

- **Light / fast multi-hit**: Reduce `stop_ticks` to `2-3`, `knock_px` to `50-65%`, `shake_px` to `1-2` px, `drops` to `6`. Avoids freezing a 3-hit combo for a quarter second.
- **Standard melee**: Use baseline (`stop_ticks = 5`, `knock_px = 12`, `shake_px = 3`, `drops = 10`).
- **Heavy / charged strike**: Increase `stop_ticks` to `7-8`, `knock_px` to `150%`, `shake_px` to `4-5` px, `drops` to `16`.
- **Killing blow**: Increase freeze (`9` ticks), burst `28` particles in `360` deg, yellow damage number, and `0.3` time scale for `12` ticks post-freeze.

## A/B Isolation Rule

Setting any single parameter to `0` (and `kill_slow = 1.0` or `kill_slow_ticks = 0`) turns only that effect off. If the user wants to test effects cumulatively (like the 10-hit slime progression), start with `tools/presets/disabled_all_zero.json` and enable one effect at a time starting with `stop_ticks` (the highest-impact effect).
