#!/usr/bin/env python3
"""
CLI Tool: Scale 2D Boids parameters to any sprite size, viewport, and water surface.
Outputs JSON, Godot GDScript dictionary, or Unity C# struct initializer.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "python"))
from boids_sim import fish_preset, swallows_preset


def compute_scaled(
    preset: str,
    sprite_px: float,
    scene_w: float | None = None,
    scene_h: float | None = None,
    water_y: float | None = None,
) -> dict:
    ref_sprite = 10.0 if preset == "swallows" else 11.0
    scale = sprite_px / ref_sprite
    cfg = (swallows_preset() if preset == "swallows" else fish_preset()).scaled(scale)

    # Optionally re-center swing & walls into custom scene bounds
    if scene_w is not None and scene_h is not None:
        wy = water_y if water_y is not None else round(scene_h * 0.65, 1)
        if preset == "swallows":
            cfg.cx = round(scene_w * 0.53, 2)
            cfg.cy = round(wy * 0.61, 2)
            cfg.wall_y_max = round(wy - 8.0 * scale, 2)
        else:
            cfg.cx = round(scene_w * 0.59, 2)
            cfg.cy = round(wy + (scene_h - wy) * 0.35, 2)
            cfg.wall_x_min = round(scene_w * 0.36, 2)
            cfg.wall_x_max = round(scene_w * 0.83, 2)
            cfg.wall_y_min = round(wy + 11.0 * scale, 2)
            cfg.wall_y_max = round(scene_h - 38.0 * scale, 2)

    data = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in cfg.__dict__.items()}
    data["scale_factor"] = round(scale, 4)
    return data


def format_gdscript(d: dict) -> str:
    lines = [f"# Scaled {d['name']} preset (scale={d['scale_factor']})", "var cfg := {"]
    for k, v in d.items():
        if v is None:
            continue
        if isinstance(v, str):
            lines.append(f'\t"{k}": "{v}",')
        else:
            lines.append(f'\t"{k}": {v},')
    lines.append("}")
    return "\n".join(lines)


def format_csharp(d: dict) -> str:
    return f"""// Scaled {d['name']} preset (scale={d['scale_factor']})
var cfg = new BoidsConfig {{
    presetName = "{d['name']}",
    count = {d['count']},
    radius = {d['radius']}f,
    sepRadius = {d['sep_radius']}f,
    wSep = {d['w_sep']}f,
    wAli = {d['w_ali']}f,
    wCoh = {d['w_coh']}f,
    wGoal = {d['w_goal']}f,
    wWalls = {d['w_walls']}f,
    wFlee = {d['w_flee']}f,
    vMin = {d['vmin']}f,
    vMax = {d['vmax']}f,
    acc = {d['acc']}f,
    slack = {d['slack']}f,
    fleeRadius = {d['flee_radius']}f,
    cx = {d['cx']}f,
    cy = {d['cy']}f,
    ampA = {d['a']}f,
    period = {d['period']}f,
    liftB = {d['b']}f,
    endLiftC = {d['c']}f,
    lagL = {d['lag_l']}f,
    wander = {d['wander']}f,
    margin = {d['margin']}f,
    hasWallXMin = {str(d['wall_x_min'] is not None).lower()},
    wallXMin = {d['wall_x_min'] or 0}f,
    hasWallXMax = {str(d['wall_x_max'] is not None).lower()},
    wallXMax = {d['wall_x_max'] or 0}f,
    hasWallYMin = {str(d['wall_y_min'] is not None).lower()},
    wallYMin = {d['wall_y_min'] or 0}f,
    hasWallYMax = {str(d['wall_y_max'] is not None).lower()},
    wallYMax = {d['wall_y_max'] or 0}f,
    flipVxThreshold = {d['flip_vx']}f,
    minHoldTicks = {d['hold_ticks']}
}};"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Scale 2D Boids parameters to your game's art resolution.")
    parser.add_argument("--preset", choices=["swallows", "fish"], required=True)
    parser.add_argument("--sprite-px", type=float, required=True, help="Target sprite length in art pixels")
    parser.add_argument("--scene-w", type=float, default=None, help="Optional scene width in art pixels")
    parser.add_argument("--scene-h", type=float, default=None, help="Optional scene height in art pixels")
    parser.add_argument("--water-y", type=float, default=None, help="Optional water surface Y coordinate (y-down)")
    parser.add_argument("--format", choices=["json", "gdscript", "csharp"], default="json")
    args = parser.parse_args()

    result = compute_scaled(args.preset, args.sprite_px, args.scene_w, args.scene_h, args.water_y)
    if args.format == "json":
        print(json.dumps(result, indent=2))
    elif args.format == "gdscript":
        print(format_gdscript(result))
    else:
        print(format_csharp(result))


if __name__ == "__main__":
    main()
