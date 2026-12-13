#!/usr/bin/env python3
"""Scale Celeste's 8 px / 60 tps jump feel parameters to any tile size and tick rate.

Usage:
    python3 jump_param_scaler.py --tile-size 16 --tps 60 --format markdown
    python3 jump_param_scaler.py --tile-size 32 --tps 60 --format gdscript
    python3 jump_param_scaler.py --tile-size 16 --tps 60 --format csharp
    python3 jump_param_scaler.py --tile-size 8 --tps 60 --format json
"""

from __future__ import annotations

import argparse
import json
from typing import Any


CELESTE_BASE_TILE = 8.0


def compute_params(tile_size: float, tps: int = 60, keep_run_speed: float | None = None) -> dict[str, Any]:
    scale = tile_size / CELESTE_BASE_TILE
    run_speed = keep_run_speed if keep_run_speed is not None else round(90.0 * scale, 4)

    params = {
        "meta": {
            "tile_size": tile_size,
            "scale_factor": round(scale, 4),
            "physics_tps": tps,
            "body_size_reference": [round(8.0 * scale, 4), round(11.0 * scale, 4)],
        },
        "values": {
            "jump_speed": round(105.0 * scale, 4),
            "gravity": round(900.0 * scale, 4),
            "max_fall": round(160.0 * scale, 4),
            "run_speed": run_speed,
            "var_jump_time": 0.2,
            "fall_factor": 2.0,
            "apex_speed": round(40.0 * scale, 4),
            "coyote_time": 0.1,
            "jump_buffer": 0.1,
            "corner_px": max(1, round(4.0 * scale)),
            "ledge_px": max(1, round(4.0 * scale)),
            "wall_reach_px": round(3.0 * scale, 4),
            "wall_kick": round(130.0 * scale, 4),
            "wall_kick_time": 0.16,
            "squash_enabled": True,
            "jump_squash_x": 0.6,
            "jump_squash_y": 1.4,
            "land_squash_ref_speed": round(240.0 * scale, 4),
            "land_squash_max_x": 1.6,
            "land_squash_max_y": 0.4,
            "squash_ease_rate": 1.75,
            "dust_min_fall": round(80.0 * scale, 4),
        },
        "ticks": {
            "var_jump_ticks": round(0.2 * tps),
            "coyote_ticks": round(0.1 * tps),
            "jump_buffer_ticks": round(0.1 * tps),
            "wall_kick_ticks": round(0.16 * tps),
        },
        "off_values": {
            "var_jump_time": 0.0,
            "fall_factor": 1.0,
            "apex_speed": 0.0,
            "coyote_time": 0.0,
            "jump_buffer": 0.0,
            "corner_px": 0,
            "ledge_px": 0,
            "wall_reach_px": 0.0,
            "wall_kick_time": 0.0,
            "squash_enabled": False,
        },
    }
    return params


def format_markdown(data: dict[str, Any]) -> str:
    m = data["meta"]
    v = data["values"]
    t = data["ticks"]
    lines = [
        f"# Jump Feel Parameters (Tile: {m['tile_size']} px, Scale: {m['scale_factor']}x, TPS: {m['physics_tps']})",
        "",
        "| Parameter | Value | Ticks / Note | Off Value |",
        "| --- | --- | --- | --- |",
        f"| `jump_speed` | `{v['jump_speed']}` | upward px/s | N/A |",
        f"| `gravity` | `{v['gravity']}` | downward px/s^2 | N/A |",
        f"| `max_fall` | `{v['max_fall']}` | normal cap px/s | N/A |",
        f"| `run_speed` | `{v['run_speed']}` | horizontal px/s | N/A |",
        f"| `var_jump_time` | `{v['var_jump_time']}` s | `{t['var_jump_ticks']}` ticks | `0.0` |",
        f"| `fall_factor` | `{v['fall_factor']}` | fast fall cap `{round(v['max_fall'] * v['fall_factor'], 2)}` | `1.0` |",
        f"| `apex_speed` | `{v['apex_speed']}` | half gravity threshold | `0.0` |",
        f"| `coyote_time` | `{v['coyote_time']}` s | `{t['coyote_ticks']}` ticks | `0.0` |",
        f"| `jump_buffer` | `{v['jump_buffer']}` s | `{t['jump_buffer_ticks']}` ticks | `0.0` |",
        f"| `corner_px` | `{v['corner_px']}` px | whole pixels | `0` |",
        f"| `ledge_px` | `{v['ledge_px']}` px | whole pixels | `0` |",
        f"| `wall_reach_px` | `{v['wall_reach_px']}` px | probe distance | `0.0` (touching only) |",
        f"| `wall_kick` | `{v['wall_kick']}` | away speed px/s | N/A |",
        f"| `wall_kick_time` | `{v['wall_kick_time']}` s | `{t['wall_kick_ticks']}` ticks | `0.0` |",
        f"| `squash_enabled` | `{str(v['squash_enabled']).lower()}` | ease `{v['squash_ease_rate']}/s`, dust >= `{v['dust_min_fall']}` | `false` |",
    ]
    return "\n".join(lines)


