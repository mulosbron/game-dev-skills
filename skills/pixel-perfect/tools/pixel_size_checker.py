#!/usr/bin/env python3
"""Detect the true art pixel size of sprite images and flag mixed pixel sizes (mixels)."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Dict, Iterable, List

from PIL import Image

IMAGE_EXTENSIONS = {".png", ".bmp", ".gif", ".tga", ".webp"}


def pixel_size(image: Image.Image) -> int:
    """Return how many image pixels wide one art pixel is.

    1 for native art, 2 for art scaled up 2x with nearest-neighbor, etc.
    Computed as the largest divisor of every horizontal and vertical run of equal RGBA pixels.
    """
    rgba = image.convert("RGBA")
    w, h = rgba.size
    if w == 0 or h == 0:
        return 0
    px = rgba.load()
    size = 0
    for across in (True, False):
        outer = h if across else w
        inner = w if across else h
        for a in range(outer):
            run = 1
            for b in range(1, inner + 1):
                here = (px[b, a] if across else px[a, b]) if b < inner else None
                before = px[b - 1, a] if across else px[a, b - 1]
                if here == before:
                    run += 1
                else:
                    size = math.gcd(size, run)
                    run = 1
            if size == 1:
                return 1
    return size


def inspect_file(path: Path) -> Dict[str, object]:
    with Image.open(path) as img:
        w, h = img.size
        ps = pixel_size(img)
    return {
        "file": str(path),
        "width": w,
        "height": h,
        "pixel_size": ps,
        "native_size": [w // ps, h // ps] if ps > 0 else [w, h],
    }


def iter_images(targets: Iterable[Path]) -> List[Path]:
    files: List[Path] = []
    for target in targets:
        if target.is_file() and target.suffix.lower() in IMAGE_EXTENSIONS:
            files.append(target)
        elif target.is_dir():
            for p in sorted(target.rglob("*")):
                if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS:
                    files.append(p)
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit sprite/tile images for native pixel size and mixed pixel sizes (mixels)."
    )
    parser.add_argument("paths", nargs="+", type=Path, help="Image files or directories to scan")
    parser.add_argument("--expected", type=int, default=1, help="Expected pixel_size (default: 1)")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args(argv)

    images = iter_images(args.paths)
    if not images:
        print("No supported image files found.")
        return 1

    results = [inspect_file(p) for p in images]
    offenders = [r for r in results if r["pixel_size"] != args.expected]
    distinct_sizes = sorted({r["pixel_size"] for r in results})

    report = {
        "scanned": len(results),
        "expected_pixel_size": args.expected,
        "distinct_pixel_sizes": distinct_sizes,
        "mixed_sizes_detected": len(distinct_sizes) > 1,
        "offenders_count": len(offenders),
        "files": results,
        "note": "AI-generated or fractionally scaled sprites often report pixel_size=1 despite chunky visuals; verify visually against a 1x reference tile.",
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Scanned {len(results)} image(s) | Expected pixel_size={args.expected}")
        print("-" * 78)
        for r in results:
            flag = "OK" if r["pixel_size"] == args.expected else f"MISMATCH ({r['pixel_size']}x)"
            nw, nh = r["native_size"]
            print(f"[{flag:14}] {r['width']:4}x{r['height']:<4} -> native {nw:4}x{nh:<4} | {r['file']}")
        print("-" * 78)
        if offenders:
            print(f"Found {len(offenders)} asset(s) breaking expected pixel_size={args.expected}. Ask before resizing.")
        else:
            print("All scanned images match expected pixel_size.")
            print("Reminder: AI-generated or 1.5x scaled art can still report pixel_size=1; compare visually with a 1x tile.")

    return 2 if offenders else 0


if __name__ == "__main__":
    raise SystemExit(main())
