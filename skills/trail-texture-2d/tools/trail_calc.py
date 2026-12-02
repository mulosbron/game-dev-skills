#!/usr/bin/env python3
"""Scale 2D trail render texture parameters to any target FPS and sprite height."""
import argparse
import math

def main():
    p = argparse.ArgumentParser(description="Scale 2D trail texture parameters.")
    p.add_argument("--fps", type=float, default=30.0, help="Game simulation FPS (baseline: 30)")
    p.add_argument("--sprite-height", type=float, default=33.0, help="Player sprite height in px (baseline: 33)")
    args = p.parse_args()

    scale = args.sprite_height / 33.0
    # Keep fade as an integer 8-bit level per frame to avoid rounding drift
    ideal_fade = 3.0 * (30.0 / args.fps)
    fade_int = max(1, round(ideal_fade))
    frames_to_black = math.ceil(255 / fade_int)
    seconds_to_black = frames_to_black / args.fps

    snow_shallow_frames = math.floor((255 - 90) / fade_int)
    snow_deep_frames = math.floor((255 - 166) / fade_int)

    print(f"=== Scaled 2D Trail Parameters (FPS={args.fps:g}, Sprite={args.sprite_height:g}px, Scale={scale:.2f}x) ===")
    print(f"Canvas size (approx):   {round(160 * scale)} x {round(104 * scale)} px")
    print(f"Origin offset X:        -{round(120 * scale)} px behind feet")
    print(f"Fade per frame (8-bit): {fade_int} / 255  (ideal: {ideal_fade:.2f})")
    print(f"Full fade lifetime:     {frames_to_black} frames ({seconds_to_black:.2f} s)")
    print(f"Snow shallow dent:      level 90  -> {snow_shallow_frames} frames ({snow_shallow_frames / args.fps:.2f} s)")
    print(f"Snow deep dent:         level 166 -> {snow_deep_frames} frames ({snow_deep_frames / args.fps:.2f} s)")
    print(f"Body dab:               offset=({1*scale:.1f}, {3*scale:.1f}), sx={4.5*scale:.2f}, sy={4.2*scale:.2f}, peak=0.30 (lvl 76)")
    print(f"Boot dot (near):        offset=({3*scale:.1f}, 0.0), sx={2.7*scale:.2f}, sy={1.8*scale:.2f}, peak=1.30")
    print(f"Boot dot (far):         offset=({3*scale:.1f}, {-1*scale:.1f}), sx={2.7*scale:.2f}, sy={1.8*scale:.2f}, peak=1.30")

if __name__ == "__main__":
    main()
