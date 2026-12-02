#!/usr/bin/env python3
"""
CLI Tool: Procedural pixel-art sprite sheet generator for 10 px swallows and 11 px fish.
Generates a 3-row (-15, 0, +15 deg via whole-pixel column shift) x 4-column (flap/swish)
PNG sprite sheet plus a companion JSON atlas file.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image

# Legend: '.' transparent, 'D' dark, 'M' mid, 'L' light/belly, 'A' accent
SWALLOW_FRAMES: List[List[str]] = [
    # Frame 0: Wings high
    [
        "....DD......",
        "...DMD......",
        "...MM.......",
        ".D.MMDDM....",
        "DDDDMMMMDA..",
        "..D.LLLL....",
        "............",
        "............",
    ],
    # Frame 1: Wings level / mid-down
    [
        "............",
        "............",
        "....DMD.....",
        ".D.DMMMDD...",
        "DDDDMMMMDA..",
        "..D.LLLL....",
        "............",
        "............",
    ],
    # Frame 2: Wings down
    [
        "............",
        "............",
        "............",
        ".D..DDDM....",
        "DDDDMMMMDA..",
        "..D.LLMD....",
        "....DMD.....",
        "....DD......",
    ],
    # Frame 3: Wings mid-up
    [
        "............",
        "....DD......",
        "...DMM......",
        ".D.DMMDD....",
        "DDDDMMMMDA..",
        "..D.LLLL....",
        "............",
        "............",
    ],
]

FISH_FRAMES: List[List[str]] = [
    # Frame 0: Tail neutral
    [
        "............",
        "....DDDD....",
        ".D.DMMMMDD..",
        ".DDMLLLLMMD.",
        ".D..LLLLD...",
        "............",
    ],
    # Frame 1: Tail up
    [
        ".D..........",
        "..D.DDDD....",
        "..DDMMMMDD..",
        "...MLLLLMMD.",
        "....LLLLD...",
        "............",
    ],
    # Frame 2: Tail neutral
    [
        "............",
        "....DDDD....",
        ".D.DMMMMDD..",
        ".DDMLLLLMMD.",
        ".D..LLLLD...",
        "............",
    ],
    # Frame 3: Tail down
    [
        "............",
        "....DDDD....",
        "...DMMMMDD..",
        "..DDLLLLMMD.",
        ".D..LLLLD...",
        ".D..........",
    ],
]

DEFAULT_PALETTES = {
    "swallow": {
        "D": (30, 36, 54, 255),
        "M": (51, 65, 92, 255),
        "L": (217, 207, 193, 255),
        "A": (122, 75, 58, 255),
    },
    "fish": {
        "D": (38, 70, 83, 255),
        "M": (69, 123, 157, 255),
        "L": (168, 218, 220, 255),
        "A": (29, 53, 87, 255),
    },
}


def hex_to_rgba(h: str) -> Tuple[int, int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def render_pitch_frame(
    grid: List[str],
    palette: Dict[str, Tuple[int, int, int, int]],
    pitch_deg: int,
    cell_w: int,
    cell_h: int,
) -> Image.Image:
    img = Image.new("RGBA", (cell_w, cell_h), (0, 0, 0, 0))
    gh = len(grid)
    gw = len(grid[0])
    ox = (cell_w - gw) // 2
    oy = (cell_h - gh) // 2
    cx = (gw - 1) / 2.0
    tan_a = math.tan(math.radians(pitch_deg))

    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == "." or ch not in palette:
                continue
            dy = int(round((x - cx) * tan_a))
            px = ox + x
            py = oy + y + dy
            if 0 <= px < cell_w and 0 <= py < cell_h:
                img.putpixel((px, py), palette[ch])
    return img


def generate_sheet(
    kind: str,
    out_png: Path,
    out_atlas: Path,
    palette_hex: Dict[str, str] | None = None,
    upscale: int = 1,
) -> dict:
    frames = SWALLOW_FRAMES if kind == "swallow" else FISH_FRAMES
    palette = dict(DEFAULT_PALETTES[kind])
    if palette_hex:
        for k, v in palette_hex.items():
            if k in palette and v:
                palette[k] = hex_to_rgba(v)

    pitches = [-15, 0, 15]
    cell_w = 14
    cell_h = 12 if kind == "swallow" else 10
    sheet = Image.new("RGBA", (cell_w * len(frames), cell_h * len(pitches)), (0, 0, 0, 0))

    atlas_frames = []
    for r, pitch in enumerate(pitches):
        for c, grid in enumerate(frames):
            tile = render_pitch_frame(grid, palette, pitch, cell_w, cell_h)
            sheet.paste(tile, (c * cell_w, r * cell_h))
            atlas_frames.append(
                {
                    "pitch_deg": pitch,
                    "frame_index": c,
                    "x": c * cell_w * upscale,
                    "y": r * cell_h * upscale,
                    "w": cell_w * upscale,
                    "h": cell_h * upscale,
                }
            )

    if upscale > 1:
        sheet = sheet.resize((sheet.width * upscale, sheet.height * upscale), Image.Resampling.NEAREST)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png)

    atlas = {
        "kind": kind,
        "facing": "right",
        "cell_width": cell_w * upscale,
        "cell_height": cell_h * upscale,
        "rows_pitch_deg": pitches,
        "cols_frames": len(frames),
        "upscale": upscale,
        "image": out_png.name,
        "frames": atlas_frames,
    }
    out_atlas.write_text(json.dumps(atlas, indent=2), encoding="utf-8")
    return atlas


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate procedural 10-11px pixel-art boids sprite sheets.")
    parser.add_argument("--kind", choices=["swallow", "fish"], required=True)
    parser.add_argument("--out-png", type=Path, required=True)
    parser.add_argument("--out-atlas", type=Path, default=None)
    parser.add_argument("--dark", type=str, default=None, help="Hex color for dark silhouette (e.g. #1e2436)")
    parser.add_argument("--mid", type=str, default=None, help="Hex color for mid tone")
    parser.add_argument("--light", type=str, default=None, help="Hex color for light/belly tone")
    parser.add_argument("--accent", type=str, default=None, help="Hex color for accent")
    parser.add_argument("--upscale", type=int, default=1, help="Nearest-neighbor integer upscale factor")
    args = parser.parse_args()

    out_atlas = args.out_atlas or args.out_png.with_suffix(".json")
    pal = {"D": args.dark, "M": args.mid, "L": args.light, "A": args.accent}
    atlas = generate_sheet(args.kind, args.out_png, out_atlas, pal, upscale=max(1, args.upscale))
    print(f"Generated {args.out_png} ({atlas['cell_width']}x{atlas['cell_height']} cells, 3 pitches x 4 frames)")


if __name__ == "__main__":
    main()
