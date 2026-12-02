#!/usr/bin/env python3
"""Audits a character sprite sheet PNG to ensure every frame has at least a 1 px transparent border.
Required for 1 px 4-neighbor outline shaders so frame edges do not sample neighboring frames."""

import argparse
import sys
from PIL import Image


def check_sheet(image_path: str, frame_w: int, frame_h: int, alpha_threshold: int = 128) -> dict:
    img = Image.open(image_path).convert("RGBA")
    w, h = img.size
    if w % frame_w != 0 or h % frame_h != 0:
        raise ValueError(f"Image size {w}x{h} is not evenly divisible by frame size {frame_w}x{frame_h}.")

    cols = w // frame_w
    rows = h // frame_h
    pixels = img.load()
    violations = []

    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * frame_w, r * frame_h
            bad_edges = set()
            for x in range(x0, x0 + frame_w):
                if pixels[x, y0][3] >= alpha_threshold:
                    bad_edges.add("top")
                if pixels[x, y0 + frame_h - 1][3] >= alpha_threshold:
                    bad_edges.add("bottom")
            for y in range(y0, y0 + frame_h):
                if pixels[x0, y][3] >= alpha_threshold:
                    bad_edges.add("left")
                if pixels[x0 + frame_w - 1, y][3] >= alpha_threshold:
                    bad_edges.add("right")
            if bad_edges:
                violations.append({"row": r, "col": c, "touching_edges": sorted(bad_edges)})

    return {
        "image": image_path,
        "frames_checked": rows * cols,
        "ok": len(violations) == 0,
        "violations": violations,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Check sprite sheet frames for 1 px transparent borders.")
    parser.add_argument("image", help="Path to sprite sheet PNG")
    parser.add_argument("--frame-w", type=int, required=True, help="Frame width in pixels")
    parser.add_argument("--frame-h", type=int, required=True, help="Frame height in pixels")
    parser.add_argument("--alpha-threshold", type=int, default=128)
    args = parser.parse_args()

    result = check_sheet(args.image, args.frame_w, args.frame_h, args.alpha_threshold)
    if result["ok"]:
        print(f"PASS: All {result['frames_checked']} frames have a >= 1 px transparent border.")
        sys.exit(0)
    else:
        print(f"FAIL: {len(result['violations'])}/{result['frames_checked']} frames touch frame edges:")
        for v in result["violations"]:
            print(f"  - Frame (row={v['row']}, col={v['col']}) touches: {', '.join(v['touching_edges'])}")
        sys.exit(1)


if __name__ == "__main__":
    main()
