#!/usr/bin/env python3
"""Whole-number window scale and black bars for a pixel-art base resolution.

    python integer_scale.py                 # table for common screens, 384x216 and 320x180
    python integer_scale.py 2560 1440 384 216
"""
import sys

COMMON_WINDOWS = [(1280, 720), (1366, 768), (1920, 1080), (2560, 1440), (3840, 2160)]
COMMON_BASES = [(384, 216), (320, 180)]


def integer_scale(window_w, window_h, base_w, base_h):
    """Return (scale, bar_x, bar_y).

    scale is the largest whole multiple of the base that fits the window (at least 1);
    bars are the empty margins on each side. When even scale 1 overflows, the bars are
    0 and the game is cropped rather than shrunk.
    """
    fits = min(window_w // base_w, window_h // base_h)
    scale = fits if fits >= 1 else 1
    bar_x = (window_w - base_w * scale) // 2
    bar_y = (window_h - base_h * scale) // 2
    return scale, max(bar_x, 0), max(bar_y, 0)


def _table():
    for bw, bh in COMMON_BASES:
        print(f"base {bw}x{bh}")
        for ww, wh in COMMON_WINDOWS:
            s, bx, by = integer_scale(ww, wh, bw, bh)
            fill = "exact" if bx == 0 and by == 0 else f"bars {bx}x{by}"
            print(f"  {ww}x{wh}: {s}x  {fill}")


if __name__ == "__main__":
    if len(sys.argv) == 5:
        print(integer_scale(*(int(v) for v in sys.argv[1:])))
    else:
        _table()
