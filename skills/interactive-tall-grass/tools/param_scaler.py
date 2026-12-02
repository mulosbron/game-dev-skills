#!/usr/bin/env python3
"""
param_scaler.py — Scale Interactive Tall Grass parameters from the 32 px reference
player height to any target pixel-art sprite height and fixed tick rate.

Usage:
    python3 tools/param_scaler.py --player-height 48 --tick-rate 60 --format json
    python3 tools/param_scaler.py --player-height 16 --format godot
    python3 tools/param_scaler.py --player-height 64 --format unity
"""

from __future__ import annotations

import argparse
import json
from typing import Dict, Any

REFERENCE_PLAYER_HEIGHT = 32.0


def scale_params(player_height: float, tick_rate: int = 60) -> Dict[str, Any]:
    s = player_height / REFERENCE_PLAYER_HEIGHT

    def lin(val: float) -> float:
        return round(val * s, 3)

    def lin_int(val: int, minimum: int = 1) -> int:
        return max(minimum, int(round(val * s)))

    return {
        "meta": {
            "reference_player_height": REFERENCE_PLAYER_HEIGHT,
            "target_player_height": player_height,
            "scale_factor": round(s, 4),
            "tick_rate": tick_rate,
            "dt": round(1.0 / tick_rate, 6),
        },
        "art_and_layout": {
            "tuft_width_px": lin_int(16),
            "tuft_height_px": lin_int(18),
            "solid_base_rows": lin_int(10),
            "spacing_x_px": lin_int(13),
            "spacing_y_px": lin_int(8),
        },
        "grass_physics": {
            "feel_x": lin(12.0),
            "feel_back": lin(4.0),
            "feel_front": lin(10.0),
            "lean_px": lin(7.0),
            "front_x": lin(9.0),
            "front_lean_px": lin(2.0),
            "max_lean_px": lin(8.0),
            "spring_hz": 2.6,
            "damping": 0.22,
            "press_x": lin(7.0),
            "press_back": lin(10.0),
            "press_time": 0.12,
            "recover_time": 0.7,
            "press_squash": 0.67,
            "cover_time": 0.35,
            "cover_squash": 0.1,
            "shake_px": lin(1.3),
            "shake_speed": 55.0,
            "shake_time": 0.35,
            "touch_lean": lin(1.5),
            "touch_cooldown": 0.7,
            "sort_offset": max(1, int(round(1 * s))),
        },
        "wading": {
            "tip_show": lin_int(2),
            "max_hide": lin_int(13),
            "smooth_columns": max(3, lin_int(5) | 1),  # keep odd window size
            "min_piece": max(4, int(round(12 * s * s))),
        },
    }


def format_godot(params: Dict[str, Any]) -> str:
    g = params["grass_physics"]
    w = params["wading"]
    a = params["art_and_layout"]
    lines = [
        f"# Scaled for player_height={params['meta']['target_player_height']} px "
        f"(scale={params['meta']['scale_factor']}x, tick_rate={params['meta']['tick_rate']} Hz)",
        f"# Recommended tuft art: {a['tuft_width_px']}x{a['tuft_height_px']} px, "
        f"solid lower {a['solid_base_rows']} rows, spacing ~{a['spacing_x_px']}x{a['spacing_y_px']} px",
        "",
        "# TallGrass @export values:",
    ]
    for k, v in g.items():
        if isinstance(v, int):
            lines.append(f"@export var {k} := {v}")
        else:
            lines.append(f"@export var {k} := {v}")
    lines.append("")
    lines.append("# Wading constants:")
    lines.append(f"const TIP_SHOW := {w['tip_show']}")
    lines.append(f"const MAX_HIDE := {w['max_hide']}")
    lines.append(f"const SMOOTH_COLUMNS := {w['smooth_columns']}")
    lines.append(f"const MIN_PIECE := {w['min_piece']}")
    return "\n".join(lines)


def format_unity(params: Dict[str, Any]) -> str:
    g = params["grass_physics"]
    w = params["wading"]
    a = params["art_and_layout"]
    lines = [
        f"// Scaled for player_height={params['meta']['target_player_height']} px "
        f"(scale={params['meta']['scale_factor']}x, tick_rate={params['meta']['tick_rate']} Hz)",
        f"// Recommended tuft art: {a['tuft_width_px']}x{a['tuft_height_px']} px, "
        f"solid lower {a['solid_base_rows']} rows, spacing ~{a['spacing_x_px']}x{a['spacing_y_px']} px",
        "",
    ]
    for k, v in g.items():
        camel = "".join(p.capitalize() if i > 0 else p for i, p in enumerate(k.split("_")))
        if isinstance(v, int):
            lines.append(f"public int {camel} = {v};")
        else:
            lines.append(f"public float {camel} = {v}f;")
    lines.append("")
    lines.append(f"public const int TipShow = {w['tip_show']};")
    lines.append(f"public const int MaxHide = {w['max_hide']};")
    lines.append(f"public const int SmoothColumns = {w['smooth_columns']};")
    lines.append(f"public const int MinPiece = {w['min_piece']};")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Scale tall grass pixel parameters to any sprite size.")
    parser.add_argument("--player-height", type=float, default=32.0, help="Player sprite height in pixels (default: 32)")
    parser.add_argument("--tick-rate", type=int, default=60, help="Fixed physics ticks per second (default: 60)")
    parser.add_argument("--format", choices=["json", "godot", "unity"], default="json", help="Output format")
    args = parser.parse_args()

    params = scale_params(args.player_height, args.tick_rate)
    if args.format == "json":
        print(json.dumps(params, indent=2))
    elif args.format == "godot":
        print(format_godot(params))
    elif args.format == "unity":
        print(format_unity(params))


if __name__ == "__main__":
    main()
