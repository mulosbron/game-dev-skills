#!/usr/bin/env python3
"""Reference Python implementation of the 2D see-through math (depth check,
3x4 cover grid, linear easing, Bayer 4x4 pixel-drop, outline edge check)
plus optional PNG visual preview generator."""

import argparse
import math
from typing import Callable, List, Tuple

BAYER_4X4 = [
     0,  8,  2, 10,
    12,  4, 14,  6,
     3, 11,  1,  9,
    15,  7, 13,  5,
]


def move_toward(current: float, target: float, max_delta: float) -> float:
    if abs(target - current) <= max_delta:
        return target
    return current + math.copysign(max_delta, target - current)


def step_amount(amount: float, behind: bool, dt: float, ease_time: float = 0.2) -> float:
    goal = 1.0 if behind else 0.0
    if ease_time <= 0.0:
        return goal
    return move_toward(amount, goal, dt / ease_time)


def cover_grid_points(
    feet: Tuple[float, float],
    char_size: Tuple[float, float] = (20.0, 36.0),
    grid: Tuple[int, int] = (3, 4),
) -> List[Tuple[float, float]]:
    fx, fy = feet
    cw, ch = char_size
    gx, gy = grid
    pts = []
    for ix in range(gx):
        for iy in range(gy):
            px = fx + ((ix + 0.5) / gx - 0.5) * cw
            py = fy + ((iy + 0.5) / gy - 1.0) * ch
            pts.append((px, py))
    return pts


def is_behind(
    feet: Tuple[float, float],
    object_base_y: float,
    is_pixel_opaque_fn: Callable[[float, float], bool],
    char_size: Tuple[float, float] = (20.0, 36.0),
    grid: Tuple[int, int] = (3, 4),
    cover_needed: float = 0.25,
) -> bool:
    if feet[1] >= object_base_y:
        return False
    pts = cover_grid_points(feet, char_size, grid)
    hidden = sum(1 for (px, py) in pts if is_pixel_opaque_fn(px, py))
    return hidden >= 1 and hidden >= cover_needed * (grid[0] * grid[1])


def should_drop_pixel(
    world_x: float,
    world_y: float,
    target_x: float,
    target_y: float,
    amount: float,
    clear_radius: float = 18.0,
    soft: float = 16.0,
    keep: float = 0.0,
    art_scale: float = 1.0,
) -> bool:
    reach = (clear_radius + soft) * amount
    if reach <= 0.0:
        return False
    scale = max(art_scale, 1e-6)
    cx = math.floor(world_x / scale)
    cy = math.floor(world_y / scale)
    tx = target_x / scale
    ty = target_y / scale
    d = math.hypot((cx + 0.5) - tx, (cy + 0.5) - ty)
    if soft > 0.0:
        solid = max(0.0, min(1.0, (d - reach) / soft + 1.0))
    else:
        solid = 1.0 if d >= reach else 0.0
    solid = max(solid, keep)
    bayer_val = BAYER_4X4[(cy % 4) * 4 + (cx % 4)]
    return solid <= (bayer_val + 0.5) / 16.0


def render_preview_png(
    output_path: str,
    mode: str = "dithered_fade",
    size: int = 128,
    clear_radius: float = 18.0,
    soft: float = 16.0,
    keep: float = 0.375,
    hole_radius: float = 22.0,
    amount: float = 1.0,
) -> None:
    from PIL import Image

    img = Image.new("RGBA", (size, size), (45, 75, 45, 255))  # ground
    cx, cy = size / 2.0, size / 2.0
    for y in range(size):
        for x in range(size):
            # Simple tree canopy circle
            in_canopy = math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= size * 0.42
            if not in_canopy:
                continue
            if mode == "fade":
                # Blend canopy (30, 110, 50) at 40% over ground (45, 75, 45)
                a = 1.0 - (1.0 - 0.4) * amount
                r = int(round(30 * a + 45 * (1 - a)))
                g = int(round(110 * a + 75 * (1 - a)))
                b = int(round(50 * a + 45 * (1 - a)))
                img.putpixel((x, y), (r, g, b, 255))
            else:
                rad = hole_radius if mode == "cutout" else clear_radius
                sft = 0.0 if mode == "cutout" else soft
                kp = keep if mode == "dithered_fade" else 0.0
                if not should_drop_pixel(x, y, cx, cy, amount, rad, sft, kp):
                    img.putpixel((x, y), (30, 110, 50, 255))
    img.save(output_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate 2D see-through Bayer 4x4 dither/cutout/fade.")
    parser.add_argument("--mode", choices=["fade", "dither", "dithered_fade", "cutout"], default="dithered_fade")
    parser.add_argument("--out", required=True, help="Output PNG path")
    parser.add_argument("--size", type=int, default=128)
    parser.add_argument("--amount", type=float, default=1.0)
    args = parser.parse_args()
    render_preview_png(args.out, mode=args.mode, size=args.size, amount=args.amount)
    print(f"Saved preview to {args.out}")


if __name__ == "__main__":
    main()
