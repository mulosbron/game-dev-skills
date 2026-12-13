---
name: game-enemy-death-effects
description: Add and tune six 2D game enemy death effects (custom death animation, flash and poof, knockdown, hit-directional dissolve with embers, hop-and-sink through floor, and rising ghost) with kill hit-stop, shaders, and 60 Hz tick verification. Use whenever the user asks to add enemy death effects, improve enemy kills, animate enemy deaths, build dissolve/poof/knockdown/sink/ghost death VFX, or tune death timings in Godot, Unity, Phaser, Canvas, Pygame, or a custom 2D engine (also triggered by Turkish requests like dusman olum efekti, dusman olunce kayboluyor, dissolve efekti, olum animasyonu, hayalet efekti, knockdown efekti).
---

# Game Enemy Death Effects

Replace instant enemy deletion on zero HP with six shippable 2D death effects, complete with kill hit-stop, sprite-size scaling, shader code, and deterministic 60 Hz tick verification.

## When to Use

- The user wants enemies to react and play a death effect instead of disappearing instantly when health reaches zero.
- The user asks to implement any of the six classic 2D death styles: custom death animation, flash and poof, knockdown, hit-directional dissolve, floor sink, or rising ghost.
- The user wants enemy death timings, shaders, particles (smoke, dust, embers), or hit-stop tuned to their sprite size and engine.
- The user asks to verify enemy death state transitions tick by tick at 60 Hz.

## Step 1: Inspect the Project Before Writing Code

Audit the existing codebase first and never replace the user's art or rewrite unrelated systems:

1. Identify the game engine (Godot, Unity, Phaser, Canvas, Pygame, or custom) and sprite rendering setup (node/component type, animations, shader support, draw order).
2. Check sprite dimensions (height in pixels) and origin/pivot placement (bottom-center feet vs. center).
3. Check how enemies currently die (immediate free/destroy, existing death state, signals/events) and whether killing blows already trigger hit-stop, hurt flash, or slow motion.
4. Ask the user two concrete questions before building all six styles:
   - Which of the six death styles do they want implemented, and which enemies should use each style?
   - If enemies have no death handling yet, confirm how the new death state should hook into their health/damage flow.

## Step 2: Core Lifecycle Architecture

Keep all six styles behind a single uniform lifecycle so any enemy can swap styles cleanly:

- **Single Entry Point:** Expose `die(style, hit_point)` on the enemy (or a dedicated death controller component).
- **Disable First, Free Last:** On the killing blow, immediately disable the enemy's hitbox, hurtbox, and AI, but do NOT delete/free the entity yet. Keep it alive until the death effect emits a `gone` signal/event, then let the caller free it.
- **Kill Hit-Stop Preamble:** Start the death timer when the killing blow's hit-stop ends. Baseline hit-stop (skip any part the game already does): freeze for 9 ticks showing the hurt pose, pure white for the first 3 ticks, pushed back 1 px, then run 0.2 s at half speed.
- **Game-Time Clock:** Accumulate `age += dt` using scaled game time (not wall clock) so slow motion naturally stretches the opening of the death.
- **Epsilon Tick Quantization:** Always convert seconds to ticks or steps with `steps(t, size) = int(t / size + 1e-6)` to avoid floating-point off-by-one errors (without `1e-6`, `4 / 60` rounds down to 3 instead of 4).
- **Expose Settings:** Make all durations, speeds, angles, thresholds, and pixel distances tweakable settings/exports (not hardcoded magic numbers).

## Step 3: Choose and Scale the Six Death Styles

All baseline pixel distances assume a **32 px tall enemy at 60 ticks/s**. Scale pixel values proportionally by `sprite_height / 32.0` and keep all durations unchanged. Run `scripts/generate_death_config.py --sprite-size <px>` to compute scaled parameters for any engine.

