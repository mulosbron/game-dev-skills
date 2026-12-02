#!/usr/bin/env python3
"""Bundled scaler script for the platformer-jump-feel skill."""

from __future__ import annotations

import argparse
import json


def main() -> None:
    parser = argparse.ArgumentParser(description="Scale Celeste 8px jump constants to your tile size.")
    parser.add_argument("--tile-size", type=float, required=True, help="Tile size in pixels/units.")
    parser.add_argument("--tps", type=int, default=60, help="Fixed physics ticks per second (default: 60).")
    args = parser.parse_args()

    s = args.tile_size / 8.0
    tps = args.tps
    out = {
        "tile_size": args.tile_size,
        "scale": round(s, 4),
        "tps": tps,
        "jump_speed": round(105.0 * s, 4),
        "gravity": round(900.0 * s, 4),
        "max_fall": round(160.0 * s, 4),
        "fast_fall_max": round(320.0 * s, 4),
        "run_speed_celeste_ref": round(90.0 * s, 4),
        "var_jump_time": 0.2,
        "var_jump_ticks": round(0.2 * tps),
        "fall_factor": 2.0,
        "apex_speed": round(40.0 * s, 4),
        "coyote_time": 0.1,
        "coyote_ticks": round(0.1 * tps),
        "jump_buffer": 0.1,
        "jump_buffer_ticks": round(0.1 * tps),
        "corner_px": max(1, round(4.0 * s)),
        "ledge_px": max(1, round(4.0 * s)),
        "wall_reach_px": round(3.0 * s, 4),
        "wall_kick": round(130.0 * s, 4),
        "wall_kick_time": 0.16,
        "wall_kick_ticks": round(0.16 * tps),
        "land_squash_ref_speed": round(240.0 * s, 4),
        "dust_min_fall": round(80.0 * s, 4),
        "squash_ease_rate": 1.75,
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
