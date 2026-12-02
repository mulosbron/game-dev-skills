#!/usr/bin/env python3
"""Scales 2D see-through radii from the 20 x 36 px reference character to any character height."""

import argparse
import json

REF_W = 20.0
REF_H = 36.0


def scale_params(char_height: float, char_width: float = None) -> dict:
    factor = char_height / REF_H
    width = char_width if char_width is not None else round(REF_W * factor, 2)
    return {
        "character_size_px": [width, char_height],
        "scale_factor": round(factor, 4),
        "dither": {
            "clear_radius": round(18.0 * factor, 2),
            "soft": round(16.0 * factor, 2),
            "outer_solid_radius": round(34.0 * factor, 2),
            "keep": 0.0,
        },
        "dithered_fade": {
            "clear_radius": round(18.0 * factor, 2),
            "soft": round(16.0 * factor, 2),
            "keep": 0.375,
        },
        "cutout": {
            "hole_radius": round(22.0 * factor, 2),
        },
        "fade": {"fade_to": 0.4},
        "timing_and_cover": {
            "ease_time": 0.2,
            "cover_grid": [3, 4],
            "cover_needed": 0.25,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Scale see-through radii to your character height.")
    parser.add_argument("--height", type=float, required=True, help="Character visible height in pixels")
    parser.add_argument("--width", type=float, default=None, help="Optional character visible width in pixels")
    args = parser.parse_args()
    print(json.dumps(scale_params(args.height, args.width), indent=2))


if __name__ == "__main__":
    main()