| Style | Visual Behavior | Key Baseline Numbers (32 px, 60 Hz) | Extra Art Needed |
| --- | --- | --- | --- |
| **1. Animation** | Play enemy death frames, lie still, fade out | 0.075 s/frame, dust on landing, lie to 0.92 s, fade 0.26 s (gone 1.18 s) | Per-enemy death frames |
| **2. Flash & Poof** | Blink white, then 7-blob outlined smoke puff | 0.36 s blinks (4 white / 4 normal), 0.62 s puff drifting up 7 px (gone 0.98 s) | Hurt pose only |
| **3. Knockdown** | Step-rotate to 90 deg about center, bounce, blink out | 15/35/60 deg (0.05 s each) then 90 deg, 1 px bounce, 3 px sink, blink at 0.6 s (gone 1.04 s) | Hurt pose only |
| **4. Dissolve** | Shader sweep from hit point with bright edge + embers | 0.3 * 3 px noise + 0.7 * hit distance, threshold -0.12 to 1.12 in 0.38 s, 1/14 px embers | Hurt pose only |
| **5. Sink** | Quick upward hop, then fall behind floor line | 150 px/s up, 1400 px/s^2 down (8 px hop), clipped by global `floor_y`, 2 side dust puffs (gone ~0.37 s) | Hurt pose only |
| **6. Ghost** | Turn pale blue see-through, accelerate straight up & fade | 0.06 s tint to 60% opacity, then 34 px up (`v^1.6`) and fade (`1 - v^1.3`) over 0.42 s (gone 0.48 s) | Hurt pose only |

Load detailed math, shaders, and engine code from the bundled references:

- `references/timing-and-math.md`: Exact formulas, puff/dust/ember specs, and scaling rules.
- `references/godot-implementation.md`: Complete Godot 4 script, shader usage, and headless test pattern.
- `references/multi-engine-guide.md`: Adaptation guide for Unity, Phaser/Canvas, Pygame, and custom engines.
- `assets/enemy_death.gdshader` and `assets/death_presets.json`: Drop-in Godot 4 shader and JSON baseline preset.

## Step 4: Handle Art Requirements

- All six styles benefit from a single **hurt pose** frame (recoiling, eyes shut, mouth open) aligned to the exact same bottom-center feet position as the idle sprite.
- Only **Death Animation** requires custom per-enemy death frames, also aligned to the same bottom-center feet origin.
- If the project lacks a hurt pose or death frames, fall back to the idle sprite and inform the user clearly.
- If SpriteCook MCP tools are available in the session, offer to generate them from the idle sprite:
  - Hurt pose: animate a short hurt reaction and extract the most flinched frame to preserve pixel scale.
  - Death animation: prompt the exact sequence (for example, drops weapon, clutches chest, sinks to knees, falls face first), generate 2-3 takes, and let the user pick.

## Step 5: Verify Tick by Tick

Validate the implementation with an automated 60 Hz tick test (or per-style debug keys) and report exact parameter values and where the user can tweak them. Run `scripts/verify_death_timings.py` to check expected checkpoints for any sprite size:

- **Death animation:** Steps from first frame to last (last frame reached by 0.53 s), gone by 1.18 s.
- **Flash and poof:** Exactly 3 white blinks in 0.36 s; puff completely gone at 0.98 s.
- **Knockdown:** Holds 15, 35, 60 deg for 3 ticks each, then 90 deg; first hidden blink at tick 40; gone at 1.04 s.
- **Dissolve:** Body fully discarded at 0.38 s; embers finish before `gone` fires.
- **Sink:** Peaks ~8 px up near 0.1 s; fully below floor at 0.37 s for a 35 px tall sprite.
- **Ghost:** Fully tinted at tick 4 (0.06 s); gone at 0.48 s.

## Gotchas

- **Freeing on the killing blow:** Never delete the enemy when HP hits zero. Disable hitbox and AI first, and free only after the `gone` signal fires.
- **Godot canvas shader double-darkening:** In a Godot `canvas_item` fragment shader, `COLOR` already contains the sampled texture color. Do not multiply `COLOR` by `texture(TEXTURE, UV)` again or the sprite turns dark.
- **Rotating knockdown around feet:** Rotating 90 degrees about the bottom-center feet puts half the sprite underground or off-screen. Always rotate around the sprite center and place the lowest rotated corner back on the floor line (`half_y = abs(w/2 * sin(a)) + abs(h/2 * cos(a))`).
- **Off-by-one blink timing:** Using `int(t * 60)` without `+ 1e-6` makes `4 / 60` evaluate to 3 ticks instead of 4, shifting blinks by a tick.
- **VFX hidden behind sprite:** Smoke, dust, and embers drawn by the enemy node must render in front of the enemy sprite. In Godot, set `show_behind_parent = true` on the child `Sprite2D` (or put VFX on a higher Z-index/layer).
- **UV-based floor clipping on sink:** Clip the sink effect by global/world Y (`world.y >= floor_y`), never by texture UV, or the clip line moves downward with the sprite.
- **Orange dissolve edges:** An orange dissolve edge reads as fire damage rather than generic disintegration. Default to white outer / light-gray inner edges (or the enemy's palette).
