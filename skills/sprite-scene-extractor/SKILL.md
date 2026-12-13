---
name: sprite-scene-extractor
description: Extract pixel-exact, animation-ready RGBA game sprites and placement coordinates from a single AI-generated pixel art scene using clean-plate differencing. Use when the user wants to separate props from a generated game scene, turn flat pixel art scenes into layered assets, cut out props at exact coordinates, clean up sprite halos/shadows, or slice AI-generated animated sprite sheets.
---
# sprite-scene-extractor

Extract individual, scale-matched RGBA sprites and exact scene coordinates from one AI-generated pixel art scene by generating a clean-plate edit and computing the pixel difference inside per-prop bounding boxes.

## When to Use

- The user generated a 2D pixel art game scene and wants individual props (bushes, lanterns, signs, chests, doors, crates) separated for animation.
- Generating props individually produced mismatched palettes, lighting, or pixel scales.
- The user has a `scene.png` and a prop-removed `plate.png` and wants automated cutting, cleanup, and placement manifest export.
- The user needs multi-pose animated characters or animals (e.g., chickens, NPCs) style-matched to an existing scene.

## Workflow

### Step 1: Generate the Scene as a Game Screenshot

Ask the image model for an in-game screenshot rather than an illustration, and explicitly request props as separate game sprites on a fixed pixel grid (for example, 16x16 tileset, ~32px player scale, 480x270 canvas for 16:9). This forces flat color blocks, clear dark outlines, and props standing on top of the ground rather than painted into it.

Use `tools/prompt_builder.py scene` or consult `references/prompt-patterns.md` to build the prompt. Pick your single best result before moving to Step 2, because the clean-plate edit only aligns pixel-for-pixel with the exact image it was generated from.

### Step 2: Generate the Clean Plate in One Edit

Edit the chosen scene image to remove every prop you plan to animate. In the edit prompt:

- Name every prop to remove explicitly.
- State what fills in behind each prop (grass, house wall, stone base, dirt street).
- State what must stay untouched (for example, keep the wooden post and arm while removing only the hanging iron lantern; keep the iron bracket bar while removing the hanging sign).
- End with a strict lock clause: "Change nothing else: keep every other pixel... exactly where they are, same size, same pixel art style."

Use `tools/prompt_builder.py remove` to generate this prompt. Do not try a magenta chroma-key edit on busy scenes, because image models typically recolor the grass magenta and leave the props intact.

### Step 3: Compute the Pixel Diff and Define Rough Boxes

Download both `scene.png` and `plate.png` at identical resolution (e.g., 480x270). Run the diff analyzer to inspect what changed and generate candidate rough boxes:

```bash
python3 tools/spritecook_cli.py diff --scene scene.png --plate plate.png --out-dir out/diff
```

AI edits redraw the full frame, causing 1-pixel edge shifts along roofs and walls. Never blind-cut the entire diff globally; inspect `out/diff/diff_overlay.png` and review or refine `out/diff/boxes.json` (see `assets/boxes.template.json` for schema).

### Step 4: Cut Out Each Prop at Exact Coordinates

Run the batch extractor using your verified `boxes.json`:

```bash
python3 tools/spritecook_cli.py extract --scene scene.png --plate plate.png --boxes out/diff/boxes.json --out-dir out/sprites
```

For each box, `scripts/prop_extractor.py` computes the L1 RGB difference, smooths single-pixel noise with a 3x3 uniform filter (`threshold=70`), selects the largest connected component, applies 2 iterations of binary closing and hole filling, and saves both the cropped RGBA PNG and its exact `(x, y)` scene coordinates in `out/sprites/scene_manifest.json`.

### Step 5: Trim Artifacts and Visually Verify

Props often pull along adjacent edited pixels: support bars/arms, ground-color rims (green grass on chests/lanterns), and shadows or glows. Run the cleanup script with per-prop rules and generate a visual inspection sheet:

```bash
python3 tools/spritecook_cli.py clean --manifest out/sprites/scene_manifest.json --scene scene.png --plate plate.png --rules out/diff/boxes.json --out-dir out/cleaned
```

Always inspect the generated `inspection_sheet.png` by eye before finalizing. See `references/cleanup-heuristics.md` for safe rim and shadow thresholds, especially around foliage.

Re-composite the cleaned sprites onto `plate.png` to verify exact alignment:

```bash
python3 tools/spritecook_cli.py compose --plate plate.png --manifest out/cleaned/scene_manifest.json --out out/verified_composite.png
```

### Step 6: Generate and Slice Moving Entities Separately

Moving entities (such as walking animals or characters) need multiple poses and often extract muddily from a single frame. Generate them as an MxN pose grid (e.g., 2x2) using the clean street/scene as the sole style reference, then slice, scale-check, and align facing directions:

```bash
python3 tools/spritecook_cli.py slice-sheet --sheet chickens_2x2.png --rows 2 --cols 2 --target-height 20 --flip-cells 0,1,2 --out-dir out/chickens
```

## Gotchas

- Never mix two different scene generations between `scene.png` and `plate.png`. Dimensions and pixel grids must match 1:1.
- Never omit "what stays" in the clean-plate edit prompt, or the model will erase posts, brackets, and wall mounts along with the props.
- Never run aggressive automatic shadow removal on dark green bushes sitting on green grass without checking `inspection_sheet.png`, because dark foliage pixels mimic ground shadows and can get punched with holes.
- Always verify animated sprite sheet scale against the scene's target pixel height (e.g., 20px hen vs 32px player) and check pose facing directions, as models frequently flip some cells horizontally.

---

## Integrated Skillset (sub-skills, scripts & tools)


| Sub-skill | Use it for |
|---|---|
| [`sprite-cleanup-inspector`](sprite-cleanup-inspector/SKILL.md) | Inspect, trim, de-halo, and QA-check extracted pixel art RGBA sprites and sliced animation sheets. |
| [`sprite-prompt-architect`](sprite-prompt-architect/SKILL.md) | Craft structured pixel-art prompts for generating 2D RPG game scenes, single-edit clean-plate prop removals, and style-matched animated sprite sheets. |

**Bundled resources:** `assets/` · `references/` · `scripts/` · `tests/` · `tools/`

Original skillset overview: [`SKILLSET-README.md`](SKILLSET-README.md). Read the matching sub-skill before running its tools; tool CLIs are relative to this skill folder.
