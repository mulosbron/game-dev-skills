#!/usr/bin/env python3
"""
hit_feel_scaler.py: Scale 2D hit feedback parameters from the SpriteCook baseline
(60 Hz, 320x180 viewport, 60 px nominal sprite height) to any target sprite size,
physics tick rate, and attack weight.

Outputs JSON, Godot 4 @export block, or Unity [SerializeField] block.
"""

from __future__ import annotations

import argparse
import json
import math
from typing import Dict, Any


WEIGHT_MULTIPLIERS = {
    "light": {"stop": 0.5, "knock": 0.6, "shake": 0.65, "drops": 0.6},
    "standard": {"stop": 1.0, "knock": 1.0, "shake": 1.0, "drops": 1.0},
    "heavy": {"stop": 1.5, "knock": 1.5, "shake": 1.5, "drops": 1.6},
}


def scale_ticks(base_ticks: int, tick_scale: float, mult: float = 1.0) -> int:
    if base_ticks <= 0:
        return 0
    return max(1, int(round(base_ticks * tick_scale * mult)))


def compute_scaled_config(
    sprite_height: float = 60.0,
    tick_rate: float = 60.0,
    weight: str = "standard",
    pixel_art: bool = True,
) -> Dict[str, Any]:
    px_scale = sprite_height / 60.0
    tick_scale = tick_rate / 60.0
    w = WEIGHT_MULTIPLIERS[weight]

    shake_px = 3.0 * px_scale * w["shake"]
    if pixel_art:
        shake_px = float(max(1, int(round(shake_px))))
    else:
        shake_px = round(shake_px, 2)

    return {
        "meta": {
            "target_sprite_height_px": sprite_height,
            "target_tick_rate_hz": tick_rate,
            "attack_weight": weight,
            "pixel_art": pixel_art,
            "px_scale": round(px_scale, 3),
            "tick_scale": round(tick_scale, 3),
        },
        "stop_ticks": scale_ticks(5, tick_scale, w["stop"]),
        "stop_ticks_kill": scale_ticks(9, tick_scale, 1.0),
        "flash_ticks": scale_ticks(2, tick_scale, 1.0),
        "knock_px": round(12.0 * px_scale * w["knock"], 2),
        "knock_ticks": scale_ticks(8, tick_scale, 1.0),
        "shake_px": shake_px,
        "shake_ticks": scale_ticks(10, tick_scale, 1.0),
        "drops": max(1, int(round(10 * w["drops"]))),
        "drops_kill": 28,
        "particle_speed_min_px_s": round(90.0 * px_scale, 1),
        "particle_speed_max_px_s": round(200.0 * px_scale, 1),
        "particle_damping_min": round(600.0 * px_scale, 1),
        "particle_damping_max": round(700.0 * px_scale, 1),
        "particle_gravity_y": round(150.0 * px_scale, 1),
        "particle_size_min_px": max(1, int(round(2.0 * px_scale))),
        "particle_size_max_px": max(1, int(round(3.0 * px_scale))),
        "particle_lifetime_s": 0.26,
        "spark_ticks": scale_ticks(4, tick_scale, 1.0),
        "spark_rays_px": [max(1, int(round(r * px_scale))) for r in (5, 9, 7, 3)],
        "trail_ticks": scale_ticks(6, tick_scale, 1.0),
        "trail_degrees": 100.0,
        "number_ticks": scale_ticks(46, tick_scale, 1.0),
        "number_rise_px": round(8.0 * px_scale, 2),
        "number_hop_px": round(2.0 * px_scale, 2),
        "number_drift_px_per_tick": round(0.08 * px_scale / tick_scale, 4),
        "kill_slow": 0.3,
        "kill_slow_ticks": scale_ticks(12, tick_scale, 1.0),
    }


