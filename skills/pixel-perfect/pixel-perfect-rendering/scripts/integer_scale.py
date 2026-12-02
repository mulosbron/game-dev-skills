"""Integer scaling for pixel-perfect rendering.

The biggest whole-number scale that fits the window, and the black bars left over
(left/right, top/bottom).
"""

import math


def integer_scale(window_w, window_h, base_w, base_h):
    """Return (scale, bar_x, bar_y). scale is never below 1; bars are 0 when the
    base resolution at that scale is larger than the window (overflow is cropped)."""
    scale = max(1, min(window_w // base_w, window_h // base_h))
    # Clamp to 0: when the window is smaller than the base at scale 1,
    # the overflow is cropped rather than drawn as negative bars.
    bar_x = max(0, (window_w - base_w * scale) // 2)
    bar_y = max(0, (window_h - base_h * scale) // 2)
    return scale, bar_x, bar_y


if __name__ == "__main__":
    cases = [
        (1920, 1080, 384, 216, (5, 0, 0)),
        (2560, 1440, 384, 216, (6, 128, 72)),
        (1366, 768, 384, 216, (3, 107, 60)),
        (300, 200, 384, 216, (1, 0, 0)),
        (3840, 2160, 320, 180, (12, 0, 0)),
        (1920, 1080, 320, 180, (6, 0, 0)),
        (2560, 1440, 320, 180, (8, 0, 0)),
    ]
    for w, h, bw, bh, expected in cases:
        got = integer_scale(w, h, bw, bh)
        status = "OK" if got == expected else f"FAIL (expected {expected})"
        print(f"integer_scale({w}, {h}, {bw}, {bh}) = {got}  {status}")
