# Pixel Sprite Specs, Column-Shift Pitch & Foreground Layering

## Whole-Pixel Column-Shift Pitch Algorithm
At 10–11 px length, `tan(15°) ≈ 0.2679`. For a sprite centered at `cx = width / 2`:
- Columns within `|x - cx| <= 1.8` shift by `0 px`.
- Columns at `1.8 < |x - cx| <= 5.5` shift by `±1 px`.
- For pitch `-15°` (nose up, y-down coordinates): right side (nose, `x > cx`) shifts **up** (`-1 px`), left side (tail, `x < cx`) shifts **down** (`+1 px`).
- For pitch `+15°` (nose down, y-down coordinates): right side (nose, `x > cx`) shifts **down** (`+1 px`), left side (tail, `x < cx`) shifts **up** (`-1 px`).

Formula:
```python
dy = int(round((x - cx) * math.tan(math.radians(pitch_deg))))
dst_y = y + dy
```
Because every column moves by an integer number of pixels, every stroke stays 1-pixel crisp with zero orphan pixels or jagged aliasing.

## Atlas Grid Layout (3 Rows x 4 Columns)
- **Row 0**: Pitch `-15°` (climbing / nose up) — Frames 0, 1, 2, 3
- **Row 1**: Pitch `0°` (level flight / swim) — Frames 0, 1, 2, 3
- **Row 2**: Pitch `+15°` (diving / nose down) — Frames 0, 1, 2, 3

Runtime lookup:
```text
row = 0 if pitch == -15 else (1 if pitch == 0 else 2)
col = int(anim_time * fps + anim_phase[i]) % 4
flip_h = (facing[i] < 0)
```

## Palette Matching
Extract 3–4 colors from your scene:
- **Swallow**: Dark silhouette/back (e.g., `#1e2436`), mid wing (`#33415c`), warm/light belly (`#d9cfc1`), accent (`#7a4b3a`).
- **Fish**: Dark dorsal (`#264653`), mid body (`#457b9d`), pale belly/glint (`#a8dadc`), fin (`#1d3557`).
Keep fish slightly lower contrast against the water color so they read as submerged.