def format_godot(cfg: Dict[str, Any]) -> str:
    return "\n".join(
        [
            f"# Scaled for sprite_height={cfg['meta']['target_sprite_height_px']}px, "
            f"tick_rate={cfg['meta']['target_tick_rate_hz']}Hz, weight={cfg['meta']['attack_weight']}",
            f"@export var stop_ticks := {cfg['stop_ticks']}",
            f"@export var stop_ticks_kill := {cfg['stop_ticks_kill']}",
            f"@export var flash_ticks := {cfg['flash_ticks']}",
            f"@export var knock_px := {cfg['knock_px']}",
            f"@export var knock_ticks := {cfg['knock_ticks']}",
            f"@export var shake_px := {cfg['shake_px']}",
            f"@export var shake_ticks := {cfg['shake_ticks']}",
            f"@export var drops := {cfg['drops']}",
            f"@export var drops_kill := {cfg['drops_kill']}",
            f"@export var spark_ticks := {cfg['spark_ticks']}",
            f"@export var trail_ticks := {cfg['trail_ticks']}",
            f"@export var trail_degrees := {cfg['trail_degrees']}",
            f"@export var number_ticks := {cfg['number_ticks']}",
            f"@export var kill_slow := {cfg['kill_slow']}",
            f"@export var kill_slow_ticks := {cfg['kill_slow_ticks']}",
            f"const SPARK_RAYS := {cfg['spark_rays_px']}",
        ]
    )


def format_unity(cfg: Dict[str, Any]) -> str:
    return "\n".join(
        [
            f"// Scaled for sprite_height={cfg['meta']['target_sprite_height_px']}px, "
            f"tick_rate={cfg['meta']['target_tick_rate_hz']}Hz, weight={cfg['meta']['attack_weight']}",
            f"[SerializeField] private int stopTicks = {cfg['stop_ticks']};",
            f"[SerializeField] private int stopTicksKill = {cfg['stop_ticks_kill']};",
            f"[SerializeField] private int flashTicks = {cfg['flash_ticks']};",
            f"[SerializeField] private float knockPx = {cfg['knock_px']}f;",
            f"[SerializeField] private int knockTicks = {cfg['knock_ticks']};",
            f"[SerializeField] private float shakePx = {cfg['shake_px']}f;",
            f"[SerializeField] private int shakeTicks = {cfg['shake_ticks']};",
            f"[SerializeField] private int drops = {cfg['drops']};",
            f"[SerializeField] private int dropsKill = {cfg['drops_kill']};",
            f"[SerializeField] private int sparkTicks = {cfg['spark_ticks']};",
            f"[SerializeField] private int trailTicks = {cfg['trail_ticks']};",
            f"[SerializeField] private int numberTicks = {cfg['number_ticks']};",
            f"[SerializeField] private float killSlow = {cfg['kill_slow']}f;",
            f"[SerializeField] private int killSlowTicks = {cfg['kill_slow_ticks']};",
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Scale 2D hit feedback parameters.")
    parser.add_argument("--sprite-height", type=float, default=60.0, help="Target character sprite height in px (baseline: 60).")
    parser.add_argument("--tick-rate", type=float, default=60.0, help="Fixed physics tick rate in Hz (baseline: 60).")
    parser.add_argument("--weight", choices=["light", "standard", "heavy"], default="standard", help="Attack weight preset.")
    parser.add_argument("--non-pixel-art", action="store_true", help="Allow fractional shake amplitude for HD/vector art.")
    parser.add_argument("--format", choices=["json", "godot", "unity"], default="json", help="Output format.")
    args = parser.parse_args()

    cfg = compute_scaled_config(
        sprite_height=args.sprite_height,
        tick_rate=args.tick_rate,
        weight=args.weight,
        pixel_art=not args.non_pixel_art,
    )

    if args.format == "godot":
        print(format_godot(cfg))
    elif args.format == "unity":
        print(format_unity(cfg))
    else:
        print(json.dumps(cfg, indent=2))


if __name__ == "__main__":
    main()
