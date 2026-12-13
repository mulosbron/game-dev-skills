#!/usr/bin/env python3
"""
Generate a synthetic 320x180 pixel-art pond scene (~136x60 pond, trees, rocks,
reeds, lily pads) and render:
  - Animated 5-second seamless loop GIF (2x nearest-neighbor upscaled)
  - 6-panel layer progression breakdown PNG (Flat Tile -> Depth -> Sky ->
    Reflections -> Edges -> Back Bank -> Full Life)
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from pond_water_engine import (
    DEFAULT_RAMP,
    LOOP,
    LayerFlags,
    PondWaterEngine,
    TreeInstance,
    compute_dark_cut,
    phase,
)


def make_pixel_tree(height: int = 80, width: int = 44, sway_px: int = 0) -> np.ndarray:
    """Create a crisp RGBA pixel-art tree sprite with trunk, shade, mid, and light foliage."""
    sp = np.zeros((height, width, 4), dtype=np.uint8)
    cx = width // 2

    # Trunk (dark bark)
    trunk_h = int(height * 0.32)
    for y in range(height - trunk_h, height):
        half_w = 3 if y < height - 4 else 4
        sp[y, cx - half_w : cx + half_w + 1] = [56, 38, 28, 255]
        sp[y, cx - half_w : cx - half_w + 2] = [38, 25, 18, 255]

    # Multi-lobed canopy
    lobes = [
        (cx, int(height * 0.34), int(width * 0.36), int(height * 0.25)),
        (cx - int(width * 0.20), int(height * 0.48), int(width * 0.27), int(height * 0.20)),
        (cx + int(width * 0.20), int(height * 0.46), int(width * 0.27), int(height * 0.20)),
        (cx, int(height * 0.54), int(width * 0.34), int(height * 0.18)),
    ]
    yy, xx = np.mgrid[0:height, 0:width]
    canopy = np.zeros((height, width), dtype=bool)
    for lx, ly, rx, ry in lobes:
        canopy |= ((xx - lx) / max(1, rx)) ** 2 + ((yy - ly) / max(1, ry)) ** 2 <= 1.0

    # Quantized foliage shading (deep shade, mid green, sunlit top-left leaves)
    shade_val = (yy / float(height)) * 0.75 + (xx / float(width)) * 0.25
    ys, xs = np.nonzero(canopy)
    for y, x in zip(ys, xs):
        s = shade_val[y, x] + 0.06 * math.sin(x * 0.9 + y * 0.7)
        if s > 0.56:
            sp[y, x] = [28, 52, 34, 255]     # deep shade (darkest 15%)
        elif s > 0.38:
            sp[y, x] = [52, 98, 54, 255]     # mid leaves
        else:
            sp[y, x] = [104, 158, 78, 255]   # light leaves (> 110 luma)

    # Apply subtle horizontal wind sway to upper rows (0 px at base)
    if sway_px != 0:
        shifted = np.zeros_like(sp)
        for y in range(height):
            weight = max(0.0, (height - trunk_h - y) / float(max(1, height - trunk_h)))
            dx = round(sway_px * weight)
            if dx == 0:
                shifted[y] = sp[y]
            elif dx > 0:
                shifted[y, dx:] = sp[y, :-dx]
            else:
                shifted[y, :dx] = sp[y, -dx:]
        sp = shifted
    return sp


def build_demo_engine(seed: int = 42) -> Tuple[PondWaterEngine, np.ndarray]:
    """Construct a 320x180 scene with a ~136x60 pond, rocks, reeds, lily pads, and 3 trees."""
    H, W = 180, 320
    yy, xx = np.mgrid[0:H, 0:W]

    # Organic meadow ground with subtle pixel-art grass texture and darker far bank earth
    ground = np.zeros((H, W, 3), dtype=np.uint8)
    rng = np.random.default_rng(seed)
    noise = rng.integers(0, 3, size=(H, W))
    grass_colors = np.array([[78, 118, 66], [70, 108, 60], [88, 128, 72]], dtype=np.uint8)
    ground[:, :] = grass_colors[noise]

    # Pond silhouette (~136 x 60 px centered around x=160, y=118)
    cx, cy = 160.0, 118.0
    ang = np.arctan2(yy - cy, xx - cx)
    rx = 68.0 + 5.0 * np.sin(ang * 3.0 + 0.4) + 3.0 * np.cos(ang * 5.0)
    ry = 30.0 + 2.5 * np.cos(ang * 2.0 - 0.5)
    filled = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) <= 1.0

    # Paint darker earth face along far bank (rows just above pond)
    for x in range(W):
        ys = np.nonzero(filled[:, x])[0]
        if len(ys) > 0:
            top = int(ys[0])
            for k in range(1, 7):
                if top - k >= 0 and not filled[top - k, x]:
                    if k <= 3:
                        ground[top - k, x] = [62, 52, 42]   # bank mud
                    else:
                        ground[top - k, x] = [54, 88, 52]   # bank grass

    # Solid obstacles: 2 rocks + reed cluster (holes in water mask)
    water = filled.copy()
    rocks = (
        (((xx - 122) / 6.0) ** 2 + ((yy - 128) / 4.0) ** 2 <= 1.0)
        | (((xx - 205) / 5.0) ** 2 + ((yy - 114) / 3.5) ** 2 <= 1.0)
    ) & filled
    reeds = (
        ((np.abs(xx - 196) <= 1) & (yy >= 120) & (yy <= 130))
        | ((np.abs(xx - 200) <= 0) & (yy >= 122) & (yy <= 132))
    ) & filled
    solid_obs = rocks | reeds
    water[solid_obs] = False
    ground[rocks] = [108, 112, 116]
    ground[reeds] = [74, 114, 56]

    # 4 Lily pads (holes in water mask, tracked separately from solid)
    lily_mask = np.zeros((H, W), dtype=bool)
    pad_specs = [(138, 126, 4), (147, 131, 3), (178, 129, 4), (186, 124, 3)]
    for px, py, pr in pad_specs:
        pad = (((xx - px) / float(pr)) ** 2 + ((yy - py) / float(max(2, pr - 1))) ** 2) <= 1.0
        pad &= filled & ~solid_obs
        lily_mask |= pad
    water[lily_mask] = False
    ground[lily_mask] = [84, 146, 74]

    # 3 trees behind the pond (one 80 px tall for spec verification)
    base_tree_big = make_pixel_tree(80, 44, sway_px=0)
    base_tree_mid = make_pixel_tree(64, 38, sway_px=0)
    base_tree_sm = make_pixel_tree(52, 32, sway_px=0)
    dcut = compute_dark_cut([base_tree_big, base_tree_mid, base_tree_sm])

    trees = [
        TreeInstance(
            x0=102,
            base_y=86,
            sprite_fn=lambda t: make_pixel_tree(80, 44, sway_px=round(math.sin(phase(t, 1)) * 2)),
        ),
        TreeInstance(
            x0=148,
            base_y=84,
            sprite_fn=lambda t: make_pixel_tree(64, 38, sway_px=round(math.sin(phase(t, 1) + 1.1) * 1)),
        ),
        TreeInstance(
            x0=194,
            base_y=87,
            sprite_fn=lambda t: make_pixel_tree(52, 32, sway_px=round(math.sin(phase(t, 1) + 2.2) * 1)),
        ),
    ]

    engine = PondWaterEngine(
        ground=ground,
        water=water,
        filled=filled,
        lily_pad_mask=lily_mask,
        ramp=DEFAULT_RAMP.copy(),
        loop=LOOP,
        seed=seed,
        trees=trees,
        dark_cut=dcut,
    )
    return engine, ground


def composite_trees_on_frame(engine: PondWaterEngine, frame: np.ndarray, t: float) -> np.ndarray:
    """Draw the standing trees above the pond onto the rendered frame for visual preview."""
    out = frame.copy()
    for tree in engine.trees:
        sp = tree.sprite_fn(t)
        h, w = sp.shape[:2]
        y0 = tree.base_y - h
        for sy in range(h):
            dy = y0 + sy
            if 0 <= dy < engine.H:
                for sx in range(w):
                    dx = tree.x0 + sx
                    if 0 <= dx < engine.W and sp[sy, sx, 3] > 0:
                        out[dy, dx] = sp[sy, sx, :3]
    return out


def render_demo_assets(out_dir: Path, fps: int = 12, scale: int = 2) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    engine, _ = build_demo_engine()

    # 1. Animated 5-second seamless loop GIF
    n_frames = int(LOOP * fps)
    gif_frames = []
    for i in range(n_frames):
        t = i / float(fps)
        fr = engine.render_frame(t)
        fr = composite_trees_on_frame(engine, fr, t)
        img = Image.fromarray(fr, mode="RGB").resize((engine.W * scale, engine.H * scale), Image.NEAREST)
        gif_frames.append(img)

    gif_path = out_dir / "demo_pond_animated.gif"
    gif_frames[0].save(
        gif_path,
        save_all=True,
        append_images=gif_frames[1:],
        duration=int(round(1000.0 / fps)),
        loop=0,
    )

    # 2. 6-panel layer progression breakdown PNG (cropped around pond + trees)
    crop = (70, 20, 255, 165)  # (x0, y0, x1, y1)
    cw, ch = crop[2] - crop[0], crop[3] - crop[1]
    t_sample = 1.65

    stages = [
        ("0. Flat Water (All Off)", LayerFlags.all_off()),
        ("1. + Depth Bands", LayerFlags(depth=True, sky=False, reflections=False, edges=False, back_bank=False, life=False, damp_ground=False, overlay_pads_and_leaves=False)),
        ("2. + Sky Light", LayerFlags(depth=True, sky=True, reflections=False, edges=False, back_bank=False, life=False, damp_ground=False, overlay_pads_and_leaves=False)),
        ("3. + Tree Reflections", LayerFlags(depth=True, sky=True, reflections=True, edges=False, back_bank=False, life=False, damp_ground=False, overlay_pads_and_leaves=False)),
        ("4. + Shore & Back Bank", LayerFlags(depth=True, sky=True, reflections=True, edges=True, back_bank=True, life=False, damp_ground=True, overlay_pads_and_leaves=False)),
        ("5. + Life (Full 6 Layers)", LayerFlags()),
    ]

    cols, rows = 3, 2
    pad = 8
    header_h = 22
    panel_w, panel_h = cw * scale, ch * scale
    sheet = Image.new("RGB", (cols * panel_w + (cols + 1) * pad, rows * (panel_h + header_h) + (rows + 1) * pad), (24, 28, 32))
    draw = ImageDraw.Draw(sheet)

    for idx, (label, flags) in enumerate(stages):
        r, c = divmod(idx, cols)
        fr = engine.render_frame(t_sample, flags=flags)
        fr = composite_trees_on_frame(engine, fr, t_sample)
        sub = Image.fromarray(fr[crop[1] : crop[3], crop[0] : crop[2]], mode="RGB").resize((panel_w, panel_h), Image.NEAREST)
        px = pad + c * (panel_w + pad)
        py = pad + r * (panel_h + header_h + pad)
        draw.text((px + 4, py + 4), label, fill=(224, 238, 234))
        sheet.paste(sub, (px, py + header_h))

    sheet.save(out_dir / "demo_layers_breakdown.png")
    print(f"Saved: {gif_path}")
    print(f"Saved: {out_dir / 'demo_layers_breakdown.png'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render demo pixel art pond GIF and layer breakdown.")
    parser.add_argument("--out-dir", type=Path, default=Path("../examples"), help="Output directory.")
    parser.add_argument("--fps", type=int, default=12, help="Frames per second (default: 12).")
    parser.add_argument("--scale", type=int, default=2, help="Nearest-neighbor integer upscale (default: 2).")
    args = parser.parse_args()
    render_demo_assets(args.out_dir, fps=args.fps, scale=args.scale)


if __name__ == "__main__":
    main()
