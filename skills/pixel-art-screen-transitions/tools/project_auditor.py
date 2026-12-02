#!/usr/bin/env python3
"""Pre-Integration Project Auditor for Pixel Art Screen Transitions.
Scans a Godot 4 or Unity project directory before writing code:
  - Detects engine & scaling / stretch mode -> recommends pixel_size
  - Finds existing scene-change call sites
  - Checks for existing Transition autoloads and player group/tag usage
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path


def audit_godot(root: Path) -> dict:
    proj_file = root / "project.godot"
    text = proj_file.read_text(encoding="utf-8", errors="ignore")

    stretch_match = re.search(r'window/stretch/mode="([^"]+)"', text)
    stretch_mode = stretch_match.group(1) if stretch_match else "disabled (default)"
    recommended_pixel_size = (
        "1.0 (viewport stretch renders at game resolution)"
        if stretch_mode == "viewport"
        else "window_scale (compute integer scale; do NOT derive from get_viewport().size)"
    )

    has_transition_autoload = bool(re.search(r'(?m)^Transition=', text))

    scene_calls = []
    player_group_refs = []
    for gd in root.rglob("*.gd"):
        if ".godot" in gd.parts:
            continue
        lines = gd.read_text(encoding="utf-8", errors="ignore").splitlines()
        for lineno, line in enumerate(lines, 1):
            if "change_scene_to_file" in line or "change_scene_to_packed" in line:
                scene_calls.append({"file": str(gd.relative_to(root)), "line": lineno, "code": line.strip()})
            if 'add_to_group("player")' in line or 'add_to_group(&"player")' in line:
                player_group_refs.append({"file": str(gd.relative_to(root)), "line": lineno})

    return {
        "engine": "Godot",
        "stretch_mode": stretch_mode,
        "recommended_pixel_size": recommended_pixel_size,
        "has_transition_autoload": has_transition_autoload,
        "scene_change_call_sites": scene_calls,
        "player_group_script_refs": player_group_refs,
    }


def audit_unity(root: Path) -> dict:
    scene_calls = []
    for cs in root.rglob("*.cs"):
        if any(p in ("Library", "Temp", "Obj") for p in cs.parts):
            continue
        lines = cs.read_text(encoding="utf-8", errors="ignore").splitlines()
        for lineno, line in enumerate(lines, 1):
            if "SceneManager.LoadScene" in line:
                scene_calls.append({"file": str(cs.relative_to(root)), "line": lineno, "code": line.strip()})

    return {
        "engine": "Unity",
        "recommended_pixel_size": "Screen.height / logical_game_height (or PixelPerfectCamera pixelRatio)",
        "scene_change_call_sites": scene_calls,
        "notes": "Verify SV_POSITION Y orientation (_FlipY) and set Time.timeScale = 0 during the 84-tick transition.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a Godot or Unity project before adding pixel-art transitions.")
    parser.add_argument("project_dir", type=Path, help="Path to game project root")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    root = args.project_dir.resolve()
    if (root / "project.godot").exists():
        report = audit_godot(root)
    elif (root / "ProjectSettings").is_dir() or (root / "Assets").is_dir():
        report = audit_unity(root)
    else:
        report = {
            "engine": "Unknown / Custom",
            "project_dir": str(root),
            "guidance": "Use a full-screen quad over HUD, game pixels g = floor(screen_pixel / pixel_size), and the 84-tick (60 Hz) pause/swap loop.",
        }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Engine: {report['engine']}")
        for k, v in report.items():
            if k == "engine":
                continue
            if isinstance(v, list):
                print(f"{k} ({len(v)}):")
                for item in v[:20]:
                    print(f"  - {item}")
            else:
                print(f"{k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
