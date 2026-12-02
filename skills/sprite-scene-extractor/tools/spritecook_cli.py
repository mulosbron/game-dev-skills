#!/usr/bin/env python3
"""Unified CLI for the SpriteCook clean-plate sprite separation pipeline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.diff_analyzer import analyze_diff
from scripts.prop_extractor import extract_props_batch
from scripts.scene_compositor import composite_scene
from scripts.sheet_processor import slice_sprite_sheet
from scripts.sprite_cleaner import clean_manifest_batch


def _parse_int_list(raw: str | None) -> list[int]:
    if not raw:
        return []
    return [int(x.strip()) for x in raw.split(",") if x.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="spritecook_cli",
        description="Extract, clean, verify, and slice pixel-art game sprites from AI-generated scenes.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # Step 3: diff
    p_diff = sub.add_parser("diff", help="Compute diff heatmap and propose rough prop boxes")
    p_diff.add_argument("--scene", required=True, help="Original AI-generated scene PNG")
    p_diff.add_argument("--plate", required=True, help="Prop-removed clean-plate PNG")
    p_diff.add_argument("--out-dir", required=True, help="Output directory for diff artifacts")
    p_diff.add_argument("--filter-size", type=int, default=3)
    p_diff.add_argument("--threshold", type=float, default=70.0)
    p_diff.add_argument("--min-area", type=int, default=40)
    p_diff.add_argument("--pad", type=int, default=6)

    # Step 4: extract
    p_ext = sub.add_parser("extract", help="Cut props out at exact scene coordinates")
    p_ext.add_argument("--scene", required=True)
    p_ext.add_argument("--plate", required=True)
    p_ext.add_argument("--boxes", required=True, help="Path to boxes.json")
    p_ext.add_argument("--out-dir", required=True)

    # Step 5: clean
    p_clean = sub.add_parser("clean", help="Trim arms/bars, drop ground rims, remove glows/shadows")
    p_clean.add_argument("--manifest", required=True, help="Path to extracted scene_manifest.json")
    p_clean.add_argument("--plate", required=True, help="Clean plate PNG")
    p_clean.add_argument("--rules", default=None, help="Path to boxes.json containing cleanup rules")
    p_clean.add_argument("--out-dir", required=True)

    # Verification: compose
    p_comp = sub.add_parser("compose", help="Re-composite extracted sprites back onto clean plate")
    p_comp.add_argument("--plate", required=True)
    p_comp.add_argument("--manifest", required=True)
    p_comp.add_argument("--out", required=True, help="Output composite PNG path")
    p_comp.add_argument("--scene", default=None, help="Optional original scene for MAE verification")

    # Step 6: slice-sheet
    p_slice = sub.add_parser("slice-sheet", help="Slice an MxN animated sprite sheet into RGBA frames")
    p_slice.add_argument("--sheet", required=True, help="Input sprite sheet PNG")
    p_slice.add_argument("--out-dir", required=True)
    p_slice.add_argument("--rows", type=int, default=2)
    p_slice.add_argument("--cols", type=int, default=2)
    p_slice.add_argument("--bg-tolerance", type=float, default=24.0)
    p_slice.add_argument("--flip-cells", default="", help="Comma-separated 0-based cell indices to flip")
    p_slice.add_argument("--target-height", type=int, default=None, help="Expected sprite height in px")
    p_slice.add_argument("--rescale", action="store_true", help="Nearest-neighbor rescale to target height")
    p_slice.add_argument("--duration-ms", type=int, default=160)
    p_slice.add_argument("--prefix", default="frame")

    args = parser.parse_args(argv)

    if args.command == "diff":
        result = analyze_diff(
            args.scene,
            args.plate,
            args.out_dir,
            filter_size=args.filter_size,
            threshold=args.threshold,
            min_area=args.min_area,
            pad=args.pad,
        )
    elif args.command == "extract":
        result = extract_props_batch(args.scene, args.plate, args.boxes, args.out_dir)
    elif args.command == "clean":
        result = clean_manifest_batch(args.manifest, args.plate, args.rules, args.out_dir)
    elif args.command == "compose":
        result = composite_scene(args.plate, args.manifest, args.out, scene_path=args.scene)
    elif args.command == "slice-sheet":
        result = slice_sprite_sheet(
            args.sheet,
            args.out_dir,
            rows=args.rows,
            cols=args.cols,
            bg_tolerance=args.bg_tolerance,
            flip_cells=_parse_int_list(args.flip_cells),
            target_height=args.target_height,
            rescale_to_target=args.rescale,
            frame_duration_ms=args.duration_ms,
            prefix=args.prefix,
        )
    else:
        parser.error(f"Unknown command: {args.command}")
        return 2

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
