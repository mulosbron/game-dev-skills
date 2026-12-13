#!/usr/bin/env python3
"""Generate sprite-size-scaled enemy death parameters in JSON, Godot, or Unity format.

Usage:
    python3 generate_death_config.py --sprite-size 64 --format json
    python3 generate_death_config.py --sprite-size 48 --format godot
    python3 generate_death_config.py --sprite-size 64 --format unity
"""

import argparse
import json
import sys


def build_scaled_config(sprite_size: float) -> dict:
    s = sprite_size / 32.0
    return {
        "sprite_size_px": sprite_size,
        "scale_factor": round(s, 4),
        "kill_hit_stop": {
            "freeze_ticks": 9,
            "white_flash_ticks": 3,
            "pushback_px": round(1.0 * s, 2),
            "slowmo_scale": 0.5,
            "slowmo_duration_s": 0.2,
        },
        "animation": {
            "frame_time_s": 0.075,
            "lie_time_s": 0.92,
            "fade_time_s": 0.26,
        },
        "poof": {
            "blink_time_s": 0.36,
            "blink_period_ticks": 4,
            "smoke_time_s": 0.62,
            "smoke_blobs": 7,
            "smoke_outline_px": max(1, round(1.0 * s)),
            "smoke_rise_px": round(7.0 * s, 2),
        },
        "knockdown": {
            "tip_angles_deg": [15.0, 35.0, 60.0, 90.0],
            "tip_step_s": 0.05,
            "flat_bounce_px": round(1.0 * s, 2),
            "flat_sink_px": round(3.0 * s, 2),
            "blink_start_s": 0.60,
            "gone_s": 1.04,
        },
        "dissolve": {
            "duration_s": 0.38,
            "noise_cell_px": max(1, round(3.0 * s)),
            "threshold_start": -0.12,
            "threshold_end": 1.12,
            "edge_outer_width": 0.035,
            "edge_inner_width": 0.075,
            "ember_stride": 14,
            "ember_speed_min_px_s": round(12.0 * s, 2),
            "ember_speed_max_px_s": round(24.0 * s, 2),
            "ember_life_min_s": 0.30,
            "ember_life_max_s": 0.55,
        },
        "sink": {
            "hop_speed_px_s": round(150.0 * s, 2),
            "gravity_px_s2": round(1400.0 * s, 2),
            "expected_hop_px": round(8.0 * s, 2),
        },
        "ghost": {
            "tint_time_s": 0.06,
            "tint_opacity": 0.6,
            "rise_time_s": 0.42,
            "rise_height_px": round(34.0 * s, 2),
            "rise_exponent": 1.6,
            "fade_exponent": 1.3,
        },
    }


def format_godot(cfg: dict) -> str:
    return "\n".join([
        f"# Scaled for sprite_size = {cfg['sprite_size_px']:g} px (scale = {cfg['scale_factor']}x)",
        f"@export var frame_time: float = {cfg['animation']['frame_time_s']}",
        f"@export var lie_time: float = {cfg['animation']['lie_time_s']}",
        f"@export var fade_time: float = {cfg['animation']['fade_time_s']}",
        f"@export var blink_time: float = {cfg['poof']['blink_time_s']}",
        f"@export var smoke_time: float = {cfg['poof']['smoke_time_s']}",
        f"@export var smoke_rise: float = {cfg['poof']['smoke_rise_px']}",
        f"@export var tip_step: float = {cfg['knockdown']['tip_step_s']}",
        f"@export var flat_bounce: float = {cfg['knockdown']['flat_bounce_px']}",
        f"@export var lie_sink: float = {cfg['knockdown']['flat_sink_px']}",
        f"@export var knock_blink: float = {cfg['knockdown']['blink_start_s']}",
        f"@export var knock_gone: float = {cfg['knockdown']['gone_s']}",
        f"@export var dissolve_time: float = {cfg['dissolve']['duration_s']}",
        f"@export var noise_cell_px: int = {cfg['dissolve']['noise_cell_px']}",
        f"@export var hop_speed: float = {cfg['sink']['hop_speed_px_s']}",
        f"@export var sink_gravity: float = {cfg['sink']['gravity_px_s2']}",
        f"@export var ghost_tint_time: float = {cfg['ghost']['tint_time_s']}",
        f"@export var ghost_rise_time: float = {cfg['ghost']['rise_time_s']}",
        f"@export var ghost_height: float = {cfg['ghost']['rise_height_px']}",
    ])


def format_unity(cfg: dict, ppu: float) -> str:
    return "\n".join([
        f"// Scaled for sprite_size = {cfg['sprite_size_px']:g} px, PPU = {ppu:g}",
        f"[SerializeField] private float frameTime = {cfg['animation']['frame_time_s']}f;",
        f"[SerializeField] private float lieTime = {cfg['animation']['lie_time_s']}f;",
        f"[SerializeField] private float fadeTime = {cfg['animation']['fade_time_s']}f;",
        f"[SerializeField] private float blinkTime = {cfg['poof']['blink_time_s']}f;",
        f"[SerializeField] private float smokeTime = {cfg['poof']['smoke_time_s']}f;",
        f"[SerializeField] private float smokeRiseUnits = {cfg['poof']['smoke_rise_px'] / ppu:.4f}f;",
        f"[SerializeField] private float tipStep = {cfg['knockdown']['tip_step_s']}f;",
        f"[SerializeField] private float flatBounceUnits = {cfg['knockdown']['flat_bounce_px'] / ppu:.4f}f;",
        f"[SerializeField] private float lieSinkUnits = {cfg['knockdown']['flat_sink_px'] / ppu:.4f}f;",
        f"[SerializeField] private float knockBlink = {cfg['knockdown']['blink_start_s']}f;",
        f"[SerializeField] private float knockGone = {cfg['knockdown']['gone_s']}f;",
        f"[SerializeField] private float dissolveTime = {cfg['dissolve']['duration_s']}f;",
        f"[SerializeField] private int noiseCellPx = {cfg['dissolve']['noise_cell_px']};",
        f"[SerializeField] private float hopSpeedUnits = {cfg['sink']['hop_speed_px_s'] / ppu:.4f}f;",
        f"[SerializeField] private float sinkGravityUnits = {cfg['sink']['gravity_px_s2'] / ppu:.4f}f;",
        f"[SerializeField] private float ghostTintTime = {cfg['ghost']['tint_time_s']}f;",
        f"[SerializeField] private float ghostRiseTime = {cfg['ghost']['rise_time_s']}f;",
        f"[SerializeField] private float ghostHeightUnits = {cfg['ghost']['rise_height_px'] / ppu:.4f}f;",
    ])


def main() -> int:
    parser = argparse.ArgumentParser(description="Scale enemy death effect parameters to a sprite height.")
    parser.add_argument("--sprite-size", type=float, default=32.0, help="Enemy sprite height in pixels")
    parser.add_argument("--format", choices=["json", "godot", "unity"], default="json", help="Output format")
    parser.add_argument("--ppu", type=float, default=16.0, help="Pixels per unit (Unity format only)")
    args = parser.parse_args()

    cfg = build_scaled_config(args.sprite_size)
    if args.format == "json":
        print(json.dumps(cfg, indent=2))
    elif args.format == "godot":
        print(format_godot(cfg))
    else:
        print(format_unity(cfg, args.ppu))
    return 0


if __name__ == "__main__":
    sys.exit(main())
