# Verification Checklist

Run these checks on every pond water implementation before marking the task complete:

- [ ] **Palette Purity:** Every pixel written by the six water layers (before compositing leaves and lily pads) is an exact color from the 10-tone palette. Zero alpha-blended or interpolated colors.
- [ ] **Exact Loop Seam:** Rendering at raw `t` and at `t + 5.0` produces byte-for-byte identical frames (do not pass `t % 5.0` to mask non-integer cycles).
- [ ] **Depth Bands:** `depth > 7` produces tone `1`, `depth < 3` produces tone `3`, otherwise tone `2`.
- [ ] **Sky Light Scaling:** Inside `depth >= 3`, tone `3` begins at `sky_row_1` (`14` on a 60 px pond) and tone `4` begins at `sky_row_2` (`28` on a 60 px pond).
- [ ] **Reflection Geometry:** An 80 px tall sprite yields a 44-row reflection (`floor(r / 0.55) < 80`). Rows `0..2` have `dx == 0`, rows `3..29` have `|dx| <= 1`, rows `>= 30` have `|dx| <= 2`.
- [ ] **Reflection Tones:** Darkest 15% of opaque tree/bush pixels map to tone `0`, luminance `< 110` maps to tone `1`, brighter pixels map to tone `2`. Darker tone wins on overlap.
- [ ] **Damp Ground & Edges:** Damp ground is `82%` brightness and strictly outside the water mask. Lapping dashes step from `2 px` to `3 px` and back twice per `5 s` loop, excluded within `2 px` of solid objects.
- [ ] **Back Bank Quietness:** Back bank mirror populates rows `1, 2, 3, 4, 6` below `far_row[x]`. Rows `1..3` never wobble; rows `4` and `6` wobble by at most `1 px`. No bright tone-5 lapping on the far bank.
- [ ] **Life Timings:**
  - Ripple ring runs 5 frames x `0.2 s` (`1.0 s` total) and vanishes; frames 4 and 5 show only top/bottom arcs (`|dy| >= ry / 2`).
  - Glints last `0.6 s` with `1 -> 3 -> 5 -> 4(split) -> 2(ends)` px profile (~2.4 lit simultaneously out of 20).
  - Leaves fall `1.2 s`, float `3.0 s` at `3 px/s` with 1 px shadow below and tone-5 pixel behind, then sink `0.6 s`.
  - Lily pads drop `1 px` when `sin(phase(t, 1) + 1.7 * k) > 0.4` with a `1 px` tone-0 shadow below.
- [ ] **Flat Baseline:** Disabling all six layers yields a single flat tone (`tone 2`) across the entire water mask.
