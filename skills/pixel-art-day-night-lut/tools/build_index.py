#!/usr/bin/env python3
"""Pre-bake an index texture (R = column 0..255, A = alpha) from day art + palette_lut.png.

Useful for large spritesheets/atlases or engines where offline baking is faster than load-time indexing.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from lut_core import build_index_image


def main() -> int:
    parser = argparse.ArgumentParser(description="Pre-bake a LUT index texture from day art.")
    parser.add_argument("art", help="Source day-art PNG")
    parser.add_argument("lut", help="palette_lut.png")
    parser.add_argument("-o", "--output", required=True, help="Output index texture PNG")
    parser.add_argument("--miss-map", help="Optional debug PNG highlighting missed pixels in bright magenta")
    args = parser.parse_args()

    art_img = Image.open(args.art).convert("RGBA")
    lut_img = Image.open(args.lut).convert("RGBA")

    idx_img, misses, miss_mask = build_index_image(art_img, lut_img)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    idx_img.save(out_path, format="PNG")
    print(f"Wrote index texture: {out_path} ({idx_img.width}x{idx_img.height}), misses={misses}")

    if args.miss_map:
        art_arr = np.asarray(art_img, dtype=np.uint8).copy()
        # Dim matched pixels and highlight missed pixels in magenta
        art_arr[~miss_mask, :3] = (art_arr[~miss_mask, :3].astype(np.float32) * 0.35).astype(np.uint8)
        art_arr[miss_mask] = [255, 0, 255, 255]
        mm_path = Path(args.miss_map)
        mm_path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(art_arr, mode="RGBA").save(mm_path, format="PNG")
        print(f"Wrote miss heatmap: {mm_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
