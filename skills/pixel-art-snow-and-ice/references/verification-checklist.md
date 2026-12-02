# Verification Checklist

Run these checks (manually or via `tools/verify_winter_bake.py`) after implementing or modifying the winter system:

1. **Identity at summer (`stage = 0`, `winter = 0.0`, `freeze = 0.0`)**
   - Every rendered pixel matches the original summer art (within 0 or 1/255).

2. **Ground Stage 1 cluster quality**
   - Stage 1 covers `< 3.0%` of valid ground (reference: `1.8%`).
   - Majority (`> 50%`, reference `~76%`) of Stage 1 pixels touch at least one other Stage 1 pixel (clusters with ~24% loose/stray pixels).

3. **Ground stage distribution (reference targets)**
   - Stage 1: `~1.8%`, Stage 2: `~7.2%`, Stage 3: `~48.7%`, Stage 4: `~39.1%`.
   - Open ground receives more Stage 1 snow than sheltered ground under trees.

4. **Exclusion masks**
   - Water pixels (`never`) get `0` ground snow pixels across all stages.
   - Trodden path line stays at least `90%` clear (reference: `98%`).

5. **Single-frame transitions**
   - Each stage switches on in a single frame with zero alpha interpolation.

6. **Prop caps**
   - Stage 1 covers `~22%` of cap pixels, Stages 1+2 cover `~58%`.
   - No cap pixel sits deeper than `6` rows below its detected surface.
   - Top dark outline pixel remains intact.

7. **Pond freeze**
   - At `freeze = 0.0`: `0%` of water pixels are ice.
   - At `freeze = 0.5`: shore is frozen, pond center remains open.
   - At `freeze = 1.0`: `100%` of water pixels are ice.

8. **Snowfall**
   - At `t = 0.0` s: `0` flakes visible on screen.
   - Flakes enter from top within the first second (~22 by `0.3` s).
   - Non-vanishing flakes rest for `0.55` s at their landing row as `1 x 1` px.
   - After stop time + max fall/rest cycle, `0` flakes remain on screen.
