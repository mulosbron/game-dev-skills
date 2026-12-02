#!/usr/bin/env python3
"""Audit pixel-art PNGs before building a day-night Color Lookup Table (LUT).

Checks:
- Distinct opaque RGB color count per file and combined (warns if > 256)
- Semi-transparent pixels (possible anti-aliasing)
- Near-duplicate color pairs within 1..4 RGB steps (intentional night-only pixels vs stray noise)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image

from lut_core import RGB, extract_palette, rgb_to_hex


def find_near_duplicates(colors: List[RGB], max_step: int = 4) -> List[Dict[str, object]]:
    pairs: List[Dict[str, object]] = []
    n = len(colors)
    for i in range(n):
        r1, g1, b1 = colors[i]
        for j in range(i + 1, n):
            r2, g2, b2 = colors[j]
            linf = max(abs(r1 - r2), abs(g1 - g2), abs(b1 - b2))
            if 1 <= linf <= max_step:
                pairs.append(
                    {
                        "color_a": rgb_to_hex(colors[i]),
                        "color_b": rgb_to_hex(colors[j]),
                        "max_channel_diff": linf,
                    }
                )
    return pairs


def audit_images(paths: List[Path], near_step: int = 4) -> Dict[str, object]:
    loaded: List[Image.Image] = []
    per_file: List[Dict[str, object]] = []

    for p in paths:
        img = Image.open(p).convert("RGBA")
        loaded.append(img)
        arr = np.asarray(img, dtype=np.uint8)
        alpha = arr[..., 3]
        semi_transparent = int(np.sum((alpha > 0) & (alpha < 255)))
        pal = extract_palette([img])
        per_file.append(
            {
                "file": str(p),
                "size": [img.width, img.height],
                "distinct_colors": len(pal),
                "semi_transparent_pixels": semi_transparent,
                "exceeds_256": len(pal) > 256,
            }
        )

    combined_palette = extract_palette(loaded)
    near_dups = find_near_duplicates(combined_palette, max_step=near_step)

    warnings: List[str] = []
    if len(combined_palette) > 256:
        warnings.append(
            f"Combined art uses {len(combined_palette)} colors (> 256 red-channel limit). "
            "Reduce palette or use 2-channel index encoding."
        )
    if any(f["semi_transparent_pixels"] > 0 for f in per_file):
        warnings.append(
            "Semi-transparent pixels detected (possible anti-aliasing). Keep pixel art hard-edged."
        )

    return {
        "files_audited": len(paths),
        "total_distinct_colors": len(combined_palette),
        "fits_single_channel_256": len(combined_palette) <= 256,
        "near_duplicate_pairs_count": len(near_dups),
        "near_duplicate_pairs": near_dups[:50],
        "warnings": warnings,
        "per_file": per_file,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit pixel-art assets for LUT compatibility.")
    parser.add_argument("inputs", nargs="+", help="PNG file(s) or directory(ies) to scan")
    parser.add_argument("--near-step", type=int, default=4, help="Max RGB step for near-duplicate check (default: 4)")
    parser.add_argument("--json", dest="as_json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()

    pngs: List[Path] = []
    for raw in args.inputs:
        p = Path(raw)
        if p.is_dir():
            pngs.extend(sorted(p.rglob("*.png")))
        elif p.is_file():
            pngs.append(p)
        else:
            print(f"Error: path not found: {p}", file=sys.stderr)
            return 2

    if not pngs:
        print("Error: no PNG files found.", file=sys.stderr)
        return 2

    report = audit_images(pngs, near_step=args.near_step)

    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Audited {report['files_audited']} PNG file(s)")
        print(f"Total distinct opaque colors: {report['total_distinct_colors']} / 256")
        print(f"Fits 1-channel LUT: {'YES' if report['fits_single_channel_256'] else 'NO'}")
        print(f"Near-duplicate pairs (1..{args.near_step} RGB steps): {report['near_duplicate_pairs_count']}")
        for f in report["per_file"]:
            print(
                f"  - {f['file']} ({f['size'][0]}x{f['size'][1]}): "
                f"{f['distinct_colors']} colors, {f['semi_transparent_pixels']} semi-transparent px"
            )
        if report["near_duplicate_pairs"]:
            print("Near-duplicate pairs (verify if intentional stars/moon/glass vs noise):")
            for pair in report["near_duplicate_pairs"][:15]:
                print(
                    f"  {pair['color_a']} <-> {pair['color_b']} (max diff: {pair['max_channel_diff']})"
                )
        for w in report["warnings"]:
            print(f"WARNING: {w}")

    return 0 if report["fits_single_channel_256"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
