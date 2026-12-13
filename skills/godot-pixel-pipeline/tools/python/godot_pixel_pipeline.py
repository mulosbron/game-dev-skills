#!/usr/bin/env python3
"""
godot_pixel_pipeline.py — Godot pixel-art asset batch processing.

raw_assets/ -> processed/
1. Nearest-neighbor resize (--scale or --size)
2. Alpha cleanup (snaps semi-transparent pixels to 0 or 255)
3. Palette quantize (fixed palette PNG or N-color median cut, dither OFF)

Usage:
  python3 godot_pixel_pipeline.py --scale 4
  python3 godot_pixel_pipeline.py --size 64 64 --colors 32
  python3 godot_pixel_pipeline.py --palette sweetie16.png --scale 3
Requirement: pip install pillow
"""
import argparse
from pathlib import Path

from PIL import Image

IMG_EXTS = {".png", ".bmp", ".jpg", ".jpeg", ".webp"}


def process_image(
    img: Image.Image,
    size=None,
    scale=None,
    colors=None,
    palette=None,
    alpha_threshold: int = 128,
) -> Image.Image:
    img = img.convert("RGBA")

    # 1) Resize — NEAREST ONLY. Bilinear/bicubic destroys crisp pixel edges.
    if scale and scale != 1:
        size = (img.width * scale, img.height * scale)
    if size and size != img.size:
        img = img.resize(size, Image.NEAREST)

    # 2) Alpha cleanup: snap below threshold to 0, >= threshold to 255.
    alpha = img.getchannel("A").point(lambda a: 255 if a >= alpha_threshold else 0)

    # 3) Quantize — dither OFF. Split alpha because Pillow quantize expects RGB/L.
    if palette or colors:
        rgb = img.convert("RGB")
        if palette:
            pal = Image.open(palette).convert("P")
            rgb = rgb.quantize(palette=pal, dither=Image.Dither.NONE)
        else:
            rgb = rgb.quantize(
                colors=colors,
                method=Image.Quantize.MEDIANCUT,
                dither=Image.Dither.NONE,
            )
        img = rgb.convert("RGBA")
        img.putalpha(alpha)
    else:
        img.putalpha(alpha)
    return img


def main() -> None:
    ap = argparse.ArgumentParser(description="Godot pixel-art batch pipeline")
    ap.add_argument("--size", nargs=2, type=int, metavar=("W", "H"), help="Target size in px, e.g. --size 64 64")
    ap.add_argument("--scale", type=int, help="Integer scale multiplier, e.g. --scale 4")
    ap.add_argument("--colors", type=int, help="Max color count (median cut)")
    ap.add_argument("--palette", type=str, help="Fixed indexed palette PNG file")
    ap.add_argument("--alpha", type=int, default=128, help="Alpha cutoff threshold (0-255)")
    ap.add_argument("--src", type=str, default="raw_assets", help="Source directory")
    ap.add_argument("--dst", type=str, default="processed", help="Output directory")
    args = ap.parse_args()

    src, dst = Path(args.src), Path(args.dst)
    if not src.exists():
        raise SystemExit(f"Source directory not found: {src}")

    done = 0
    for path in sorted(src.rglob("*")):
        if path.suffix.lower() not in IMG_EXTS:
            continue
        rel = path.relative_to(src)
        out_path = (dst / rel).with_suffix(".png")
        out_path.parent.mkdir(parents=True, exist_ok=True)

        img = process_image(
            Image.open(path),
            size=tuple(args.size) if args.size else None,
            scale=args.scale,
            colors=args.colors,
            palette=args.palette,
            alpha_threshold=args.alpha,
        )
        img.save(out_path, "PNG")
        done += 1
        print(f"[ok] {rel} -> {out_path} ({img.width}x{img.height})")

    print(f"Processed {done} file(s).")


if __name__ == "__main__":
    main()
