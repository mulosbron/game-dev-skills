#!/usr/bin/env python3
"""Scan a 2D platformer repository to detect engine, player controller, tile size, and existing jump tricks.

Usage:
    python3 project_inspector.py /path/to/game/project
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


ENGINE_MARKERS = {
    "godot": ["project.godot"],
    "unity": ["ProjectSettings/ProjectVersion.txt", "Assets"],
    "gamemaker": ["*.yyp"],
    "phaser": ["package.json"],
    "love2d": ["conf.lua", "main.lua"],
    "pygame": ["requirements.txt", "pyproject.toml"],
}

CODE_EXTS = {".gd", ".cs", ".py", ".js", ".ts", ".lua", ".gml", ".hx", ".rs", ".cpp"}

TRICK_PATTERNS = {
    "variable_jump": re.compile(r"var_?jump|hold_?ticks|jump_?cut|jump_?hold", re.I),
    "fast_fall": re.compile(r"fall_?gravity|fall_?factor|fast_?fall|fall_?multiplier", re.I),
    "apex_hang": re.compile(r"apex|half_?grav|hang_?time", re.I),
    "coyote_time": re.compile(r"coyote|jump_?grace|air_?ticks", re.I),
    "jump_buffer": re.compile(r"jump_?buffer|press_?ticks|input_?buffer", re.I),
    "corner_correction": re.compile(r"corner_?corr|corner_?px|upward_?corner", re.I),
    "ledge_correction": re.compile(r"ledge_?corr|ledge_?px|dash_?corner", re.I),
    "wall_jump": re.compile(r"wall_?jump|wall_?kick|wall_?reach|wall_?side", re.I),
    "squash_and_dust": re.compile(r"squash|stretch|dust", re.I),
}

PLAYER_HINTS = re.compile(
    r"(CharacterBody2D|Rigidbody2D|is_on_floor|move_and_slide|FixedUpdate|_physics_process|jump_?speed|velocity\.y)",
    re.I,
)
TILE_SIZE_HINT = re.compile(r"(?:tile_?size|TILE_SIZE|cell_size|grid_size)\s*[:=]\s*(?:Vector2i?\()?(\d+)", re.I)


def detect_engine(root: Path) -> list[str]:
    found: list[str] = []
    if (root / "project.godot").exists():
        found.append("Godot")
    if (root / "ProjectSettings" / "ProjectVersion.txt").exists() or (root / "Assets").is_dir():
        found.append("Unity")
    if list(root.glob("*.yyp")):
        found.append("GameMaker")
    if (root / "conf.lua").exists() or (root / "main.lua").exists():
        found.append("Love2D")
    pkg = root / "package.json"
    if pkg.exists():
        text = pkg.read_text(errors="ignore")
        if "phaser" in text.lower():
            found.append("Phaser")
    return found or ["Unknown / Custom"]


def inspect_repo(root: Path) -> dict[str, Any]:
    controllers: list[dict[str, Any]] = []
    detected_tiles: set[int] = set()

    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in CODE_EXTS:
            continue
        if any(part.startswith(".") or part in {"node_modules", "Library", "Temp", "__pycache__", ".godot"} for part in path.parts):
            continue
        text = path.read_text(errors="ignore")
        for m in TILE_SIZE_HINT.finditer(text):
            detected_tiles.add(int(m.group(1)))

        hints = PLAYER_HINTS.findall(text)
        if len(hints) >= 2 or "player" in path.stem.lower():
            tricks = [name for name, rx in TRICK_PATTERNS.items() if rx.search(text)]
            fixed_step = bool(re.search(r"_physics_process|FixedUpdate|fixed_?dt|fixed_?step", text))
            controllers.append(
                {
                    "file": str(path.relative_to(root)),
                    "fixed_physics_step": fixed_step,
                    "existing_tricks": tricks,
                    "missing_tricks": [k for k in TRICK_PATTERNS if k not in tricks],
                }
            )

    return {
        "project_root": str(root.resolve()),
        "detected_engines": detect_engine(root),
        "detected_tile_sizes": sorted(detected_tiles),
        "candidate_controllers": controllers,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect a 2D platformer repository before adding jump feel tricks.")
    parser.add_argument("project_dir", type=Path, help="Path to the game project directory.")
    args = parser.parse_args()
    if not args.project_dir.exists():
        raise SystemExit(f"Path not found: {args.project_dir}")
    print(json.dumps(inspect_repo(args.project_dir), indent=2))


if __name__ == "__main__":
    main()