def format_gdscript(data: dict[str, Any]) -> str:
    v = data["values"]
    m = data["meta"]
    return f"""# Scaled for {m['tile_size']} px tiles ({m['scale_factor']}x Celeste scale) @ {m['physics_tps']} tps
@export_group("Baseline Movement")
@export var run_speed: float = {v['run_speed']}
@export var jump_speed: float = {v['jump_speed']}
@export var gravity: float = {v['gravity']}
@export var max_fall: float = {v['max_fall']}

@export_group("Jump Feel Tricks")
@export var var_jump_time: float = {v['var_jump_time']}      # 0 = off
@export var fall_gravity: float = {v['fall_factor']}        # 1 = off
@export var apex_speed: float = {v['apex_speed']}          # 0 = off
@export var coyote_time: float = {v['coyote_time']}        # 0 = off
@export var jump_buffer: float = {v['jump_buffer']}        # 0 = off
@export var corner_px: int = {v['corner_px']}              # 0 = off
@export var ledge_px: int = {v['ledge_px']}                # 0 = off
@export var wall_reach_px: float = {v['wall_reach_px']}    # 0 = touching only
@export var wall_kick: float = {v['wall_kick']}
@export var wall_kick_time: float = {v['wall_kick_time']}  # 0 = off
@export var squash_enabled: bool = true                    # false = off
@export var land_squash_ref_speed: float = {v['land_squash_ref_speed']}
@export var squash_ease_rate: float = {v['squash_ease_rate']}
"""


def format_csharp(data: dict[str, Any]) -> str:
    v = data["values"]
    m = data["meta"]
    return f"""// Scaled for {m['tile_size']} units/tile ({m['scale_factor']}x Celeste scale) @ {m['physics_tps']} tps
[Header("Baseline Movement")]
public float runSpeed = {v['run_speed']}f;
public float jumpSpeed = {v['jump_speed']}f;
public float gravity = {v['gravity']}f;
public float maxFall = {v['max_fall']}f;

[Header("Jump Feel Tricks")]
public float varJumpTime = {v['var_jump_time']}f;          // 0 = off
public float fallFactor = {v['fall_factor']}f;            // 1 = off
public float apexSpeed = {v['apex_speed']}f;              // 0 = off
public float coyoteTime = {v['coyote_time']}f;            // 0 = off
public float jumpBuffer = {v['jump_buffer']}f;            // 0 = off
public int cornerPx = {v['corner_px']};                   // 0 = off
public int ledgePx = {v['ledge_px']};                     // 0 = off
public float wallReachPx = {v['wall_reach_px']}f;         // 0 = touching only
public float wallKick = {v['wall_kick']}f;
public float wallKickTime = {v['wall_kick_time']}f;       // 0 = off
public bool squashEnabled = true;                         // false = off
public float landSquashRefSpeed = {v['land_squash_ref_speed']}f;
public float squashEaseRate = {v['squash_ease_rate']}f;
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Scale Celeste jump feel parameters to any tile size.")
    parser.add_argument("--tile-size", type=float, default=8.0, help="Tile size in pixels or units (default: 8).")
    parser.add_argument("--tps", type=int, default=60, help="Fixed physics ticks per second (default: 60).")
    parser.add_argument("--run-speed", type=float, default=None, help="Keep project's existing run speed.")
    parser.add_argument(
        "--format",
        choices=("markdown", "json", "gdscript", "csharp"),
        default="markdown",
        help="Output format (default: markdown).",
    )
    args = parser.parse_args()
    data = compute_params(args.tile_size, args.tps, args.run_speed)

    if args.format == "json":
        print(json.dumps(data, indent=2))
    elif args.format == "gdscript":
        print(format_gdscript(data))
    elif args.format == "csharp":
        print(format_csharp(data))
    else:
        print(format_markdown(data))


if __name__ == "__main__":
    main()
