#!/usr/bin/env python3
"""Render CPU reference shader frames, contact sheets, dark-overlay comparisons, or animated GIFs."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw

from lut_core import (
    build_index_image,
    mean_oklab_chroma,
    render_dark_overlay,
    render_lut_frame,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Preview a pixel-art day-night LUT cycle.")
    parser.add_argument("art", help="Day-art PNG")
    parser.add_argument("lut", help="palette_lut.png")
    parser.add_argument(
        "--times",
        nargs="+",
        type=float,
        default=[0.0, 1.0, 2.0, 3.0, 4.0],
        help="time_of_day values to render (default: 0 1 2 3 4)",
    )
    parser.add_argument("--modulate", nargs=3, type=float, default=[1.0, 1.0, 1.0], help="RGB modulate tint (0..1)")
    parser.add_argument("--scale", type=int, default=4, help="Nearest-neighbor upscale factor for sheet/GIF (default: 4)")
    parser.add_argument("--sheet", help="Output contact-sheet PNG path")
    parser.add_argument("--compare-overlay", action="store_true", help="Prepend a 61%% dark-overlay panel to the sheet")
    parser.add_argument("--gif", help="Output looping animated GIF path")
    parser.add_argument("--gif-frames", type=int, default=40, help="Total frames in looping GIF (default: 40)")
    parser.add_argument("--gif-fps", type=int, default=10, help="GIF framerate (default: 10)")
    args = parser.parse_args()

    art_img = Image.open(args.art).convert("RGBA")
    lut_img = Image.open(args.lut).convert("RGBA")
    idx_img, misses, _ = build_index_image(art_img, lut_img)
    print(f"Indexed {art_img.width}x{art_img.height} against {lut_img.width}x{lut_img.height} LUT (misses={misses})")

    mod = (args.modulate[0], args.modulate[1], args.modulate[2], 1.0)
    scale = max(1, args.scale)

    panels: List[Tuple[str, Image.Image]] = []
    if args.compare_overlay:
        ov = render_dark_overlay(art_img, opacity=0.61)
        panels.append(("Overlay 61%", ov))

    for t in args.times:
        frame = render_lut_frame(idx_img, lut_img, t, modulate=mod)
        panels.append((f"t={t:g}", frame))

    for label, im in panels:
        print(f"  {label:>12s} | mean OKLab chroma: {mean_oklab_chroma(im):.4f}")

    if args.sheet:
        pw = art_img.width * scale
        ph = art_img.height * scale
        pad = 8
        label_h = 22
        sheet_w = len(panels) * (pw + pad) + pad
        sheet_h = ph + label_h + pad * 2
        sheet = Image.new("RGBA", (sheet_w, sheet_h), (24, 24, 30, 255))
        draw = ImageDraw.Draw(sheet)

        for i, (label, im) in enumerate(panels):
            up = im.resize((pw, ph), resample=Image.Resampling.NEAREST)
            x = pad + i * (pw + pad)
            y = pad + label_h
            sheet.paste(up, (x, y), up)
            draw.text((x + 4, pad + 4), label, fill=(235, 235, 245, 255))

        sheet_path = Path(args.sheet)
        sheet_path.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(sheet_path, format="PNG")
        print(f"Wrote contact sheet: {sheet_path} ({sheet.width}x{sheet.height})")

    if args.gif:
        rows = lut_img.height
        frames: List[Image.Image] = []
        for i in range(args.gif_frames):
            t = (i / args.gif_frames) * rows
            fr = render_lut_frame(idx_img, lut_img, t, modulate=mod)
            up = fr.resize((art_img.width * scale, art_img.height * scale), resample=Image.Resampling.NEAREST)
            frames.append(up.convert("P", palette=Image.Palette.ADAPTIVE, colors=256))
        gif_path = Path(args.gif)
        gif_path.parent.mkdir(parents=True, exist_ok=True)
        duration_ms = max(20, int(round(1000 / max(1, args.gif_fps))))
        frames[0].save(
            gif_path,
            save_all=True,
            append_images=frames[1:],
            duration=duration_ms,
            loop=0,
        )
        print(f"Wrote animated GIF: {gif_path} ({len(frames)} frames)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
