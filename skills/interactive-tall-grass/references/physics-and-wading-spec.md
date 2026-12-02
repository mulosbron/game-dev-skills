# Physics & Wading Technical Specification

Reference baseline: **32 px tall player**, **16 × 18 px tufts**, **60 Hz fixed update** (`dt = 1/60`). Round player feet `(fx, fy)` to whole pixels before computing `dx = tuft.x - fx`, `dy = tuft.y - fy`.

## 1. Per-Tuft State

| Field | Initial Value | Description |
| :--- | :--- | :--- |
| `x, y` | Layout integer | Base-center world coordinate of the tuft |
| `edge` | `bool` | `true` if open ground is directly above/behind on screen (never trampled) |
| `phase` | `float [0, 1)` | Random per-tuft phase so neighbors do not shake in unison |
| `lean` | `0.0` | Current tip horizontal offset in pixels |
| `vel` | `0.0` | Spring angular/linear velocity (px/s) |
| `press` | `0.0` | Trample progress `[0, 1]` |
| `cover` | `0.0` | Covering-tuft height easing `[0, 1]` |
| `touch` | `-9.0` | Last timestamp when rustle was triggered |
| `side` | `0` | Locked lean direction (`-1`, `0`, or `+1`) |

## 2. Per-Tick Update Equations (`dt = 1 / 60`)

Let $\omega = 2\pi \cdot 2.6$.

### Lean Target & Side Locking
If $|dx| < 12$ and $-4 < dy < 10$:
- If `side == 0`: `side = 1` if `dx > 0` (or `dx == 0` and `phase > 0.5`) else `-1`.
- $\text{target} = \text{side} \cdot 7 \cdot \min\left(1, \frac{12 - |dx|}{6}\right) \cdot \min\left(1, \frac{10 - |dy - 3|}{5}\right)$
- If $dy > -1$ and $|dx| < 9$: $\text{target} = \text{clamp}(\text{target}, -2, 2)$ (front tufts keep covering legs).
- Rustle trigger: if $|\text{target}| > 1.5$:
  - If $t - \text{touch} > 0.7$: set `touch = t` and emit `touched` (spawn leaf specks).
  - Else: `touch = max(touch, t - 0.5)` (suppresses repeated rustles while continuously pushing).
Else:
- `side = 0`, `target = 0`.

### Trample (`press`)
- If $|dx| < 7$ and $-10 < dy \le -1$ and `not edge`:
  $$\text{press} = \min\left(1, \text{press} + \frac{dt}{0.12}\right)$$
- Else:
  $$\text{press} = \max\left(0, \text{press} - \frac{dt}{0.7}\right)$$

### Cover Easing (`cover`)
Let $ddy = dy + 1$.
- If $ddy > 0$:
  $$\text{near} = \text{clamp}\left(\frac{11 - |dx|}{3}, 0, 1\right) \cdot \text{clamp}\left(\frac{10 - ddy}{3}, 0, 1\right) \cdot \min\left(1, \frac{ddy}{3}\right)$$
- Else: $\text{near} = 0$.
- $\text{cover} \leftarrow \text{cover} + \text{clamp}(\text{near} - \text{cover}, -\frac{dt}{0.35}, \frac{dt}{0.35})$.

### Damped Spring Integration (Semi-Implicit Euler)
$$a = \omega^2 (\text{target} - \text{lean}) - 2 \cdot 0.22 \cdot \omega \cdot \text{vel}$$
$$\text{vel} \leftarrow \text{vel} + a \cdot dt$$
$$\text{lean} \leftarrow \text{clamp}(\text{lean} + \text{vel} \cdot dt, -8, 8)$$

## 3. Tuft Image Synthesis

1. **Shade selection**: `dark2` if `press > 0.6`, else `dark1` if `press > 0.3`, else `normal`.
2. **Rustle shake**: For $\text{age} = t - \text{touch} \ge 0$:
   $$\text{shake} = 1.3 \cdot \sin(\text{age} \cdot 55 + \text{phase} \cdot 6) \cdot \max\left(0, 1 - \frac{\text{age}}{0.35}\right)$$
3. **Squash height**:
   $$\text{ease\_p} = \text{press}^2 (3 - 2 \cdot \text{press})$$
   $$h_2 = \max\left(1, \text{round}\big(h \cdot (1 - 0.67 \cdot \text{ease\_p}) \cdot (1 - 0.1 \cdot \text{cover})\big)\right)$$
   Resample rows by nearest-neighbor: `src_row = round(i * (h - 1) / (h2 - 1))` for `i in 0..h2-1` (preserves base row `h-1`).
4. **Row-by-row integer shear**:
   Let $L = \text{lean} + \text{shake}$. If $|L| < 0.5$, no shift. Otherwise pad width by `pad = ceil(|L|) + 1` on each side and shift row `r` by:
   $$s(r) = \text{round}\left(L \cdot \left(\frac{h_2 - 1 - r}{h_2 - 1}\right)^{1.6}\right)$$
   Note: use `floor(x + 0.5)` consistently (half-up rounding) to match Godot/Python reference parity.

## 4. Per-Column Wading Cut

Given square player frame `n × n` anchored with bottom-center at `(fx, fy)`:
1. **Front grass mask**: For each tuft with `tuft.y > fy - sort_offset`, blit its opaque pixels into an `n × n` boolean cover buffer.
2. **Column top scan**: For each column `c`, find smallest `y` with `cover[y, c] == true`; set `cut[c] = y + 2` (or `n` if none).
3. **5-column min smoothing**: `smooth[c] = min(cut[j] for j in c-2..c+2)` with mirror reflection at edges (`j < 0 -> -j - 1`, `j >= n -> 2*n - j - 1`).
4. **Depth cap**: Find `bottom` (largest `y` with any opaque pixel in `frame`). Clamp `smooth[c] = max(smooth[c], bottom + 1 - 13)`.
5. **Apply cut & drop crumbs**: Zero alpha for all `(c, y)` where `y >= smooth[c]`. Run 8-connected flood fill on remaining opaque pixels and clear any component with size `< 12` pixels.

## 5. Scaling to Other Sprite Sizes

Let $S = \text{player\_height} / 32.0$.
- **Scale linearly with $S$**: `feel_x`, `feel_back`, `feel_front`, `lean_px`, `front_x`, `front_lean_px`, `max_lean_px`, `press_x`, `press_back`, `shake_px`, `tip_show`, `max_hide`, `tuft_w`, `tuft_h`, `spacing_x`, `spacing_y`, `solid_base_rows`.
- **Scale quadratically with $S^2$**: `min_piece` (pixel area threshold).
- **Keep constant (time/dimensionless)**: `spring_hz` (2.6), `damping` (0.22), `press_time` (0.12), `recover_time` (0.7), `press_squash` (0.67), `cover_time` (0.35), `cover_squash` (0.1), `shake_speed` (55.0), `shake_time` (0.35), `touch_cooldown` (0.7), `sort_offset` (1 px unless pixel art is upscaled in-engine).
