#!/usr/bin/env python3
"""
tuft_palette_tool.py — Prepare pixel-art tall grass tuft sprites:
  1. Validates (and optionally fills) transparent holes inside the lower N solid rows (default 10).
  2. Generates 1-step (`_dark1`) and 2-step (`_dark2`) ramp-darkened copies for trampled states
     using hue-shifted HSV ramp darkening (cooler/deeper shadow greens, never muddy grey).
  3. Can also slice a horizontal sprite strip into individual tuft PNGs.

Usage:
    python3 tools/tuft_palette_tool.py --input tuft_0.png tuft_1.png --output-dir ./out --solid-rows 10 --fill-holes
    python3 tools/tuft_palette_tool.py --sheet tufts_strip.png --tuft-width 16 --tuft-height 18 --output-dir ./out --fill-holes
"""

from __future__ import annotations

import argparse
import colorsys
import json
from pathlib import Path
from typing import List, Dict, Any, Tuple

import numpy as np
from PIL import Image


def shift_color_ramp(r: int, g: int, b: int, steps: int) -> Tuple[int, int, int]:
    """Move an RGB pixel `steps` down a pixel-art shadow ramp (lower value, slight cool hue shift, slight sat boost)."""
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    # Shift hue slightly toward cool blue-green (+0.03 per step) and darken value
    h2 = (h + 0.025 * steps) % 1.0
    s2 = min(1.0, s * (1.0 + 0.08 * steps))
    v2 = max(0.06, v * (0.76 ** steps))
    rr, gg, bb = colorsys.hsv_to_rgb(h2, s2, v2)
    return int(round(rr * 255)), int(round(gg * 255)), int(round(bb * 255))


def make_darker_variant(img: Image.Image, steps: int) -> Image.Image:
    rgba = img.convert("RGBA")
    arr = np.array(rgba, dtype=np.uint8)
    out = arr.copy()
    opaque = arr[:, :, 3] > 0
    ys, xs = np.where(opaque)
    cache: Dict[Tuple[int, int, int], Tuple[int, int, int]] = {}
    for y, x in zip(ys, xs):
        key = (int(arr[y, x, 0]), int(arr[y, x, 1]), int(arr[y, x, 2]))
        if key not in cache:
            cache[key] = shift_color_ramp(*key, steps=steps)
        out[y, x, :3] = cache[key]
    return Image.fromarray(out, mode="RGBA")


def inspect_and_fill_base(img: Image.Image, solid_rows: int, fill_holes: bool) -> Tuple[Image.Image, Dict[str, Any]]:
    """Inspect the lower `solid_rows` for interior transparent holes between leftmost/rightmost opaque pixels."""
    rgba = img.convert("RGBA")
    arr = np.array(rgba, dtype=np.uint8)
    h, w, _ = arr.shape
    start_row = max(0, h - solid_rows)

    # Pick darkest opaque pixel in lower rows as fill color
    lower_alpha = arr[start_row:h, :, 3] > 0
    if np.any(lower_alpha):
        lower_rgb = arr[start_row:h, :, :3][lower_alpha]
        lum = 0.299 * lower_rgb[:, 0] + 0.587 * lower_rgb[:, 1] + 0.114 * lower_rgb[:, 2]
        darkest = lower_rgb[int(np.argmin(lum))]
        fill_rgba = np.array([darkest[0], darkest[1], darkest[2], 255], dtype=np.uint8)
    else:
        fill_rgba = np.array([26, 56, 30, 255], dtype=np.uint8)

    holes_found = 0
    for y in range(start_row, h):
        xs = np.where(arr[y, :, 3] > 0)[0]
        if len(xs) < 2:
            continue
        left, right = int(xs[0]), int(xs[-1])
        for x in range(left, right + 1):
            if arr[y, x, 3] == 0:
                holes_found += 1
                if fill_holes:
                    arr[y, x] = fill_rgba

    report = {
        "width": w,
        "height": h,
        "solid_rows_checked": min(solid_rows, h),
        "interior_holes_found": holes_found,
        "holes_filled": holes_found if fill_holes else 0,
    }
    return Image.fromarray(arr, mode="RGBA"), report


def process_tuft(img: Image.Image, stem: str, output_dir: Path, solid_rows: int, fill_holes: bool) -> Dict[str, Any]:
    cleaned, report = inspect_and_fill_base(img, solid_rows=solid_rows, fill_holes=fill_holes)
    dark1 = make_darker_variant(cleaned, steps=1)
    dark2 = make_darker_variant(cleaned, steps=2)

    output_dir.mkdir(parents=True, exist_ok=True)
    p0 = output_dir / f"{stem}.png"
    p1 = output_dir / f"{stem}_dark1.png"
    p2 = output_dir / f"{stem}_dark2.png"
    cleaned.save(p0)
    dark1.save(p1)
    dark2.save(p2)

    report["outputs"] = [str(p0), str(p1), str(p2)]
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate solid base rows and generate dark1/dark2 tuft variants.")
    parser.add_argument("--input", nargs="*", type=Path, help="One or more individual tuft PNG files")
    parser.add_argument("--sheet", type=Path, default=None, help="Optional horizontal strip PNG to slice into tufts")
    parser.add_argument("--tuft-width", type=int, default=16, help="Tuft width when slicing --sheet (default: 16)")
    parser.add_argument("--tuft-height", type=int, default=18, help="Tuft height when slicing --sheet (default: 18)")
    parser.add_argument("--output-dir", type=Path, required=True, help="Directory for output PNGs")
    parser.add_argument("--solid-rows", type=int, default=10, help="Lower rows checked for solidity (default: 10)")
    parser.add_argument("--fill-holes", action="store_true", help="Fill interior transparent holes in lower solid rows")
    args = parser.parse_args()

    reports: List[Dict[str, Any]] = []
    if args.sheet:
        sheet = Image.open(args.sheet).convert("RGBA")
        cols = sheet.width // args.tuft_width
        for i in range(cols):
            crop = sheet.crop((i * args.tuft_width, 0, (i + 1) * args.tuft_width, args.tuft_height))
            reports.append(process_tuft(crop, f"tuft_{i}", args.output_dir, args.solid_rows, args.fill_holes))
    elif args.input:
        for path in args.input:
            img = Image.open(path).convert("RGBA")
            reports.append(process_tuft(img, path.stem, args.output_dir, args.solid_rows, args.fill_holes))
    else:
        parser.error("Provide either --input <files...> or --sheet <strip.png>")

    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
