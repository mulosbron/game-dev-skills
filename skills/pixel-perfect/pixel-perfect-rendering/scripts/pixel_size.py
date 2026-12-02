"""Measure the pixel size of an image: how many image pixels one art pixel covers.

1 for native art, 2 for art scaled up 2x with nearest sampling, 1 for it scaled 1.5x.
It is the largest size that every run of equal pixels, across and down, is a multiple
of. AI-generated "pixel art" usually has no clean grid and returns 1 even when the
pixels look big - flag those files, do not resize them blindly.

Usage: python pixel_size.py image.png [image2.png ...]
"""

import math
import sys

from PIL import Image


def pixel_size(image_path):
    """Return how many image pixels wide one art pixel is (1 = native art)."""
    rgba = Image.open(image_path).convert("RGBA")
    w, h = rgba.size
    px = rgba.load()
    size = 0
    for across in (True, False):
        limit_a = h if across else w
        limit_b = w if across else h
        for a in range(limit_a):
            run = 1
            for b in range(1, limit_b + 1):
                here = b < limit_b and (px[b, a] if across else px[a, b])
                before = px[b - 1, a] if across else px[a, b - 1]
                if here == before:
                    run += 1
                else:
                    size = math.gcd(size, run)
                    run = 1
            if size == 1:
                return 1
    return size


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python pixel_size.py image.png [image2.png ...]")
        sys.exit(1)
    for path in sys.argv[1:]:
        print(f"{path}: pixel size {pixel_size(path)}")
