#!/usr/bin/env python3
"""Compute whole-number integer scaling and black-bar margins for pixel art games."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Tuple


def integer_scale(window_w: int, window_h: int, base_w: int, base_h: int) -> Tuple[int, int, int]:
    """Return (scale, bar_x, bar_y) for the largest whole-number scale that fits the window.

    scale is never below 1. bar_x is the left/right black bar width in screen pixels;
    bar_y is the top/bottom black bar height in screen pixels.
    """
    if base_w <= 0 or base_h <= 0:
        raise ValueError("base_w and base_h must be positive integers")
    if window_w <= 0 or window_h <= 0:
        raise ValueError("window_w and window_h must be positive integers")
    scale = max(1, min(window_w // base_w, window_h // base_h))
    bar_x = (window_w - base_w * scale) // 2
    bar_y = (window_h - base_h * scale) // 2
    return scale, bar_x, bar_y


def parse_dims(value: str) -> Tuple[int, int]:
    cleaned = value.lower().replace("*", "x")
    parts = cleaned.split("x")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError(f"Expected WxH format (e.g. 384x216), got: {value!r}")
    try:
        w, h = int(parts[0].strip()), int(parts[1].strip())
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Dimensions must be integers: {value!r}") from exc
    if w <= 0 or h <= 0:
        raise argparse.ArgumentTypeError(f"Dimensions must be > 0: {value!r}")
    return w, h


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Calculate integer scale factor and black-bar margins for a pixel art game."
    )
    parser.add_argument("--base", type=parse_dims, default=(384, 216), help="Base resolution WxH (default: 384x216)")
    parser.add_argument("--window", type=parse_dims, required=True, help="Target window/display WxH (e.g. 1920x1080)")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args(argv)

    base_w, base_h = args.base
    win_w, win_h = args.window
    scale, bar_x, bar_y = integer_scale(win_w, win_h, base_w, base_h)
    scaled_w, scaled_h = base_w * scale, base_h * scale
    exact_fit = (bar_x == 0 and bar_y == 0 and scaled_w == win_w and scaled_h == win_h)

    result = {
        "base": [base_w, base_h],
        "window": [win_w, win_h],
        "scale": scale,
        "scaled_size": [scaled_w, scaled_h],
        "bar_x": bar_x,
        "bar_y": bar_y,
        "exact_fit": exact_fit,
        "clips_window": scaled_w > win_w or scaled_h > win_h,
    }

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        status = "EXACT FIT" if exact_fit else ("CLIPS (window smaller than base)" if result["clips_window"] else "LETTERBOX/PILLARBOX")
        print(f"Base:   {base_w}x{base_h}")
        print(f"Window: {win_w}x{win_h}")
        print(f"Scale:  {scale}x -> {scaled_w}x{scaled_h}")
        print(f"Bars:   left/right={bar_x}px, top/bottom={bar_y}px ({status})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
