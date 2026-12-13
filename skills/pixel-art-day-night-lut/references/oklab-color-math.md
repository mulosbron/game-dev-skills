# OKLab Color Math & Time-of-Day Row Presets

OKLab separates perceptual lightness (`L`) from opponent chroma axes (`a`: green–red, `b`: blue–yellow). Transforming ground colors in OKLab darkens and cools the palette while preserving value order so pixel-art shading still reads cleanly.

## 1. sRGB ↔ Linear RGB

For each channel $c \in [0, 1]$:

- **sRGB → Linear**:
  - If $c \le 0.04045$: $c_{\text{lin}} = c / 12.92$
  - Else: $c_{\text{lin}} = ((c + 0.055) / 1.055)^{2.4}$
- **Linear → sRGB**:
  - If $c_{\text{lin}} \le 0.0031308$: $c = 12.92 \cdot c_{\text{lin}}$
  - Else: $c = 1.055 \cdot c_{\text{lin}}^{1/2.4} - 0.055$

## 2. Linear RGB ↔ OKLab (Björn Ottosson)

Forward (Linear RGB → LMS → cube root → OKLab):
```text
l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b

l_ = cbrt(l), m_ = cbrt(m), s_ = cbrt(s)

L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
b = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
```

Inverse (OKLab → cube → Linear RGB):
```text
l_ = L + 0.3963377774 * a + 0.2158037573 * b
m_ = L - 0.1055613458 * a - 0.0638541728 * b
s_ = L - 0.0894841775 * a - 1.2914855480 * b

l = l_^3, m = m_^3, s = s_^3

r = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
b = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
```

Clamp final linear RGB to `[0, 1]` before converting back to 8-bit sRGB.

## 3. Row Presets for Ground / Environment Colors

| Row | Phase | Formula (`L'`, `a'`, `b'`) | Notes |
|---:|---|---|---|
| 0 | Day | Identity (`L`, `a`, `b`) | Exact source art colors |
| 1 | Dusk | `L' = 0.06 + 0.82 L`, `a' = 0.90 a + 0.032`, `b' = 0.85 b + 0.035` | Warm sunset amber/peach shift (proposed starting point) |
| 2 | Blue Hour | `L' = 0.10 + 0.62 L`, `a' = 0.65 a - 0.006`, `b' = 0.60 b - 0.055` | Cool twilight bridge; prevents gray mud between Dusk and Night |
| 3 | Night | `L' = 0.13 + 0.47 L`, `a' = 0.50 a - 0.018`, `b' = 0.45 b - 0.080` | **Tested baseline** from SpriteCook guide |
| 4 | Dawn | `L' = 0.08 + 0.84 L`, `a' = 0.85 a + 0.022`, `b' = 0.85 b + 0.015` | Soft cool-to-warm morning lift (proposed starting point) |

## 4. Special Roles (Hand-Picked / Hybrid)

- **Sky & Clouds**: Pick by hand per row (e.g., Day blue → Dusk orange/coral → Blue Hour indigo → Night deep navy → Dawn soft rose/gold).
- **Stars & Moon**: Place in Day art 1–4 RGB steps off their sky band; keep matching sky in Day/Dusk/Dawn, fade in during Blue Hour, bright white/pale blue in Night.
- **Window Glass & Lamps**: Near-black or cool glass by day; warm emissive yellow such as `(255, 204, 96)` at Night (and soft warm glow during Dusk/Blue Hour).
- **Water / Ponds**: Transform with the ground formula, then mix 25%–45% toward that row's primary sky color so water reflects the sky naturally.
- **Optional Light Levels (Doom COLORMAP style)**: Add extra rows for torch/lamp proximity if desired—the same LUT architecture supports arbitrary row counts.
