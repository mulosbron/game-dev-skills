#!/usr/bin/env python3
"""
ppu_texel_calc.py — Calculator for Godot 4 pixel density, Sprite3D pixel_size,
texel density, foot-pivot offsets, and SubViewport stretch_shrink resolutions.

Usage:
  python3 ppu_texel_calc.py --ppu 32 --sprite 64x64 --mesh-m 3.0 --tex-px 96 --window 1920x1080
"""
import argparse


def parse_pair(val: str) -> tuple[int, int]:
    a, b = val.lower().split("x")
    return int(a), int(b)


def main() -> None:
    ap = argparse.ArgumentParser(description="Godot 4 pixel-art math calculator")
    ap.add_argument("--ppu", type=int, default=32, help="Pixels Per Unit (default: 32)")
    ap.add_argument("--sprite", type=str, help="Sprite size WxH in px (e.g. 64x64) for foot-pivot & world size")
    ap.add_argument("--mesh-m", type=float, help="3D mesh surface dimension in meters (e.g. 3.0)")
    ap.add_argument("--tex-px", type=int, help="Texture resolution covering that mesh dimension (e.g. 96)")
    ap.add_argument("--window", type=str, default="1920x1080", help="Target window WxH for stretch_shrink table")
    args = ap.parse_args()

    pixel_size = 1.0 / args.ppu
    print(f"=== PPU = {args.ppu} ===")
    print(f"Sprite3D pixel_size : {pixel_size:.6f} m/px ({pixel_size * 100:.3f} cm/px)")

    if args.sprite:
        sw, sh = parse_pair(args.sprite)
        print(f"\n=== Sprite {sw}x{sh} px ===")
        print(f"3D world size       : {sw * pixel_size:.3f} m x {sh * pixel_size:.3f} m")
        print(f"Foot-pivot settings : Centered = Off, Offset = Vector2({-sw / 2:.1f}, {-sh:.1f})")

    if args.mesh_m and args.tex_px:
        m_per_texel = args.mesh_m / args.tex_px
        effective_ppu = args.tex_px / args.mesh_m
        print(f"\n=== 3D Texel Density ({args.mesh_m} m / {args.tex_px} px) ===")
        print(f"Meters per texel    : {m_per_texel:.6f} m ({m_per_texel * 100:.3f} cm)")
        print(f"Effective PPU       : {effective_ppu:.2f} px/m (target PPU: {args.ppu})")
        if abs(effective_ppu - args.ppu) > 0.01:
            ideal_px = round(args.mesh_m * args.ppu)
            print(f"Tip                 : For exact {args.ppu} PPU on a {args.mesh_m} m surface, use {ideal_px} px texture.")

    ww, wh = parse_pair(args.window)
    print(f"\n=== SubViewportContainer stretch_shrink ({ww}x{wh}) ===")
    for shrink in (2, 3, 4, 6):
        rw, rh = ww // shrink, wh // shrink
        exact = (ww % shrink == 0) and (wh % shrink == 0)
        flag = "exact divisor" if exact else "non-exact"
        print(f"shrink={shrink} -> {rw}x{rh} ({flag}) | psx vertex_snap_res={rh:.1f}")


if __name__ == "__main__":
    main()
