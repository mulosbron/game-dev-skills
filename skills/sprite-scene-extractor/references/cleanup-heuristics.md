# Sprite Cleanup Heuristics and QA Checklist

Every prop cut out by clean-plate differencing pulls along whatever the edit changed immediately around it. Use these deterministic rules and eye-check safeguards before shipping sprites into a game engine.

## Common Artifacts by Prop Type

1. **Hanging lanterns**: Pull in part of the wooden support arm at the top and a warm glow halo around the body.
   - Fix: Trim top rows (`trim_top`), drop ground-color rim pixels, and enable `remove_glow` so lighting can be rendered dynamically in game code.
2. **Hanging signs**: Pull in the iron bracket bar at the top and a thin sliver of wall behind the bar because the edit redrew the bracket.
   - Fix: Trim top rows (`trim_top`) and optionally erode 1px wall-colored border pixels.
3. **Ground-resting wooden chests / crates**: Pull in a green grass rim along the bottom and side edges.
   - Fix: Enable `drop_colors` targeting the grass RGB palette with `border_only: true` so only outer rim pixels are stripped.
4. **Walking creatures / chickens**: Pull in the dirt shadow under their feet and look muddy in a single frame.
   - Fix: Prefer generating a dedicated 2x2 style-matched sprite sheet (`slice-sheet`). If keeping a static cutout, enable `remove_shadow` and render shadows dynamically in code.
5. **Leafy bushes on grass (HIGH RISK)**: Dark green leaves against green grass have almost the exact same chroma/luminance ratio as a shadow cast on grass.
   - Fix: Set `remove_shadow: false` and `remove_glow: false` on foliage! Inspect `inspection_sheet.png` visually to verify zero holes were punched into the leaves.

## How Shadow and Glow Detection Works

A pixel is likely a shadow or glow of the background when:

- Its normalized RGB chromaticity is very close to the clean-plate pixel at the same `(x, y)` coordinate (low cosine distance or low hue shift), AND
- Its brightness ratio `L_scene / L_plate` is either moderately darker (shadow, e.g. `0.35 <= ratio <= 0.88`) or moderately brighter (glow, e.g. `1.12 <= ratio <= 1.85`).

Because this heuristic is intentionally conservative, keep it restricted to outer border bands (`border_depth: 2` or `3`) unless you are stripping a wide lantern glow halo, and always inspect the before/after strip in `inspection_sheet.png`.

## Eye-Check QA Checklist

- [ ] No leftover support arm, bracket bar, or wall sliver attached to hanging props.
- [ ] No green grass halo or dirt fringe along the base of chests, posts, or lanterns.
- [ ] No accidental holes punched inside dark leaves or dark outlines.
- [ ] Shadows and glows are stripped where dynamic engine lighting/shadows will replace them.
- [ ] Re-compositing cleaned sprites onto `plate.png` places every prop at its exact original pixel coordinate.
