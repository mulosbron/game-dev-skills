#!/usr/bin/env python3
"""
Compute the 15th-percentile luminance `dark_cut` across tree and bush RGBA sprites.

Usage:
  python3 compute_dark_cut.py sprite1.png sprite2.png ...
  python3 compute_dark_cut.py assets/trees/ --percentile 15
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List

import numpy as np
from PIL import Image

from pond_water_engine import compute_dark_cut


def collect_pngs(paths: List[Path]) -> List[Path]:
    files: List[Path] = []
    for p in paths:
        if p.is_dir():
            files.extend(sorted(p.glob("*.png")))
        elif p.is_file():
            files.append(p)
    return files


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute reflection dark_cut threshold from tree/bush sprites.")
    parser.add_argument("inputs", nargs="+", type=Path, help="PNG sprite files or directories containing PNGs.")
    parser.add_argument("--percentile", type=float, default=15.0, help="Percentile for darkest pixels (default: 15.0).")
    args = parser.parse_args()

    files = collect_pngs(args.inputs)
    if not files:
        raise SystemExit("No PNG files found in provided inputs.")

    sprites = [np.array(Image.open(f).convert("RGBA")) for f in files]
    cut = compute_dark_cut(sprites, percentile=args.percentile)
    result = {
        "sprite_count": len(files),
        "percentile": args.percentile,
        "dark_cut": round(cut, 3),
        "mid_luma_cut": 110.0,
        "files": [str(f) for f in files],
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
