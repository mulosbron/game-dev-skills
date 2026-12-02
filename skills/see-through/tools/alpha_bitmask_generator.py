#!/usr/bin/env python3
"""Bakes an occluder sprite PNG's alpha channel into a compact 1-bit-per-pixel bitmask
for fast CPU cover-grid queries in engines without Sprite2D.is_pixel_opaque."""

import argparse
import base64
import json
from PIL import Image


def bake_alpha_bitmask(image_path: str, alpha_threshold: int = 128) -> dict:
    img = Image.open(image_path).convert("RGBA")
    w, h = img.size
    pixels = img.load()
    total_bits = w * h
    buf = bytearray((total_bits + 7) // 8)

    for y in range(h):
        for x in range(w):
            if pixels[x, y][3] >= alpha_threshold:
                idx = y * w + x
                buf[idx >> 3] |= 1 << (idx & 7)

    return {
        "width": w,
        "height": h,
        "alpha_threshold": alpha_threshold,
        "bitmask_base64": base64.b64encode(bytes(buf)).decode("ascii"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Bake PNG alpha channel into a 1-bit bitmask JSON.")
    parser.add_argument("image", help="Path to occluder PNG")
    parser.add_argument("--out", required=True, help="Output JSON path")
    parser.add_argument("--alpha-threshold", type=int, default=128)
    args = parser.parse_args()

    data = bake_alpha_bitmask(args.image, args.alpha_threshold)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"Baked {data['width']}x{data['height']} alpha bitmask -> {args.out}")


if __name__ == "__main__":
    main()
