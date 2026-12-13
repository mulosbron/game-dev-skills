#!/usr/bin/env python3
"""CLI calculator & preset exporter for 2D platformer jump forgiveness parameters.

Validates coyote time, jump buffer, and corner correction against SpriteCook & Celeste heuristics:
- coyote_time * run_speed < character_width
- corner_px integer in [tile_size / 8, tile_size / 2]
- fixed-tick counts = round(window * tps)
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any, Dict, List


def evaluate_tuning(
    run_speed: float,
    tile_size: int,
    char_width: float,
    tps: int,
    coyote_time: float,
    jump_buffer: float,
    corner_px: int,
    ppu: float,
) -> Dict[str, Any]:
    coyote_ticks = round(coyote_time * tps)
    buffer_ticks = round(jump_buffer * tps)
    overhang_px = coyote_time * run_speed
    overhang_ratio = overhang_px / char_width if char_width > 0 else float("inf")

    min_corner = max(1, math.floor(tile_size / 8))
    max_corner = max(1, math.ceil(tile_size / 2))
    corner_ratio = corner_px / tile_size if tile_size > 0 else 0.0

    warnings: List[str] = []
    if coyote_time > 0 and overhang_px >= char_width:
        warnings.append(
            f"Coyote overhang ({overhang_px:.1f} px) >= character width ({char_width:.1f} px). "
            f"Consider lowering coyote_time below {char_width / max(run_speed, 1e-6):.3f} s."
        )
    if jump_buffer > 0.2:
        warnings.append(
            f"jump_buffer ({jump_buffer:.3f} s) is long; forgotten midair presses may fire on landing."
        )
    if corner_px > 0 and (corner_px < min_corner or corner_px > max_corner):
        warnings.append(
            f"corner_px ({corner_px} px) is outside recommended 1/8..1/2 tile range "
            f"([{min_corner}..{max_corner}] px for {tile_size} px tiles)."
        )
    if corner_px > max_corner:
        warnings.append("Large corner_px may cause a visible snap/pop when nudging.")

    return {
        "inputs": {
            "run_speed_px_s": run_speed,
            "tile_size_px": tile_size,
            "character_width_px": char_width,
            "ticks_per_second": tps,
            "coyote_time_s": coyote_time,
            "jump_buffer_s": jump_buffer,
            "corner_px": corner_px,
            "pixels_per_unit": ppu,
        },
        "derived": {
            "coyote_ticks": coyote_ticks,
            "jump_buffer_ticks": buffer_ticks,
            "coyote_overhang_px": round(overhang_px, 2),
            "coyote_overhang_to_char_width": round(overhang_ratio, 3),
            "recommended_corner_range_px": [min_corner, max_corner],
            "corner_to_tile_ratio": round(corner_ratio, 3),
            "max_cleared_overlap_px": f"< {corner_px} px (exact {corner_px} px does NOT clear)"
            if corner_px > 0
            else "disabled",
            "unity_run_speed_units_s": round(run_speed / ppu, 4),
        },
        "warnings": warnings,
        "status": "OK" if not warnings else "REVIEW_WARNINGS",
    }


def format_godot(data: Dict[str, Any]) -> str:
    inp = data["inputs"]
    return (
        "# Godot 4 (@export snippet)\n"
        f"@export var run_speed := {inp['run_speed_px_s']:.1f}\n"
        f"@export var coyote_time := {inp['coyote_time_s']:.3f}  # {data['derived']['coyote_ticks']} ticks @ {inp['ticks_per_second']} Hz\n"
        f"@export var jump_buffer := {inp['jump_buffer_s']:.3f}  # {data['derived']['jump_buffer_ticks']} ticks @ {inp['ticks_per_second']} Hz\n"
        f"@export var corner_px := {inp['corner_px']}         # {data['derived']['corner_to_tile_ratio']*100:.1f}% of {inp['tile_size_px']} px tile"
    )


def format_unity(data: Dict[str, Any]) -> str:
    inp = data["inputs"]
    return (
        "// Unity C# ([SerializeField] snippet)\n"
        f"[SerializeField] private float runSpeed = {data['derived']['unity_run_speed_units_s']}f; // {inp['run_speed_px_s']} px/s at {inp['pixels_per_unit']} PPU\n"
        f"[SerializeField] private float coyoteTime = {inp['coyote_time_s']}f;\n"
        f"[SerializeField] private float jumpBuffer = {inp['jump_buffer_s']}f;\n"
        f"[SerializeField] private int cornerPx = {inp['corner_px']};\n"
        f"[SerializeField] private float pixelsPerUnit = {inp['pixels_per_unit']}f;"
    )


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Calculate and validate 2D platformer jump forgiveness parameters."
    )
    parser.add_argument("--run-speed", type=float, default=150.0, help="Horizontal run speed in px/s (default: 150)")
    parser.add_argument("--tile-size", type=int, default=32, help="Tile size in px (default: 32)")
    parser.add_argument("--char-width", type=float, default=28.0, help="Character collider width in px (default: 28)")
    parser.add_argument("--tps", type=int, default=60, help="Fixed physics ticks per second (default: 60)")
    parser.add_argument("--coyote-time", type=float, default=0.1, help="Coyote time in seconds (default: 0.1)")
    parser.add_argument("--jump-buffer", type=float, default=0.1, help="Jump buffer in seconds (default: 0.1)")
    parser.add_argument("--corner-px", type=int, default=4, help="Corner correction limit in whole px (default: 4)")
    parser.add_argument("--ppu", type=float, default=32.0, help="Unity Pixels Per Unit (default: 32)")
    parser.add_argument(
        "--format",
        choices=["summary", "json", "godot", "unity", "all"],
        default="summary",
        help="Output format (default: summary)",
    )
    args = parser.parse_args(argv)

    data = evaluate_tuning(
        run_speed=args.run_speed,
        tile_size=args.tile_size,
        char_width=args.char_width,
        tps=args.tps,
        coyote_time=args.coyote_time,
        jump_buffer=args.jump_buffer,
        corner_px=args.corner_px,
        ppu=args.ppu,
    )

    if args.format == "json":
        print(json.dumps(data, indent=2))
        return 0

    if args.format == "godot":
        print(format_godot(data))
        return 0

    if args.format == "unity":
        print(format_unity(data))
        return 0

    d = data["derived"]
    i = data["inputs"]
    print(f"Status: {data['status']}")
    print(f"Tick Rate: {i['ticks_per_second']} Hz")
    print(
        f"Coyote Time: {i['coyote_time_s']} s -> {d['coyote_ticks']} ticks "
        f"(overhang {d['coyote_overhang_px']} px = {d['coyote_overhang_to_char_width']*100:.1f}% of {i['character_width_px']} px width)"
    )
    print(f"Jump Buffer: {i['jump_buffer_s']} s -> {d['jump_buffer_ticks']} ticks")
    print(
        f"Corner Size: {i['corner_px']} px ({d['corner_to_tile_ratio']*100:.1f}% of {i['tile_size_px']} px tile; "
        f"recommended {d['recommended_corner_range_px'][0]}..{d['recommended_corner_range_px'][1]} px)"
    )
    print(f"Clear Rule:  {d['max_cleared_overlap_px']}")

    if data["warnings"]:
        print("\nWarnings:")
        for w in data["warnings"]:
            print(f"  - {w}")

    if args.format == "all":
        print("\n" + format_godot(data))
        print("\n" + format_unity(data))

    return 0


if __name__ == "__main__":
    sys.exit(main())
