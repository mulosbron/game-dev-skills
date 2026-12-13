---
name: invincibility-frames-2d
description: Implement 2D game invincibility frames (i-frames) with deterministic fixed-tick timing, optional hit stop, safe hurtbox handling, and 13 pixel-accurate visual feedback looks (blink, see-through, fade, flash red, flash white, dark flicker, rainbow, jitter, squash pulse, outline, echo ring, shield bubble, sparkles). Use when adding post-hit damage immunity, damage feedback shaders, or i-frame components to Godot, Unity, or custom 2D game engines.
---
# Invincibility Frames (2D) Skill

Add deterministic post-hit invincibility frames (i-frames) and clear visual feedback to a 2D game so a single enemy cannot drain the player's health bar in a second and players always know when they can be hurt again.

## Mandatory Pre-Implementation Inspection

Before writing any code, inspect the user's project:
1. **Engine & language**: Identify Godot, Unity, GameMaker, Love2D, Phaser, Pygame, custom engine, etc.
2. **Damage pipeline**: Locate where the player takes damage and what damage amounts or existing i-frame timers already exist. Preserve existing damage values and any existing i-frame window unless the user asks to change them.
3. **Update loop**: Check whether gameplay runs on a fixed physics tick (default assumption: **60 ticks/sec**).
4. **Sprite rendering & animation**: Check how the player sprite is drawn (`Sprite2D`, `AnimatedSprite2D`, `SpriteRenderer`, custom canvas) and how animations advance.
5. **Visual look selection**: Present the 13 looks (grouped by Hide, Recolor, Move, Draw Extra) and **ask the user which look they want** before implementing more than one look (unless they requested a full multi-look component).

## Core Mechanics Specification

- **Window length**: `90` ticks (`1.5 s` at `60` ticks/second), counted from the hit tick `k = 0`. Safe on ticks `0..89`; vulnerable again on tick `90`.
- **Non-restarting window**: A hit while `k >= 0` does nothing and **does not restart the timer**. A hit on tick `90` lands and starts a new window.
- **Hurtbox stays active**: Keep the hurtbox/collider enabled and ignore damage inside `hit()` instead of toggling the collider off and on. Toggling colliders misses or double-counts enemies already overlapping the hurtbox.
- **Tick ordering**: Advance the i-frame timer **before** checking damage each physics tick (e.g. `process_physics_priority = -1000` in Godot, `[DefaultExecutionOrder(-1000)]` in Unity) so a hit on tick `90` lands cleanly.
- **Optional hit stop**: `4` ticks freeze at hit (`0` disables it). The game freezes, while the i-frame timer keeps counting so the window still ends on tick `90`.
- **Non-destructive state save/restore**: Save all sprite properties touched by the look (`visible`, `alpha`/`modulate`, `offset`/`position`, `scale`, `material`) on the hit tick (`k = 0`). Each tick, restore saved values first, then apply the look for tick `k`. On tick `90`, restore permanently.
- **Never touch animation frames**: A look only changes visibility, color, alpha, offset, scale, or draws extra overlays—never swap animation frames.
- **Art pixels (texels)**: All pixel measurements are art pixels (texels), not screen pixels. Opaque means `alpha > 0`.

## Reference Files

Load these bundled references as needed:
- `references/looks-catalog.md`: Exact mathematical formulas, RGB colors, outline luminance threshold (`0.3 R + 0.59 G + 0.11 B <= 60`), and rhythm specs for all 13 looks.
- `references/architecture-and-pitfalls.md`: Pseudocode, Godot 4 vs. Unity implementation notes, and the 5 common pitfalls to avoid.
- `references/verification-checklist.md`: Automated and manual checks required before finishing.

## Bundled Assets & Tools

- **Drop-in Godot 4 scripts**: `../scripts/godot/` (`iframes.gd`, `iframes.gdshader`, `iframes_extras.gd`).
- **Drop-in Unity scripts**: `../scripts/unity/` (`IFrames.cs`, `IFramesExtras.cs`, `IFrames.shader`).
- **Python reference spec**: `../scripts/generic/iframes_spec.py`.
- **CLI Tools**:
  - `../tools/scaffold_iframes.py`: Copy Godot or Unity templates into a target project.
  - `../tools/iframe_simulator.py`: Verify tick schedules and export JSON/CSV timelines.
  - `../tools/sprite_previewer.py`: Render animated GIFs / sprite sheets for any PNG sprite.

## Implementation Workflow

1. Inspect the project (engine, damage hook, fixed tick rate, sprite node/component).
2. Confirm the desired look (or confirm whether to install the full 13-look component).
3. Wire the timer first so damage code stays clean:
   - Godot: `if $IFrames.hit(): health -= damage`
   - Unity: `if (iframes.Hit()) health -= damage;`
4. Apply the chosen visual look (or full shader/extras pipeline) ensuring saved state is restored every tick.
5. Verify against `references/verification-checklist.md`:
   - Hit on tick `0` lands; hit on tick `30` is ignored and does not reset timer; hit on tick `90` lands.
   - Look matches its exact rule on ticks `0..89`.
   - On tick `90`, sprite state is identical to pre-hit state and animation never skipped a frame.
   - With look set to `NONE` (or duration `0`), every hit lands and nothing on the sprite changes.

---

## Integrated Skillset (sub-skills, scripts & tools)


**Bundled resources:** `prompts/` · `references/` · `scripts/` · `tests/` · `tools/`

Original skillset overview: [`SKILLSET-README.md`](SKILLSET-README.md). Read the matching sub-skill before running its tools; tool CLIs are relative to this skill folder.
