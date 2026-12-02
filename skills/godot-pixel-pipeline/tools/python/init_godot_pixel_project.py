#!/usr/bin/env python3
"""
init_godot_pixel_project.py — Scaffold a Godot 4.x pixel-art folder structure & project.godot settings.

Usage:
  python3 init_godot_pixel_project.py ./my_game --mode 2d --ppu 32 --base-res 640x360
  python3 init_godot_pixel_project.py ./my_fps --mode fps --ppu 32 --base-res 1920x1080
"""
import argparse
from pathlib import Path

DIRS = [
    "assets/raw",
    "assets/sprites",
    "assets/tilesets",
    "assets/models",
    "assets/materials",
    "assets/shaders",
    "scenes",
    "scripts",
]


def build_project_godot(name: str, mode: str, width: int, height: int) -> str:
    stretch_mode = "viewport" if mode in ("3d", "fps") else "canvas_items"
    lines = [
        'config_version=5',
        '',
        '[application]',
        f'config/name="{name}"',
        '',
        '[display]',
        f'window/size/viewport_width={width}',
        f'window/size/viewport_height={height}',
        f'window/stretch/mode="{stretch_mode}"',
        'window/stretch/aspect="keep"',
        'window/stretch/scale_mode="integer"',
        '',
        '[rendering]',
        'textures/canvas_textures/default_texture_filter=0',
        'textures/canvas_textures/default_texture_repeat=0',
        '2d/snap/snap_2d_transforms_to_pixel=true',
        'anti_aliasing/quality/msaa_3d=0',
        'anti_aliasing/quality/screen_space_aa=0',
        '',
    ]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="Scaffold a Godot 4.x pixel-art project")
    ap.add_argument("project_dir", type=Path, help="Target project directory")
    ap.add_argument("--name", default="PixelGame", help="Project name")
    ap.add_argument("--mode", choices=["2d", "3d", "fps", "topdown"], default="2d", help="Game architecture mode")
    ap.add_argument("--ppu", type=int, default=32, help="Pixels Per Unit (e.g. 16, 32, 48)")
    ap.add_argument("--base-res", default="640x360", help="Base viewport WxH, e.g. 640x360")
    ap.add_argument("--force", action="store_true", help="Overwrite existing project.godot")
    args = ap.parse_args()

    try:
        w_str, h_str = args.base_res.lower().split("x")
        width, height = int(w_str), int(h_str)
    except ValueError:
        raise SystemExit("--base-res must be formatted as WxH, e.g. 640x360")

    for rel in DIRS:
        (args.project_dir / rel).mkdir(parents=True, exist_ok=True)

    gdignore = args.project_dir / "assets/raw/.gdignore"
    gdignore.touch(exist_ok=True)

    proj_file = args.project_dir / "project.godot"
    if not proj_file.exists() or args.force:
        proj_file.write_text(build_project_godot(args.name, args.mode, width, height), encoding="utf-8")
        print(f"[ok] Wrote {proj_file}")
    else:
        print(f"[skip] {proj_file} already exists (use --force to overwrite)")

    pixel_size = 1.0 / args.ppu
    defaults_md = args.project_dir / "import_defaults.md"
    defaults_md.write_text(
        f"# Pixel-Art Project Defaults\n\n"
        f"- Mode: `{args.mode}`\n"
        f"- PPU: `{args.ppu}` (`pixel_size = {pixel_size:.6f}`)\n"
        f"- Base Resolution: `{width}x{height}`\n"
        f"- Texture Import: `Compress=Lossless`, `Mipmaps=Off`, `Detect 3D=Off`, `Fix Alpha Border=On`\n",
        encoding="utf-8",
    )
    print(f"[ok] Created folder structure + {gdignore} + {defaults_md}")


if __name__ == "__main__":
    main()
