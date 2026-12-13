# UV-Mapped Sprite Algorithm and Tuning Reference

## Lookup Frame Channel Packing

Each lookup frame is an RGBA `uint8` texture matching the frame dimensions (up to 256 x 256 px):

| Channel | Value | Meaning |
| --- | --- | --- |
| `R` | `0..255` | Plain integer `x` coordinate in frame 0 (skin texture) |
| `G` | `0..255` | Plain integer `y` coordinate in frame 0 (skin texture) |
| `B` | `255` or `0` | `255` if the drawn pixel is line art (outline); `0` otherwise |
| `A` | `255`, `128`, or `0` | `255` = body pixel, `128` = 5 px margin pixel for extras, `0` = empty |

Note: For small sprites (e.g., 44 x 44 px), raw `R` and `G` values only reach 43, so raw lookup PNGs look nearly black when viewed directly. Stretch channels for visual inspection only; never save stretched values as runtime lookup data.

## Tuned Default Parameters

Tested on an 8-frame 44 x 44 px walk cycle (bake time ~0.3 s in Python with `numpy` + `scipy`):

| Constant | Default | Role |
| --- | --- | --- |
| `RADIUS` | `10` px | Circular search radius (`dy^2 + dx^2 <= RADIUS^2`) from frame 0 |
| `PATCH` | `5` px | `5 x 5` box-mean patch comparison window and median smoothing window |
| `ALPHA_WEIGHT` | `160.0` | Weight of binary solid mask alongside `0..255` RGB channels so edges match edges |
| `MOVE_COST` | `6.0` | Penalty per `px^2` of displacement (`6 * |d|^2`) to prefer the nearest good match |
| `SMOOTH_COST` | `60.0` | Penalty per `px^2` of disagreeing with 5 x 5 solid-neighbor median (`60 * |d - med|^2`) |
| `ROUNDS` | `2` | Number of median-smoothing passes |
| `LINE_TOLERANCE` | `24` | Max per-channel RGB distance from outline color to flag `B = 255` |
| `LINE_SHARE` | `0.03` | Minimum fraction of solid pixels for outline color candidates (darkest by `0.3 R + 0.59 G + 0.11 B`) |
| `MARGIN` | `5` px | Euclidean distance outside frame 0's body reserved for small extras (`A = 128`) |
| `MAX_SHIFT` | `3` px | Max whole-pixel alignment shift (`+-3` in x and y = 49 candidates; ties favor smallest shift) |
| `SMALL_GAP` | `4` px | Interior 8-connected empty patches `<= 4 px` (or 1 px thin) filled from nearest painted pixel |

## Why Patch Matching + Smoothing Matters

Measured on frames 1..7 of the reference 44 x 44 px walk:

| Matcher | Right Color | Neighbors Stay Neighbors |
| --- | --- | --- |
| Single-pixel color | 100% | 92% |
| Patch match (5 x 5) | 90% | 94% |
| Patch match + 2x smoothing | 91% | 97% |

- **Neighbors-stay-neighbors score** is the share of horizontally and vertically adjacent solid pixel pairs whose looked-up `(x, y)` addresses differ by at most 2 px in `x` and 2 px in `y`.
- Judge the baker by the neighbor score and a checker texture, never by color accuracy alone. Single-pixel matching gets 100% color match while scrambling any patterned or repainted texture.

## Why Margin Pixels Must Anchor to Frame 0

Each empty frame-0 pixel `t` within `MARGIN` (5 px) of frame 0's body is tied to its nearest frame-0 body pixel `a`. In frame `k`:

1. Compute `went[a]` = mean of `(p - lookup[p].xy)` over body pixels `p` in frame `k` that read `a`.
2. For any frame-0 body pixel `a` hidden in frame `k`, copy `went` from the nearest visible frame-0 body pixel.
3. Smooth `went` with a 5 x 5 per-axis median over frame 0's body.
4. Iterate margin pixels `t` farthest-first (so closer margin pixels win collisions), compute `q = t + went[a]`, and write `(t.x, t.y, 0, 128)` at `q` if inside the frame and not covered by frame `k`'s body.

Anchoring to frame `k`'s nearest pixel instead of frame 0's causes nearby moving items (such as an axe passing near a helmet) to hijack and bend helmet horns.

## Scaling Beyond 256 x 256 px or Faster Motion

- **Frames larger than 256 px**: Store `x` and `y` in a 16-bit texture (`RG16` / `RGBA16`), or split `x` and `y` across two 8-bit channels each (with outline/body packed into a separate mask texture).
- **Larger art pixels or wider strides**: Increase `RADIUS` (e.g., `14..16`) if limbs travel more than 10 px from frame 0, and consider `PATCH = 7` on high-res sprites (64..128 px). Re-check the neighbor score after changing parameters.
