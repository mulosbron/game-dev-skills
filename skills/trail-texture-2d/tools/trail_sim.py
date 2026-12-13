#!/usr/bin/env python3
"""Reference 8-bit CPU simulator verifying snow dent and fade lifetimes."""
import numpy as np

def verify_lifetimes(fade_levels: int = 3):
    val = 255
    deep_last = -1
    shallow_last = -1
    black_first = -1

    for frame in range(0, 200):
        if val > 166 - 0.5:
            deep_last = frame
        if val > 90 - 0.5:
            shallow_last = frame
        if val == 0 and black_first == -1:
            black_first = frame
            break
        val = max(0, val - fade_levels)

    print(f"Fade = {fade_levels}/255 per frame:")
    print(f"  Deep dent (>165.5):    frames 0..{deep_last} (expected 29 at fade=3)")
    print(f"  Shallow dent (>89.5):  frames 0..{shallow_last} (expected 55 at fade=3)")
    print(f"  Full black (==0):      frame {black_first} (expected 85 at fade=3)")

if __name__ == "__main__":
    verify_lifetimes(3)
