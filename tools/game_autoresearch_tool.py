#!/usr/bin/env python3
"""CLI wrapper for Game Autoresearch Bench (gameautoresearch/gameautoresearch.github.io).

Subcommands:
  catalog  List the 7 game simulators, autoresearch contract paths, and repo readiness
  inspect  Inspect a specific game's README, autoresearch files, and latest report
  check    Run upstream check_layout, check_benchmark_contracts, harness tests, or check_local
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
LIBRARY_DIR = REPO_ROOT / "libraries" / "com.github.gameautoresearch.gameautoresearch"

GAMES: tuple[dict[str, str], ...] = (
    {"id": "clash", "name": "Clash Royale", "cwd_mode": "root"},
    {"id": "doudizhu", "name": "Dou Dizhu", "cwd_mode": "root"},
    {"id": "generals", "name": "Generals.io", "cwd_mode": "root"},
    {"id": "pokemon", "name": "Pokemon", "cwd_mode": "root"},
    {"id": "polytopia", "name": "Polytopia", "cwd_mode": "simulators/polytopia"},
    {"id": "tavern", "name": "Hearthstone Battlegrounds", "cwd_mode": "root"},
    {"id": "hex", "name": "Hex 13x13", "cwd_mode": "root"},
)


def _catalog() -> dict[str, Any]:
    exists = LIBRARY_DIR.exists()
    items: list[dict[str, Any]] = []
    for g in GAMES:
        sim_dir = LIBRARY_DIR / "simulators" / g["id"]
        auto_dir = sim_dir / "autoresearch"
        rep_dir = LIBRARY_DIR / "reports" / g["id"]
        items.append(
            {
                "id": g["id"],
                "name": g["name"],
                "cwd_mode": g["cwd_mode"],
                "simulator_dir": str(sim_dir),
                "simulator_exists": sim_dir.exists(),
                "autoresearch_dir": str(auto_dir),
                "autoresearch_exists": auto_dir.exists(),
                "reports": sorted(p.name for p in rep_dir.glob("*.md")) if rep_dir.exists() else [],
            }
        )
    return {
        "library_cloned": exists,
        "library_path": str(LIBRARY_DIR),
        "harness_exists": (LIBRARY_DIR / "harness").exists(),
        "catalog_json_exists": (LIBRARY_DIR / "simulators" / "catalog.json").exists(),
        "games": items,
    }


def _inspect_game(game_id: str) -> dict[str, Any]:
    known = {g["id"]: g for g in GAMES}
    if game_id not in known:
        return {"ok": False, "error": f"Unknown game '{game_id}'. Valid: {', '.join(sorted(known))}"}
    sim_dir = LIBRARY_DIR / "simulators" / game_id
    auto_dir = sim_dir / "autoresearch"
    if not sim_dir.exists():
        return {"ok": False, "error": f"Simulator directory not found: {sim_dir}"}

    auto_files = sorted(str(p.relative_to(auto_dir)) for p in auto_dir.iterdir()) if auto_dir.exists() else []
    readme_preview = ""
    readme_path = auto_dir / "README.md"
    if not readme_path.exists():
        readme_path = sim_dir / "README.md"
    if readme_path.exists():
        lines = readme_path.read_text(encoding="utf-8", errors="replace").splitlines()
        readme_preview = "\n".join(lines[:30])

    return {
        "ok": True,
        "game": known[game_id],
        "simulator_dir": str(sim_dir),
        "autoresearch_dir": str(auto_dir),
        "autoresearch_entries": auto_files,
        "readme_path": str(readme_path) if readme_path.exists() else None,
        "readme_preview": readme_preview,
    }


def _run_check(mode: str, game: str | None = None) -> dict[str, Any]:
    if not LIBRARY_DIR.exists():
        return {"ok": False, "error": f"Library not cloned at {LIBRARY_DIR}"}

    if mode == "layout":
        cmd = [sys.executable, "tools/check_layout.py"]
    elif mode == "contracts":
        cmd = [sys.executable, "tools/check_benchmark_contracts.py"]
    elif mode == "harness":
        cmd = [sys.executable, "-m", "unittest", "harness.tests.test_core"]
    elif mode == "local":
        if not game:
            return {"ok": False, "error": "--game is required for --mode local"}
        cmd = [sys.executable, "tools/check_local.py", "--game", game]
    else:
        return {"ok": False, "error": f"Unsupported check mode: {mode}"}

    proc = subprocess.run(
        cmd,
        cwd=str(LIBRARY_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
    )
    return {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "command": cmd,
        "cwd": str(LIBRARY_DIR),
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Game Autoresearch Bench CLI wrapper.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cat = sub.add_parser("catalog", help="List all 7 game simulators and repo status.")
    p_cat.add_argument("--json", action="store_true")

    p_insp = sub.add_parser("inspect", help="Inspect one game simulator & autoresearch directory.")
    p_insp.add_argument("game", choices=[g["id"] for g in GAMES])
    p_insp.add_argument("--json", action="store_true")

    p_chk = sub.add_parser("check", help="Run upstream validation checks.")
    p_chk.add_argument("--mode", default="layout", choices=("layout", "contracts", "harness", "local"))
    p_chk.add_argument("--game", default=None, choices=[g["id"] for g in GAMES])
    p_chk.add_argument("--json", action="store_true")

    args = parser.parse_args()

    if args.cmd == "catalog":
        res = _catalog()
        print(json.dumps(res, indent=2))
        return 0

    if args.cmd == "inspect":
        res = _inspect_game(args.game)
        print(json.dumps(res, indent=2))
        return 0 if res.get("ok") else 1

    if args.cmd == "check":
        res = _run_check(args.mode, game=args.game)
        print(json.dumps(res, indent=2))
        return 0 if res.get("ok") else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
