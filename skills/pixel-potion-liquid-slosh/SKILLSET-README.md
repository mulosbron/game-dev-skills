# Pixel Potion Liquid Slosh — Skillset

One skill: **pixel-potion-liquid-slosh** — makes the painted liquid inside pixel-art potions/bottles in games behave like a real liquid: it tilts sideways when accelerating, bounces and wobbles back to level when stopping, and bounces when set down; all while keeping full pixel sharpness.

Source: SpriteCook blog post "Pixel art potion liquid slosh" (2026-11-26)
https://www.spritecook.ai/blog/pixel-art-potion-liquid-slosh

## Contents

```
pixel-potion-liquid-slosh/
  SKILL.md                      # skill definition: when and how to use it
  reference/
    algorithm.md                # all constants, spring math, fill-line search, shading rules
    testing.md                  # acceptance tests and the test drag vector
  scripts/
    potion_liquid.gd            # Godot 4.6 script (Sprite2D, paints its own texture)
    liquid_sim.py               # standalone Python reference + automated tests
```

## Installation

Copy the folder:
- Claude Code / Cursor: under `.claude/skills/` or `~/.claude/skills/`
- Kimi: under `.agents/skills/`

## Verification

`python3 pixel-potion-liquid-slosh/scripts/liquid_sim.py` — test results
(cross-checked against the published Godot results):

- tilt on test drag 44.2° (expected ~44°)
- bounce on set-down 1.44 px (expected 1.44 px)
- ~9–10 direction changes when held, level after 2.95 s (expected 10 / 2.95 s)
- kick(2,20): 9.8° tilt, level at ~1.4 s (expected 9.9° / 1.18 s)
- while moving, the liquid pixel count deviates from the target by at most 1 px
