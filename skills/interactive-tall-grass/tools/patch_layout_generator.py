#!/usr/bin/env python3
"""
patch_layout_generator.py — Generate a y-sorted tall grass patch layout JSON with
automatic edge-tuft detection (tufts with open ground directly behind/above them
on screen are flagged `edge: true` so they are never flattened).

Usage:
    python3 tools/patch_layout_generator.py --width 120 --height 72 --output layout.json
    python3 tools/patch_layout_generator.py --width 120 --height 72 --shape oval --preview preview.png --output layout.json
"""

from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path
from typing import List, Dict, Any, Optional


def generate_patch_layout(
    width: int,
    height: int,
    origin_x: int = 0,
    origin_y: int = 0,
    spacing_x: int = 13,
    spacing_y: int = 8,
    jitter_x: int = 2,
    jitter_y: int = 1,
    tuft_variants: int = 4,
    frame_size: int = 32,
    shape: str = "rect",
    seed: int = 42,
) -> Dict[str, Any]:
    rng = random.Random(seed)
    cx = origin_x + width / 2.0
    cy = origin_y + height / 2.0
    rx = max(1.0, width / 2.0)
    ry = max(1.0, height / 2.0)

    def inside_patch(px: float, py: float) -> bool:
        if shape == "oval":
            return ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2 <= 1.0
        return origin_x <= px <= origin_x + width and origin_y <= py <= origin_y + height

    tufts: List[Dict[str, Any]] = []
    row_idx = 0
    y = origin_y + spacing_y
    while y <= origin_y + height:
        # Stagger alternating rows by half spacing_x for organic coverage
        row_offset = (spacing_x // 2) if (row_idx % 2 == 1) else 0
        x = origin_x + row_offset + spacing_x // 2
        while x <= origin_x + width - spacing_x // 2:
            jx = rng.randint(-jitter_x, jitter_x) if jitter_x > 0 else 0
            jy = rng.randint(-jitter_y, jitter_y) if jitter_y > 0 else 0
            px = x + jx
            py = y + jy
            if inside_patch(px, py):
                tufts.append(
                    {
                        "x": int(px),
                        "y": int(py),
                        "tuft": rng.randrange(tuft_variants),
                        "flip": bool(rng.getrandbits(1)),
                        "phase": round(rng.random(), 4),
                        "edge": False,
                    }
                )
            x += spacing_x
        y += spacing_y
        row_idx += 1

    # Detect edge tufts: a tuft has open ground behind (above) it if no other tuft
    # sits within horizontal spacing_x and vertical band (py - 1.6*spacing_y .. py - 2).
    for i, t in enumerate(tufts):
        has_neighbor_behind = False
        for j, other in enumerate(tufts):
            if i == j:
                continue
            dx = abs(other["x"] - t["x"])
            dy = other["y"] - t["y"]  # negative means above/behind on screen
            if dx <= spacing_x * 0.95 and -(spacing_y * 1.65) <= dy <= -2:
                has_neighbor_behind = True
                break
        t["edge"] = not has_neighbor_behind

    # Sort deterministically by base y, then x
    tufts.sort(key=lambda item: (item["y"], item["x"]))

    return {
        "frame": frame_size,
        "bounds": {
            "x": origin_x,
            "y": origin_y,
            "width": width,
            "height": height,
            "shape": shape,
        },
        "spacing": {"x": spacing_x, "y": spacing_y},
        "tuft_count": len(tufts),
        "edge_count": sum(1 for t in tufts if t["edge"]),
        "tufts": tufts,
    }


def save_preview(layout: Dict[str, Any], preview_path: Path) -> None:
    from PIL import Image, ImageDraw

    b = layout["bounds"]
    pad = 24
    img_w = b["width"] + pad * 2
    img_h = b["height"] + pad * 2
    img = Image.new("RGBA", (img_w, img_h), (48, 86, 44, 255))
    draw = ImageDraw.Draw(img)

    # Dark flat meadow patch background
    if b["shape"] == "oval":
        draw.ellipse(
            [pad, pad, pad + b["width"], pad + b["height"]],
            fill=(26, 52, 28, 255),
        )
    else:
        draw.rectangle(
            [pad, pad, pad + b["width"], pad + b["height"]],
            fill=(26, 52, 28, 255),
        )

    for t in layout["tufts"]:
        px = t["x"] - b["x"] + pad
        py = t["y"] - b["y"] + pad
        # Draw tuft silhouette (orange outline if edge tuft, bright green if normal)
        color = (235, 168, 52, 255) if t["edge"] else (92, 168, 66, 255)
        draw.rectangle([px - 6, py - 14, px + 6, py], fill=color, outline=(18, 38, 20, 255))
        draw.point((px, py), fill=(255, 255, 255, 255))

    preview_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(preview_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a y-sorted tall grass patch layout JSON.")
    parser.add_argument("--width", type=int, default=120, help="Patch width in pixels")
    parser.add_argument("--height", type=int, default=72, help="Patch height in pixels")
    parser.add_argument("--origin-x", type=int, default=0, help="Patch top-left X")
    parser.add_argument("--origin-y", type=int, default=0, help="Patch top-left Y")
    parser.add_argument("--spacing-x", type=int, default=13, help="Horizontal tuft spacing (default: 13)")
    parser.add_argument("--spacing-y", type=int, default=8, help="Vertical row spacing (default: 8)")
    parser.add_argument("--jitter-x", type=int, default=2, help="Max X random jitter in px (default: 2)")
    parser.add_argument("--jitter-y", type=int, default=1, help="Max Y random jitter in px (default: 1)")
    parser.add_argument("--variants", type=int, default=4, help="Number of tuft art sprites (default: 4)")
    parser.add_argument("--frame-size", type=int, default=32, help="Player frame size in px (default: 32)")
    parser.add_argument("--shape", choices=["rect", "oval"], default="oval", help="Patch shape")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed")
    parser.add_argument("--output", type=Path, required=True, help="Output layout JSON path")
    parser.add_argument("--preview", type=Path, default=None, help="Optional PNG preview path")
    args = parser.parse_args()

    layout = generate_patch_layout(
        width=args.width,
        height=args.height,
        origin_x=args.origin_x,
        origin_y=args.origin_y,
        spacing_x=args.spacing_x,
        spacing_y=args.spacing_y,
        jitter_x=args.jitter_x,
        jitter_y=args.jitter_y,
        tuft_variants=args.variants,
        frame_size=args.frame_size,
        shape=args.shape,
        seed=args.seed,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(layout, indent=2), encoding="utf-8")
    print(f"Wrote {layout['tuft_count']} tufts ({layout['edge_count']} edge) -> {args.output}")

    if args.preview:
        save_preview(layout, args.preview)
        print(f"Wrote preview -> {args.preview}")


if __name__ == "__main__":
    main()
