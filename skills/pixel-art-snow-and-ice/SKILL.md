---
name: pixel-art-snow-and-ice
description: Add staged winter snow, sprite snow caps, cooler lighting, freezing water ice, and landing snowfall to any 2D pixel art game without creating a second set of winter art. Use when the user asks to add snow, winter seasons, freezing ponds or rivers, snowfall particles, or weather shaders to a 2D pixel art project in Godot, Unity, or custom engines.
---
# 2D Pixel Art Snow and Ice

Add a complete, bake-once winter system to an existing 2D pixel art game using only summer art. Snow settles in hard single-frame stages on the ground and on top of props, water freezes inward from the shore, light shifts cooler, and snow falls and lands across depth rows.

## When to Use

- The user wants winter or snow in a 2D pixel art game without redrawing winter sprites or tilesets.
- The user asks for staged snow accumulation, tree or prop snow caps, freezing ponds, blue winter shadows, or top-down snowfall.
- The user wants deterministic, low-cost load-time baking paired with lightweight per-frame shaders.

## Workflow

### 1. Audit the Project First

Before writing any code, inspect the project structure and identify:

- Engine and scripting language (Godot 4, Unity, GameMaker, Love2D, custom).
- Native pixel resolution, camera setup, and scaling filter (must stay nearest/point).
- Ground rendering method (single image, TileMap, or layered sprites).
- Which props are separate sprites (trees, bushes, rocks, fences, pond stones) vs. baked into the ground.
- How water and cast shadows are drawn.
- Existing weather, season, or time-of-day controllers to hook into.

If no weather or season trigger exists yet, ask the user what should drive winter progression. Implement ground snow and prop caps first; ask before adding ice or snowfall if the user did not request them.

### 2. Build the Ground Snow Bake and Mask

- Derive a mask from trees, paths, and water encoding `shelter` (0 to 1), `path` (0 to 1), and `never` / `clusters_only` flags.
- Scale seed counts proportionally to ground area (`55` base seeds per `57,600` px).
- Bake a 2-channel lookup texture (`R` = stage `0..4`, `G` = palette index `0..4`) once at load using a deterministic seeded hash of `(x, y)`.
- For TileMaps, always bake in world pixel coordinates with a world-position hash so repeated tiles do not snow identically.
- See `references/math-and-palettes.md` for exact formulas, percentiles, roughness rings, holes, and lone specks.

### 3. Build Prop Snow Caps

- Run the cap baker on every transparent-background sprite (trees, bushes, rocks, grass, pond stones).
- Detect surfaces from sprite top edges AND internal lit leaf clumps (brightness rising > 28 of 255 over 2 rows).
- Apply prop-specific cap depth: `4.5` rows (big trees), `3.5` (thin trees), `3.0` (bushes, rocks), `2.0` (grass).
- Exclude the bottom 10% of each sprite's brightness range and keep the top outline pixel dark.
- Rank cap pixels into 3 stages (22%, 58%, 100%).

### 4. Apply Per-Frame Snow and Winter Light Shader

- Sample the baked `snow_map` with nearest/point filtering.
- Cool non-snow pixels toward grey-blue using `cool_amount` (`k` from 0 to 1; sprites use `0.8 * k`).
- Switch snow pixels on in a single frame whenever `baked_stage > 0 && baked_stage <= current_stage`. Never alpha-fade snow stages in.
- Shift cast shadow multiply tint from `(0.56, 0.62, 0.74)` in summer to `(0.66, 0.74, 0.92)` in winter.

### 5. Add Freezing Water Ice (When Requested)

- Capture a still copy of the water so ripples and reflections stop moving once frozen.
- Keep rocks or objects poking out of water as separate sprites with caps, never as ice.
- Bake shoreline distance field `d`, 5 ice tones (one step lighter than water), diagonal glare lines every 46 px, 5 branching cracks (last 20% of freeze), and 3-stage shore-first snow drifts.

### 6. Add Landing Snowfall (When Requested)

- Spawn 3 depth layers (`150` @ 24 px/s, `105` @ 34 px/s, `40` of 2 px @ 48 px/s) with sway and drift.
- Start every flake above the screen at its own offset so snowfall enters naturally rather than popping in.
- Assign each flake a landing row (18 px down to screen bottom), rest `0.55` s on landing (one in three vanishes), then recycle until its stop time.

### 7. Drive Uneven Stage Timings and Verify

- Switch ground and foliage as two separate groups on uneven timings (never alternating on a fixed beat).
- Run the automated checks in `references/verification-checklist.md` (or `tools/verify_winter_bake.py`).

## Gotchas

- Smooth fades look like a translucent filter; hard single-frame stage switches look like snow landing.
- Uniform circular blobs look artificial; always vary cluster radius, aspect stretch, edge noise, loose pixel rings, and interior dark-pixel holes.
- Foliage switching right before ground every cycle creates an obvious tik-tak rhythm; stagger timings unevenly.
- Ice built from animated live water keeps rippling under frozen pixels; always freeze a still snapshot.
- Baking TileMaps per tile causes visible grid repetition; bake in world pixel coordinates.

---

## Integrated Skillset (sub-skills, scripts & tools)


| Sub-skill | Use it for |
|---|---|
| [`pixel-ice-pond-freezer`](pixel-ice-pond-freezer/SKILL.md) | Freeze 2D pixel art ponds, lakes, and rivers inward from the shoreline using a baked distance field, still water snapshot, 5-tone ice palette, moving rim, diagonal glare lines, procedural cracks, and 3-stage ice snow… |
| [`pixel-snow-ground-baker`](pixel-snow-ground-baker/SKILL.md) | Bake 4-stage procedural ground snow maps for 2D pixel art games using shelter masks, anisotropic cluster seeds, noise-roughened rings, dark-pixel holes, and luminance-matched palettes. |
| [`pixel-snow-prop-caps`](pixel-snow-prop-caps/SKILL.md) | Bake 3-stage snow caps onto 2D pixel art sprites (trees, bushes, rocks, grass, fences, roofs, pond stones) by detecting sprite tops and internal lit leaf clumps. |
| [`pixel-snowfall-particles`](pixel-snowfall-particles/SKILL.md) | Implement top-down 2D pixel art snowfall with 3 depth layers, staggered entry from above the screen, individual landing rows, brief ground rest, wind sway, and clean stop-time clearing. |

**Bundled resources:** `prompts/` · `references/` · `scripts/` · `tools/`

Original skillset overview: [`SKILLSET-README.md`](SKILLSET-README.md). Read the matching sub-skill before running its tools; tool CLIs are relative to this skill folder.
