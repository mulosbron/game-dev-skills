---
name: pixel-water-qa-auditor
description: Audit and verify pixel art pond water implementations against strict pixel-art invariants (exact palette purity with zero blended colors, seamless 5-second loop parity, reflection squash and wobble bounds, layer isolation, and ripple/leaf/glint timing). Use after implementing or modifying any pixel art water shader or renderer.
---

> **Nested sub-skill of [`pixel-art-pond-water`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Pixel Water QA Auditor

Verify that a layered pixel art pond water renderer or shader satisfies every visual and mathematical invariant before shipping.

## When to Use

- After implementing or modifying a pond water shader, CPU renderer, or animation loop.
- When debugging muddy colors, loop seams, detached reflections, or neon shoreline outlines.

## Automated Checks

Run the audit CLI or unit test suite:

```bash
python3 scripts/audit_pond_frames.py --config presets/pond_config_320x180.json
python3 scripts/test_pond_suite.py
```

## Required Invariants

1. **Palette Purity:** Count unique RGB colors across all water pixels before drawing lily pads and leaves. Every water pixel must match one of the 10 configured palette tones (zero interpolated or alpha-blended colors).
2. **Seamless Loop Parity:** Render frame at raw `t` and at `t + LOOP` (do NOT pre-wrap `t % LOOP` in the test harness). Both frames must be pixel-identical across every layer.
3. **Depth and Sky Thresholds:** With only depth enabled, `depth > 7 -> tone 1`, `depth < 3 -> tone 3`, else `tone 2`. With sky enabled, `row >= sky_row_1 -> tone 3` and `row >= sky_row_2 -> tone 4` inside `depth >= 3`.
4. **Reflection Geometry and Wobble:** An 80 px tall sprite produces a 44-row reflection (`floor(r / 0.55) < 80`). Rows `0..2` never shift horizontally (`dx == 0`), rows `3..29` shift at most `1 px`, and rows `>= 30` shift at most `2 px`.
5. **Damp Ground Isolation:** Damp ground pixels are `82%` brightness of original dry ground and never overlap water pixels.
6. **Back Bank Mirror Bounds:** Mirror writes only to rows `1, 2, 3, 4, 6` below `far_row[x]`. Rows `1..3` never shift horizontally; rows `4` and `6` shift by at most `1 px`.
7. **Life Timings:**
   - Drop ripple displays 5 ring frames at `0.2 s` each (`1.0 s` total) and disappears.
   - Glints transition `1 -> 3 -> 5 -> 4(split) -> 2(ends)` px over `0.6 s`, averaging ~2.4 lit at once for 20 glints on a 5 s loop.
   - Leaves fall `1.2 s`, float `3.0 s` at `3 px/s`, and sink `0.6 s`.
   - Lily pads bob `0` or `1 px` downward over a `1 px` tone-0 shadow.
8. **Layer Isolation:** With all six layers disabled, the pond renders as a single flat tone (`tone 2`).

## Gotchas

- Passing `t % LOOP` into the loop-seam test masks fractional-cycle bugs. Always pass raw `t` and `t + LOOP`.
- Checking palette color count after compositing anti-aliased leaves or external sprites produces false positives; audit the water buffer before overlaying external sprites.
