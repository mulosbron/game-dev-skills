# 13 Invincibility Frame Looks — Complete Specification

All looks share the same fixed-tick timer (`duration_ticks = 90`, `60` ticks/second, `k = 0..89`).

## Shared Pixel Rules

- **Art pixels (texels)**: All offsets, radii, and ring distances are measured in art pixels, not screen pixels.
- **Opaque pixel**: `alpha > 0`.
- **Outline pixel**: Brightness `0.3 * R + 0.59 * G + 0.11 * B <= 60` (on a `0..255` scale; shader tolerance `+0.01`). Tint looks leave outline pixels unchanged so the character keeps its silhouette.

---

## Category 1: Hide It

### 1. Blink (`BLINK`)
- **Rule**: Visible when `(k // 4) % 2 == 0`; hidden when `(k // 4) % 2 == 1`.
- **Rhythm**: 4 ticks on, 4 ticks off.
- **Trade-off**: Classic and universally understood, but the character disappears half the time in busy combat.

### 2. See-Through (`SEE_THROUGH`)
- **Rule**: `alpha = saved_alpha * 0.45`.
- **Rhythm**: Constant across ticks `0..89`.
- **Trade-off**: Calm and always visible, but can blend into dark or noisy backgrounds.

### 3. Fade In and Out (`FADE`)
- **Rule**: `alpha = saved_alpha * (0.25 + 0.75 * (0.5 + 0.5 * cos(2 * pi * k / 15)))`.
- **Rhythm**: Pulses from 100% down to 25% and back, 4 times per second (period = 15 ticks).
- **Trade-off**: Catches the eye better than flat opacity without ever hiding the player.

---

## Category 2: Recolor It

### 4. Flash Red (`FLASH_RED`)
- **Rule**: When `(k // 5) % 2 == 0`, tint non-outline opaque pixels 60% toward `(240, 46, 46)`:
  `rgb = rgb * 0.4 + (240, 46, 46) * 0.6`.
- **Rhythm**: 5 ticks tinted, 5 ticks normal.
- **Trade-off**: Immediately reads as "took damage"; preserves dark outlines.

### 5. Flash White (`FLASH_WHITE`)
- **Rule**: When `(k // 5) % 2 == 0`, fill **every** opaque pixel (including outline) with off-white `(255, 255, 250)`.
- **Rhythm**: 5 ticks filled, 5 ticks normal.
- **Trade-off**: Strongest contrast flash; classic enemy hit-flash look.

### 6. Dark Flicker (`DARK`)
- **Rule**: When `(k // 5) % 2 == 0`, fill **every** opaque pixel (including outline) with dark silhouette `(28, 22, 44)`.
- **Rhythm**: 5 ticks dark, 5 ticks normal.
- **Trade-off**: High visibility in bright scenes where white flashes wash out.

### 7. Rainbow (`RAINBOW`)
- **Rule**: Tint non-outline opaque pixels 60% toward 6 colors, `3` ticks each (`idx = (k // 3) % 6`):
  1. `(255, 70, 70)` — Red
  2. `(255, 170, 50)` — Orange
  3. `(250, 230, 60)` — Yellow
  4. `(90, 220, 90)` — Green
  5. `(70, 170, 255)` — Blue
  6. `(190, 110, 255)` — Purple
- **Rhythm**: 3 ticks per color (18-tick cycle).
- **Trade-off**: Loudest look; strongly evokes star-power untouchability.

---

## Category 3: Move It

### 8. Jitter (`JITTER`)
- **Rule**: Horizontal offset `dx = [-1, 1, 0, 1, -1, 0][(k // 2) % 6]` px.
- **Rhythm**: Steps every 2 ticks (12-tick cycle).
- **Trade-off**: Keeps art fully visible in its true palette; subtlest option on small screens.

### 9. Squash Pulse (`SQUASH`)
- **Rule**: `s = round(2 * sin(2 * pi * k / 20))` (round half away from zero).
  Scale width to `(w + s) / w`, height to `(h - s) / h`, keeping the feet anchored at the bottom of the sprite.
- **Rhythm**: 3 bounces per second (20-tick cycle).
- **Trade-off**: Cartoony and lively, though it may blend into an already bouncy idle animation.

---

## Category 4: Draw Something Extra

### 10. Outline (`OUTLINE`)
- **Rule**: 1 px Manhattan-distance ring outside opaque pixels (`ring = 1`).
  Color is red `(236, 52, 52)` when `(k // 5) % 2 == 0`, else gold `(255, 210, 64)`.
- **Shader requirement**: Grow the sprite quad in the vertex shader by `ring` px (or pad the art).
- **Trade-off**: Leaves character art untouched; great when character colors carry gameplay meaning.

### 11. Echo Ring (`ECHO`)
- **Rule**: Age `a = k % 12`. Draw a 1 px Manhattan-distance ring at `ring = 1 + a // 2` px outside opaque pixels.
  Color `(255, 255, 240)` with alpha `255 * (1 - a / 12) ^ 0.7`.
- **Rhythm**: New shockwave every 12 ticks, expanding 1 px every 2 ticks from 1 px to 6 px.
- **Trade-off**: Unmistakable shockwave effect; never confused with idle motion.

### 12. Shield Bubble (`BUBBLE`)
- **Rule**:
  - Target radius: `big = max(w, h) // 2 + 3` px.
  - Current radius: `r = round(big * (0.6 + 0.4 * smoothstep(0, 7, k)))`.
  - Visibility: Shown when `k < duration_ticks - 24` OR `(k // 4) % 2 == 0` (blinks during final 24 ticks / 0.4 s).
  - Pixel-art bubble `(2r + 3)` square centered at `(r + 1, r + 1)`:
    - `dist < r - 1.5`: `(170, 230, 255, 45)` (inside)
    - `dist < r - 0.5`: `(150, 220, 255, 150)` (inner ring)
    - `dist < r + 0.5`: `(240, 252, 255, 235)` (outer ring)
    - Highlight: `abs(dist - (r - 4)) < 0.6` and angle in `(200°, 250°)` or `(258°, 266°)` → `(255, 255, 255, 220)`.
- **Trade-off**: Classic shooter respawn/invulnerability cue with built-in expiration warning.

### 13. Sparkles (`SPARKLES`)
- **Rule**: 4 pixel-art stars orbiting on a `25 x 9` px ellipse around `(w/2, h/2)`:
  - For `j in 0..3`: `angle = 2 * pi * k / 48 + j * pi / 2` (one lap per 48 ticks / 0.8 s).
  - Position: `(floor(w / 2 + 25 * cos(angle)), floor(h / 2 + 9 * sin(angle)))`.
  - Star size: big (9×9 px) if `(k // 6 + j) % 2 == 0`, else small (7×7 px).
  - Colors: Yellow `(255, 214, 64)`, white center `(255, 255, 235)`, dark 1 px edge `(60, 40, 20)`.
  - Depth sorting: Drawn in front of the sprite when `sin(angle) > 0`, behind when `sin(angle) <= 0`.
- **Trade-off**: Adds strong 3D depth around the sprite without obscuring its pixels.
