"""Measure the pixel size of an image: how many image pixels one art pixel covers.

1 for native art, 2 for art scaled up 2x with nearest sampling, 1 for it scaled 1.5x.
It is the largest size that every run of equal pixels, across and down, is a multiple
of. AI-generated "pixel art" usually has no clean grid and returns 1 even when the
pixels look big - flag those files, do not resize them blindly.

Usage: python pixel_size.py image.png [image2.png ...]
"""

import math
import sys
from itertools import groupby

from PIL import Image


def pixel_size(image_path):
    """Return how many image pixels wide one art pixel is (1 = native art)."""
    image = Image.open(image_path).convert("RGBA")
    size = 0
    # Lengths of equal-colour runs along rows, then along columns (rows of the transpose).
    for view in (image, image.transpose(Image.Transpose.TRANSPOSE)):
        width, height = view.size
        data = view.tobytes()
        for y in range(height):
            row = (data[i:i + 4] for i in range(y * width * 4, (y + 1) * width * 4, 4))
            size = math.gcd(size, *(sum(1 for _ in run) for _, run in groupby(row)))
            if size == 1:
                return 1
    return size


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python pixel_size.py image.png [image2.png ...]")
        sys.exit(1)
    for path in sys.argv[1:]:
        print(f"{path}: pixel size {pixel_size(path)}")
