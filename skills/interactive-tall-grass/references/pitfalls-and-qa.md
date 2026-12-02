# Common Pitfalls & Deterministic QA Benchmarks

## Common Pitfalls to Avoid

1. **Y-sort alone leaves player slivers visible**: Gaps between individual tufts expose vertical slices of the player's legs. Always apply the per-column wading cut and 8-connected `< 12 px` crumb removal.
2. **Fixed-height horizontal cut**: Slicing the player at a constant row looks artificial when grass in front is short or freshly trampled. Always derive the cut from the actual drawn tufts in front of the player.
3. **Re-picking lean side every tick**: Recomputing `sign(dx)` every frame makes tufts violently snap left-to-right when the player walks straight through their center. Lock `side` on first entry and clear it only when the player leaves the feel zone.
4. **Front tufts leaning too far**: If tufts directly in front of the player (`dy > -1` and `|dx| < 9`) lean the full 7 px, they uncover the legs they are supposed to hide. Clamp them to `±2 px`.
5. **Slow trample regrowth**: Recovery times over ~1.0 s (e.g., 1.6 s) leave a persistent dark scar across the meadow. Keep `recover_time` at `0.7 s` (under 1 second).
6. **Flattening edge tufts**: Tufts along the top edge of a patch with open meadow behind them look like dark smudges when flattened. Flag `edge = true` during layout and skip trampling them.
7. **Sub-pixel row shifts**: Non-integer horizontal shifts blur or shimmer pixel art. Always round every row offset to whole pixels (`floor(x + 0.5)`).
8. **Re-uploading unchanged textures**: Only rebuild/upload a tuft's GPU texture when its `(width, height, pixel_hash)` actually changes.

## Deterministic Verification Checklist

Count ticks starting from **tick 1** (the first tick after placing the player at the test position, `dt = 1/60`).

| Test | Setup | Expected Pass Criteria |
| :--- | :--- | :--- |
| **Spring Engage** | Single tuft at `dx = 7, dy = -3` | Lean peaks at **~6.9 px** on **tick 11**; stays within **0.5 px of 4.67** from **tick 35** onward. |
| **Spring Release** | Move player far away after settling | Lean swings to **~-2.3 px**; stays within **0.5 px of 0** from **tick 36** onward. |
| **Trample Press** | Player stands at `dx = 0, dy = -3` (`edge = false`) | `press == 1.0` on **tick 8**; drawn tuft height drops from **18 px to 6 px**. |
| **Trample Recover** | Move player far away after press=1 | Drawn height returns to **18 px** on **tick 37**; `press == 0.0` on **tick 42**. |
| **Edge Protection** | Player stands at `dx = 0, dy = -3` (`edge = true`) | `press` remains **0.0** and tuft height stays **18 px**. |
| **Wading Bounds** | Walk through a 59-tuft patch | No column cut is higher than `lowest_opaque_row + 1 - 13`; zero 8-connected pieces `< 12 px` remain. |
| **Directional Wading** | Walk up through freshly trampled grass vs walking down | Walking up reveals more of the player's legs than walking down, with a contoured (non-straight) cut line. |
| **Master Toggle** | Set `enabled = false` | Zero lean, zero press, player frame drawn completely uncut. |
