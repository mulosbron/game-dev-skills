---
name: interactive-tall-grass
description: Implements interactive tall grass for top-down 2D pixel art games with y-sorted tufts, damped-spring leaning, trample flattening and regrowth, rustle leaf specks, and per-column pixel-art wading cuts. Use whenever adding walkable/wadeable tall grass or foliage interaction to Godot, Unity, or custom 2D pixel-art games.
---
# Interactive Tall Grass

Replace flat floor-tile grass with individually y-sorted tall grass tufts that react to the player: tufts in front hide the player's lower body with a dynamic per-column wading cut, nearby tufts lean away on a damped spring, stepped-on tufts flatten and darken temporarily, and initial contact triggers a brief rustle shake + leaf speck burst.

## Phase 1: Project Inspection (Mandatory Before Writing Code)

Inspect the target project first and adapt to existing architecture rather than rewriting it:

1. **Engine & version**: Identify Godot, Unity, Phaser, custom engine, etc.
2. **Current grass & ground rendering**: Check whether grass is a TileMap layer, a single large texture, or individual sprites. **If grass is currently one big texture, ask the user before splitting it into individual tufts.**
3. **Draw order**: Check whether y-sorting is already enabled (`Node2D.y_sort_enabled` in Godot, `CustomAxis (0,1,0)` in Unity, or manual base-y sorting).
4. **Player sprite metrics**: Measure player sprite dimensions (`W × H`), pixel scale, and exact feet anchor position in the frame.
5. **Fixed tick rate**: Confirm fixed update frequency (reference constants assume **60 ticks/sec**; scale if different).

Keep the project's existing art style and sprite sizes. Run `tools/param_scaler.py` when player height differs from the 32 px reference.

## Phase 2: Core Mechanics Architecture

Read `references/physics-and-wading-spec.md` for exact equations and constants.

1. **Individual Y-Sorted Tuft Sprites**:
   - Each tuft is its own small sprite (reference: `16 × 18 px`, ~half player height) with its origin at its **bottom-center base**.
   - Place a flat dark-green ground underneath the patch so gaps between leaning/trampled tufts read as depth.
   - Sort the player as if their feet were **`sort_offset = 1 px` higher** so tufts level with the player's feet draw in front.
2. **Damped Spring Lean**:
   - Trigger zone: `|dx| < 12` and `-4 < dy < 10` (`dx = tuft.x - feet.x`, `dy = tuft.y - feet.y`).
   - Lock `side` (`+1` or `-1`) on first entry and keep it until the player leaves the zone (prevents snapping when walking straight through).
   - Limit front tufts (`dy > -1` and `|dx| < 9`) to `±2 px` lean so they keep covering the player's legs.
   - Integrate a 2.6 Hz damped spring (damping ratio 0.22), clamped to `±8 px`.
   - Render lean by shifting each row sideways by **integer-rounded** pixels: `round((lean + shake) * ((h2 - 1 - r) / (h2 - 1))^1.6)`. Skip shift when `|lean + shake| < 0.5`.
3. **Trample & Regrowth**:
   - Trigger zone: `|dx| < 7` and `-10 < dy <= -1` and `not tuft.edge`.
   - `press` ramps `0 → 1` in `0.12 s` (8 ticks at 60 Hz) and recovers `1 → 0` in `0.7 s`.
   - Height scales by `1 - 0.67 * smoothstep(press)` (18 px → 6 px), multiplied by `1 - 0.1 * cover` for covering tufts.
   - Swap to `dark1` when `press > 0.3` and `dark2` when `press > 0.6`.
   - Never flatten `edge` tufts (tufts with open ground directly above them on screen).
4. **Rustle Shake & Leaf Specks**:
   - When `|target| > 1.5` and `now - tuft.touch > 0.7`, set `tuft.touch = now` and emit a particle burst event. While still pushing, clamp `tuft.touch = max(tuft.touch, now - 0.5)` so it does not re-trigger continuously.
   - Horizontal shake: `1.3 * sin(age * 55 + phase * 6) * max(0, 1 - age / 0.35)`.
5. **Dynamic Per-Column Wading Cut**:
   - Collect opaque pixels of all tufts **in front** (`tuft.y > feet.y - sort_offset`) overlapping the player's frame.
   - Per column `c`, set `cut[c] = top_grass_row + 2` (or `frame_height` if no grass).
   - Smooth across a 5-column window (`c-2 .. c+2`, mirrored at edges) taking the minimum (highest) cut.
   - Clamp so no column hides more than 13 rows above the player's lowest opaque row (`cut[c] = max(cut[c], lowest_opaque_row + 1 - 13)`).
   - Clear player pixels at `y >= cut[c]`, then remove any 8-connected player pixel islands smaller than `12` pixels.
6. **Master Toggle**:
   - Expose a single `enabled` boolean flag that disables lean, trample, and wading cut cleanly.

## Phase 3: Engine Implementation & Art

- For art preparation (cutting tufts, 10-row solid fill, `dark1`/`dark2` ramp darkening, SpriteCook MCP), load `tall-grass-art-prep`.
- For Godot 4.6, Unity, or custom engine integration details, load `tall-grass-engine-adapter` and copy/adapt from `scripts/`.

## Phase 4: Mandatory Verification

Verify against every benchmark in `references/pitfalls-and-qa.md` (or run `tests/test_tall_grass_spec.py` / `scripts/godot4/test_tall_grass.gd`):
- Spring peak `6.9 px` on tick 11, settle within `0.5 px` of `4.67` from tick 35; release swing `-2.3 px`, settle within `0.5 px` of `0` from tick 36.
- Trample `press = 1` / `6 px` height on tick 8; recovers to `18 px` on tick 37 and `press = 0` on tick 42.
- Wading never exceeds 13 hidden rows and leaves zero 8-connected crumbs `< 12 px`.
- Walking up through freshly trampled grass reveals more of the player's legs than walking down, with no straight horizontal cut line.
- `enabled = false` leaves grass static and player frame uncut.

---

## Integrated Skillset (sub-skills, scripts & tools)


| Sub-skill | Use it for |
|---|---|
| [`tall-grass-art-prep`](tall-grass-art-prep/SKILL.md) | Prepares pixel-art tall grass tuft sprites for interactive wading systems—cutting 4 tufts from existing grass art or generating exact-size tufts via SpriteCook MCP, enforcing a solid lower base, and creating 1-step and… |
| [`tall-grass-engine-adapter`](tall-grass-engine-adapter/SKILL.md) | Adapts the interactive tall grass system (y-sorting, spring lean, trample, rustle, wading cut) to Godot 4.6, Unity 2D, or custom 2D game engines. |

**Bundled resources:** `prompts/` · `references/` · `scripts/` · `tests/` · `tools/`

Original skillset overview: [`SKILLSET-README.md`](SKILLSET-README.md). Read the matching sub-skill before running its tools; tool CLIs are relative to this skill folder.
