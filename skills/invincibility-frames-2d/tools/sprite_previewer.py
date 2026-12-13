#!/usr/bin/env python3
"""Pixel-accurate 2D i-Frames visual previewer (animated GIF & contact sheet).

Requires Pillow and NumPy. Applies the exact SpriteCook rules to any RGBA pixel-art
PNG (or a built-in demo pixel-art sprite when --demo is passed).

Examples:
    python3 tools/sprite_previewer.py --demo --look blink --output blink.gif
    python3 tools/sprite_previewer.py --input hero.png --look echo --output echo.gif --scale 4
    python3 tools/sprite_previewer.py --demo --look all --output previews/
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import sys
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "generic"))

from iframes_spec import (  # noqa: E402
    ALL_ACTIVE_LOOKS,
    Look,
    OUTLINE_BRIGHTNESS_THRESHOLD,
    SHADER_FILL,
    SHADER_RING,
    SHADER_TINT,
    SpriteState,
    TINT_AMOUNT,
    compute_look_frame,
)

# Sparkle shapes: 2 = bright core, 1 = arm (the big one also rounds the core's corners).
STAR_BIG = [[2 if abs(x) + abs(y) <= 1 else int(x == 0 or y == 0 or max(abs(x), abs(y)) == 1)
             for x in range(-3, 4)] for y in range(-3, 4)]
STAR_SMALL = [[2 if x == y == 0 else int(abs(x) + abs(y) == 1) for x in range(-2, 3)]
              for y in range(-1, 2)]

_BUBBLE_CACHE: Dict[int, Image.Image] = {}
_STAR_CACHE: Dict[bool, Image.Image] = {}


def make_demo_sprite() -> Image.Image:
    """Create a 24x24 pixel-art mushroom sprite with dark outline."""
    w, h = 24, 24
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    outline = (30, 24, 38, 255)
    cap_red = (214, 62, 62, 255)
    cap_spot = (248, 242, 224, 255)
    stem = (238, 218, 186, 255)
    eye = (25, 20, 30, 255)

    for y in range(h):
        for x in range(w):
            # Cap ellipse
            cx, cy = (x - 11.5) / 8.5, (y - 9.0) / 5.5
            in_cap = (cx * cx + cy * cy) <= 1.0 and y <= 12
            # Stem rectangle
            in_stem = 8 <= x <= 15 and 12 <= y <= 20
            if in_cap:
                px[x, y] = cap_red
            elif in_stem:
                px[x, y] = stem

    # Cap spots
    for sx, sy in [(8, 7), (9, 7), (8, 8), (15, 8), (16, 8), (12, 5), (13, 5)]:
        px[sx, sy] = cap_spot

    # Add 1px dark outline around filled pixels
    arr = np.array(img)
    alpha = arr[:, :, 3] > 0
    padded = np.pad(alpha, 1, mode="constant", constant_values=False)
    dilated = (
        padded[:-2, 1:-1]
        | padded[2:, 1:-1]
        | padded[1:-1, :-2]
        | padded[1:-1, 2:]
    )
    edge = dilated & (~alpha)
    arr[edge] = outline
    # Eyes on stem
    arr[15, 10] = eye
    arr[15, 13] = eye
    return Image.fromarray(arr, mode="RGBA")


def render_bubble(r: int) -> Image.Image:
    if r in _BUBBLE_CACHE:
        return _BUBBLE_CACHE[r]
    size = 2 * r + 3
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    for y in range(size):
        for x in range(size):
            dx, dy = x - r - 1, y - r - 1
            dist = math.hypot(dx, dy)
            ang = (math.degrees(math.atan2(dy, dx)) + 360.0) % 360.0
            # Faint fill, a softer inner rim, then the bright outline.
            rings = ((r - 1.5, (170, 230, 255, 45)), (r - 0.5, (150, 220, 255, 150)),
                     (r + 0.5, (240, 252, 255, 235)))
            c = next((colour for limit, colour in rings if dist < limit), (0, 0, 0, 0))
            if abs(dist - (r - 4)) < 0.6 and ((200 < ang < 250) or (258 < ang < 266)):
                c = (255, 255, 255, 220)
            arr[y, x] = c
    img = Image.fromarray(arr, mode="RGBA")
    _BUBBLE_CACHE[r] = img
    return img


def render_star(big: bool) -> Image.Image:
    if big in _STAR_CACHE:
        return _STAR_CACHE[big]
    shape = STAR_BIG if big else STAR_SMALL
    size = 9 if big else 7
    top = 1 if big else 2
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    for y, row in enumerate(shape):
        for x, val in enumerate(row):
            if val == 0:
                continue
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                px, py = x + 1 + dx, y + top + dy
                if 0 <= px < size and 0 <= py < size and arr[py, px, 3] == 0:
                    arr[py, px] = (60, 40, 20, 255)
    for y, row in enumerate(shape):
        for x, val in enumerate(row):
            if val > 0:
                arr[y + top, x + 1] = (255, 214, 64, 255) if val == 1 else (255, 255, 235, 255)
    img = Image.fromarray(arr, mode="RGBA")
    _STAR_CACHE[big] = img
    return img


def apply_ring_shader(sprite_arr: np.ndarray, ring: int, color: Tuple[int, int, int, int]) -> Tuple[np.ndarray, int]:
    """Expand canvas by `ring` px and draw Manhattan-distance ring outside opaque pixels."""
    h, w, _ = sprite_arr.shape
    padded = np.zeros((h + 2 * ring, w + 2 * ring, 4), dtype=np.uint8)
    padded[ring : ring + h, ring : ring + w] = sprite_arr
    opaque = padded[:, :, 3] > 0

    # Compute exact Manhattan distance up to ring via iterative 4-neighbor dilation
    dist = np.full(opaque.shape, ring + 1, dtype=np.int32)
    dist[opaque] = 0
    for step in range(1, ring + 1):
        prev = dist == (step - 1)
        p = np.pad(prev, 1, mode="constant", constant_values=False)
        nbr = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
        dist[(dist > step) & nbr] = step

    ring_mask = dist == ring
    padded[ring_mask] = color
    return padded, ring


def render_tick(base: Image.Image, look: Look, k: int, duration_ticks: int = 90, pad: int = 32) -> Image.Image:
    w, h = base.size
    canvas_w, canvas_h = w + 2 * pad, h + 2 * pad
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    saved = SpriteState()
    st = compute_look_frame(look, k, saved, width=w, height=h, duration_ticks=duration_ticks)

    # Back extras (behind sprite)
    for ex in st.extras_back:
        if ex["type"] == "star":
            star_img = render_star(ex["big"])
            canvas.alpha_composite(star_img, (pad + ex["x"], pad + ex["y"]))

    if st.visible:
        arr = np.array(base, dtype=np.uint8)
        extra_pad = 0

        if st.shader_mode == SHADER_TINT:
            lum = 0.3 * arr[:, :, 0] + 0.59 * arr[:, :, 1] + 0.11 * arr[:, :, 2]
            mask = (arr[:, :, 3] > 0) & (lum > OUTLINE_BRIGHTNESS_THRESHOLD + 0.01)
            rgb = arr[:, :, :3].astype(np.float32)
            target = np.array(st.shader_color[:3], dtype=np.float32)
            rgb[mask] = rgb[mask] * (1.0 - TINT_AMOUNT) + target * TINT_AMOUNT
            arr[:, :, :3] = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
        elif st.shader_mode == SHADER_FILL:
            mask = arr[:, :, 3] > 0
            arr[mask, :3] = st.shader_color[:3]
        elif st.shader_mode == SHADER_RING:
            arr, extra_pad = apply_ring_shader(arr, st.shader_ring, st.shader_color)

        if st.alpha < 1.0:
            arr[:, :, 3] = np.clip(np.round(arr[:, :, 3].astype(np.float32) * st.alpha), 0, 255).astype(np.uint8)

        spr = Image.fromarray(arr, mode="RGBA")
        draw_x = pad - extra_pad + int(round(st.offset_x))
        draw_y = pad - extra_pad

        if st.scale_x != 1.0 or st.scale_y != 1.0:
            nw = max(1, int(round(w * st.scale_x)))
            nh = max(1, int(round(h * st.scale_y)))
            spr = spr.resize((nw, nh), Image.Resampling.NEAREST)
            draw_x = pad + (w - nw) // 2 + int(round(st.offset_x))
            draw_y = pad + (h - nh)  # keep feet anchored on ground

        canvas.alpha_composite(spr, (draw_x, draw_y))

    # Front extras (in front of sprite)
    for ex in st.extras_front:
        if ex["type"] == "bubble":
            b_img = render_bubble(ex["radius"])
            canvas.alpha_composite(b_img, (pad + ex["top_left_x"], pad + ex["top_left_y"]))
        elif ex["type"] == "star":
            star_img = render_star(ex["big"])
            canvas.alpha_composite(star_img, (pad + ex["x"], pad + ex["y"]))

    return canvas


def export_gif(base: Image.Image, look: Look, out_path: Path, ticks: int = 96, scale: int = 4) -> None:
    frames: List[Image.Image] = []
    bg = (42, 46, 62, 255)
    for tick in range(ticks):
        k = tick if tick < 90 else -1
        fg = render_tick(base, look, k)
        frame = Image.new("RGBA", fg.size, bg)
        frame.alpha_composite(fg)
        if scale > 1:
            frame = frame.resize((frame.width * scale, frame.height * scale), Image.Resampling.NEAREST)
        frames.append(frame.convert("P", palette=Image.Palette.ADAPTIVE))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        out_path,
        save_all=True,
        append_images=frames[1:],
        duration=17,  # ~60 Hz
        loop=0,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Render pixel-accurate GIF previews of 2D i-frame looks.")
    parser.add_argument("--input", type=str, default="", help="Input RGBA PNG sprite path.")
    parser.add_argument("--demo", action="store_true", help="Use built-in 24x24 demo mushroom sprite.")
    parser.add_argument("--look", default="blink", help="Look name (e.g. blink, echo, bubble) or 'all'.")
    parser.add_argument("--ticks", type=int, default=96, help="Total frames to render (default: 96).")
    parser.add_argument("--scale", type=int, default=4, help="Nearest-neighbor integer upscale factor (default: 4).")
    parser.add_argument("--output", required=True, help="Output .gif file path (or directory when --look all).")
    args = parser.parse_args()

    if args.demo:
        base = make_demo_sprite()
    elif args.input:
        base = Image.open(args.input).convert("RGBA")
    else:
        parser.error("Specify either --input <sprite.png> or --demo.")

    out = Path(args.output)
    if args.look.lower() == "all":
        out.mkdir(parents=True, exist_ok=True)
        for lk in ALL_ACTIVE_LOOKS:
            export_gif(base, lk, out / f"iframe_{lk.value}.gif", ticks=args.ticks, scale=args.scale)
        print(f"Rendered all {len(ALL_ACTIVE_LOOKS)} look GIFs into {out}")
    else:
        lk = Look(args.look.lower())
        export_gif(base, lk, out, ticks=args.ticks, scale=args.scale)
        print(f"Rendered {lk.value} preview GIF to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
