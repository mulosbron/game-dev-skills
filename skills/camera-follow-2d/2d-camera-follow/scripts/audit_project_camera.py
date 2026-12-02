#!/usr/bin/env python3
"""Audit a 2D game project directory to detect engine, cameras, physics steps, view size, and shake."""

import argparse
import json
import re
from pathlib import Path

IGNORED_DIRS = {".git", "node_modules", "Library", "Temp", "Obj", "Build", ".godot", "__pycache__", ".venv"}


def scan_project(root: Path) -> dict:
    report = {
        "project_path": str(root.resolve()),
        "detected_engine": "unknown",
        "viewport_hints": [],
        "camera_files": [],
        "physics_step_hooks": [],
        "shake_references": [],
        "aim_or_mouse_references": [],
        "poi_or_room_references": [],
    }

    if (root / "project.godot").exists():
        report["detected_engine"] = "Godot"
        txt = (root / "project.godot").read_text(encoding="utf-8", errors="ignore")
        for key in ("viewport_width", "viewport_height", "physics_ticks_per_second"):
            m = re.search(rf"{key}\s*=\s*(\d+)", txt)
            if m:
                report["viewport_hints"].append(f"project.godot: {key}={m.group(1)}")
    elif (root / "ProjectSettings" / "ProjectVersion.txt").exists() or (root / "Assets").is_dir():
        report["detected_engine"] = "Unity"
    elif (root / "package.json").exists():
        pkg = (root / "package.json").read_text(encoding="utf-8", errors="ignore")
        if "phaser" in pkg.lower():
            report["detected_engine"] = "Phaser (JS/TS)"
        elif "pixi" in pkg.lower():
            report["detected_engine"] = "PixiJS (JS/TS)"
        else:
            report["detected_engine"] = "Web/JS/TS Custom"

    code_exts = {".gd", ".tscn", ".cs", ".ts", ".js", ".py", ".cpp", ".h", ".lua"}
    for path in root.rglob("*"):
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in code_exts:
            continue

        rel = str(path.relative_to(root))
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        if re.search(r"Camera2D|CinemachineCamera|CinemachineVirtualCamera|PositionComposer|camera_tick", text):
            report["camera_files"].append(rel)
        if re.search(r"func _physics_process|void FixedUpdate|fixed_update", text):
            report["physics_step_hooks"].append(rel)
        if re.search(r"screen_?shake|camera_?shake|shake_offset|trauma", text, re.IGNORECASE):
            report["shake_references"].append(rel)
        if re.search(r"get_global_mouse_position|ScreenToWorldPoint|Mouse\.current|aim_point", text):
            report["aim_or_mouse_references"].append(rel)
        if re.search(r"camera_poi|CameraPoi|room_size|RoomFocus", text):
            report["poi_or_room_references"].append(rel)

    for k in ("camera_files", "physics_step_hooks", "shake_references", "aim_or_mouse_references", "poi_or_room_references"):
        report[k] = sorted(set(report[k]))[:25]

    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect a 2D game project before adding a follow camera.")
    parser.add_argument("project_dir", type=Path, help="Path to the game project directory")
    parser.add_argument("--json", action="store_true", help="Output raw JSON")
    args = parser.parse_args()

    if not args.project_dir.exists():
        raise SystemExit(f"Directory not found: {args.project_dir}")

    report = scan_project(args.project_dir)
    if args.json:
        print(json.dumps(report, indent=2))
        return

    print(f"# 2D Camera Project Audit: {report['detected_engine']}")
    print(f"- Path: `{report['project_path']}`")
    if report["viewport_hints"]:
        print(f"- Viewport/Tick Hints: {', '.join(report['viewport_hints'])}")
    print(f"- Camera Files ({len(report['camera_files'])}): {', '.join(report['camera_files']) or 'None found'}")
    print(f"- Physics Step Hooks ({len(report['physics_step_hooks'])}): {', '.join(report['physics_step_hooks']) or 'None found'}")
    print(f"- Screen Shake Refs ({len(report['shake_references'])}): {', '.join(report['shake_references']) or 'None found'}")
    print(f"- Aim/Mouse Refs ({len(report['aim_or_mouse_references'])}): {', '.join(report['aim_or_mouse_references']) or 'None found'}")
    print(f"- POI/Room Refs ({len(report['poi_or_room_references'])}): {', '.join(report['poi_or_room_references']) or 'None found'}")


if __name__ == "__main__":
    main()
