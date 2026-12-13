#!/usr/bin/env python3
"""Scaffold drop-in i-Frames scripts into a Godot 4 or Unity project.

Examples:
    python3 tools/scaffold_iframes.py --engine godot --target ./my_godot_game --look FLASH_RED
    python3 tools/scaffold_iframes.py --engine unity --target ./my_unity_game/Assets/Scripts/IFrames --look Blink --hit-stop 0
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]

GODOT_LOOKS = {
    "NONE", "BLINK", "FLASH_RED", "FLASH_WHITE", "DARK", "SEE_THROUGH",
    "FADE", "JITTER", "RAINBOW", "OUTLINE", "BUBBLE", "SPARKLES", "ECHO", "SQUASH",
}
UNITY_LOOKS = {
    "None", "Blink", "FlashRed", "FlashWhite", "Dark", "SeeThrough",
    "Fade", "Jitter", "Rainbow", "Outline", "Bubble", "Sparkles", "Echo", "Squash",
}


def install_godot(target: Path, look: str, duration: int, hit_stop: int, res_prefix: str) -> None:
    norm_look = look.upper()
    if norm_look not in GODOT_LOOKS:
        raise ValueError(f"Unknown Godot look '{look}'. Valid: {sorted(GODOT_LOOKS)}")
    src_dir = ROOT / "scripts" / "godot"
    target.mkdir(parents=True, exist_ok=True)

    for fname in ("iframes.gdshader", "iframes_extras.gd"):
        shutil.copy2(src_dir / fname, target / fname)

    gd = (src_dir / "iframes.gd").read_text(encoding="utf-8")
    prefix = res_prefix.rstrip("/")
    gd = gd.replace('preload("res://iframes.gdshader")', f'preload("{prefix}/iframes.gdshader")')
    gd = gd.replace('preload("res://iframes_extras.gd")', f'preload("{prefix}/iframes_extras.gd")')
    gd = re.sub(r"@export var look := Look\.\w+", f"@export var look := Look.{norm_look}", gd)
    gd = re.sub(r"@export var duration_ticks := \d+", f"@export var duration_ticks := {duration}", gd)
    gd = re.sub(r"@export var hit_stop_ticks := \d+", f"@export var hit_stop_ticks := {hit_stop}", gd)
    (target / "iframes.gd").write_text(gd, encoding="utf-8")


def install_unity(target: Path, look: str, duration: int, hit_stop: int) -> None:
    lookup = {k.lower(): k for k in UNITY_LOOKS}
    norm_look = lookup.get(look.replace("_", "").lower())
    if not norm_look:
        raise ValueError(f"Unknown Unity look '{look}'. Valid: {sorted(UNITY_LOOKS)}")
    src_dir = ROOT / "scripts" / "unity"
    target.mkdir(parents=True, exist_ok=True)

    for fname in ("IFramesExtras.cs", "IFrames.shader"):
        shutil.copy2(src_dir / fname, target / fname)

    cs = (src_dir / "IFrames.cs").read_text(encoding="utf-8")
    cs = re.sub(r"public Look look = Look\.\w+;", f"public Look look = Look.{norm_look};", cs)
    cs = re.sub(r"public int durationTicks = \d+;", f"public int durationTicks = {duration};", cs)
    cs = re.sub(r"public int hitStopTicks = \d+;", f"public int hitStopTicks = {hit_stop};", cs)
    (target / "IFrames.cs").write_text(cs, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Install 2D i-Frames scripts into a Godot or Unity project.")
    parser.add_argument("--engine", required=True, choices=("godot", "unity"))
    parser.add_argument("--target", required=True, help="Destination directory inside your game project.")
    parser.add_argument("--look", default="BLINK", help="Default look enum name (default: BLINK / Blink).")
    parser.add_argument("--duration", type=int, default=90, help="Default duration_ticks (default: 90).")
    parser.add_argument("--hit-stop", type=int, default=4, help="Default hit_stop_ticks (default: 4).")
    parser.add_argument("--res-prefix", default="res:/", help="Godot res:// folder prefix (e.g. res://scripts/iframes).")
    args = parser.parse_args()

    target = Path(args.target)
    if args.engine == "godot":
        install_godot(target, args.look, args.duration, args.hit_stop, args.res_prefix)
    else:
        install_unity(target, args.look, args.duration, args.hit_stop)

    print(f"Installed {args.engine} i-Frames component into {target.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
