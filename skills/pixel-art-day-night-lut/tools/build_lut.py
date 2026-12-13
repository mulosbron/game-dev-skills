#!/usr/bin/env python3
"""Build a 5-row (Day, Dusk, Blue Hour, Night, Dawn) Color Lookup Table PNG from day pixel art.

Supports:
- Extracting Row 0 deterministically from one or more day-art PNGs
- Applying the tested OKLab Night formula and gentler Dusk/Blue Hour/Dawn formulas
- Applying hand-picked JSON overrides for sky, stars, moon, window glass, lamps, and water
- Exporting an enlarged visual preview strip for artist inspection
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

from PIL import Image

from lut_core import (
    DEFAULT_ROW_NAMES,
    RGB,
    build_lut_image,
    extract_palette,
    hex_to_rgb,
    rgb_to_hex,
)


def load_overrides(path: Path) -> tuple[Dict[RGB, Dict[str, RGB]], List[RGB], Dict[str, RGB], float]:
    data = json.loads(path.read_text(encoding="utf-8"))
    overrides: Dict[RGB, Dict[str, RGB]] = {}
    for day_hex, row_map in data.get("overrides", {}).items():
        day_rgb = hex_to_rgb(day_hex)
        overrides[day_rgb] = {row_name: hex_to_rgb(val) for row_name, val in row_map.items()}

    water_colors = [hex_to_rgb(h) for h in data.get("water_colors", [])]
    sky_by_row = {k: hex_to_rgb(v) for k, v in data.get("sky_by_row", {}).items()}
    water_sky_mix = float(data.get("water_sky_mix", 0.35))
    return overrides, water_colors, sky_by_row, water_sky_mix


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate palette_lut.png from day pixel art.")
    parser.add_argument("inputs", nargs="+", help="One or more day-art PNG files")
    parser.add_argument("-o", "--output", required=True, help="Output LUT PNG path (e.g. palette_lut.png)")
    parser.add_argument("--overrides", help="Optional JSON file with hand-picked sky/window/star/water overrides")
    parser.add_argument("--preview", help="Optional scaled-up preview PNG path for visual inspection")
    parser.add_argument("--preview-scale", type=int, default=16, help="Pixel scale factor for --preview (default: 16)")
    parser.add_argument("--dump-palette", help="Optional JSON file to dump Row 0 hex colors for creating overrides")
    args = parser.parse_args()

    images = [Image.open(p).convert("RGBA") for p in args.inputs]
    row0 = extract_palette(images, sort_by_oklab=True)

    if len(row0) > 256:
        print(
            f"Error: Art uses {len(row0)} distinct colors (max 256 for 1-channel LUT). "
            "Quantize your art first or use 2-channel encoding.",
            file=sys.stderr,
        )
        return 1

    overrides: Dict[RGB, Dict[str, RGB]] = {}
    water_colors: List[RGB] = []
    sky_by_row: Dict[str, RGB] = {}
    water_sky_mix = 0.35

    if args.overrides:
        overrides, water_colors, sky_by_row, water_sky_mix = load_overrides(Path(args.overrides))

    lut = build_lut_image(
        row0_colors=row0,
        row_names=DEFAULT_ROW_NAMES,
        overrides=overrides,
        water_colors=water_colors,
        sky_by_row=sky_by_row,
        water_sky_mix=water_sky_mix,
    )

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lut.save(out_path, format="PNG")
    print(f"Wrote LUT: {out_path} ({lut.width}x{lut.height}, rows={list(DEFAULT_ROW_NAMES)})")

    if args.preview:
        scale = max(1, args.preview_scale)
        prev = lut.resize((lut.width * scale, lut.height * scale), resample=Image.Resampling.NEAREST)
        prev_path = Path(args.preview)
        prev_path.parent.mkdir(parents=True, exist_ok=True)
        prev.save(prev_path, format="PNG")
        print(f"Wrote scaled preview: {prev_path} ({prev.width}x{prev.height})")

    if args.dump_palette:
        dump_path = Path(args.dump_palette)
        dump_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "row0_count": len(row0),
            "row_names": list(DEFAULT_ROW_NAMES),
            "row0_hex": [rgb_to_hex(c) for c in row0],
        }
        dump_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"Wrote palette manifest: {dump_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
