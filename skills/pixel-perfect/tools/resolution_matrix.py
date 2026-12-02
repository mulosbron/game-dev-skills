#!/usr/bin/env python3
"""Compare candidate pixel art base resolutions across common display targets."""

from __future__ import annotations

import argparse
from typing import List, Tuple

from integer_scale import integer_scale, parse_dims

STANDARD_DISPLAYS: List[Tuple[str, int, int]] = [
    ("720p", 1280, 720),
    ("Steam Deck", 1280, 800),
    ("Laptop HD", 1366, 768),
    ("1080p", 1920, 1080),
    ("1440p", 2560, 1440),
    ("4K UHD", 3840, 2160),
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare base resolutions against common 16:9 / handheld screen sizes."
    )
    parser.add_argument(
        "bases",
        nargs="*",
        type=parse_dims,
        default=[(384, 216), (320, 180), (480, 270), (640, 360)],
        help="One or more base resolutions in WxH format (default: 384x216 320x180 480x270 640x360)",
    )
    args = parser.parse_args(argv)

    for bw, bh in args.bases:
        print(f"\n=== Base Resolution: {bw} x {bh} ===")
        print(f"{'Display':<12} {'Window':<11} {'Scale':<6} {'Scaled':<11} {'Bars (X, Y)':<14} {'Fill'}")
        print("-" * 68)
        for label, ww, wh in STANDARD_DISPLAYS:
            scale, bx, by = integer_scale(ww, wh, bw, bh)
            sw, sh = bw * scale, bh * scale
            fill_pct = (sw * sh) / (ww * wh) * 100.0
            status = "100.0% (EXACT)" if bx == 0 and by == 0 and sw == ww and sh == wh else f"{fill_pct:5.1f}%"
            print(f"{label:<12} {ww}x{wh:<6} {scale}x     {sw}x{sh:<6} ({bx:3}, {by:3})      {status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
