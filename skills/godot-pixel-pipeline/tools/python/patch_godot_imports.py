#!/usr/bin/env python3
"""
patch_godot_imports.py — Batch-patch Godot 4 *.png.import files for pixel art.

Enforces:
  - compress/mode=0                  (Lossless)
  - mipmaps/generate=false           (Mipmaps Off, unless --keep-mipmaps)
  - detect_3d/compress_to=0          (Detect 3D Off)
  - process/fix_alpha_border=true    (Fix Alpha Border On)

Usage:
  python3 patch_godot_imports.py ./my_game/assets --dry-run
  python3 patch_godot_imports.py ./my_game/assets
"""
import argparse
from pathlib import Path
import re

TARGETS = {
    "compress/mode": "0",
    "mipmaps/generate": "false",
    "detect_3d/compress_to": "0",
    "process/fix_alpha_border": "true",
}


def patch_content(text: str, overrides: dict[str, str]) -> tuple[str, list[str]]:
    changes: list[str] = []
    lines = text.splitlines(keepends=True)
    in_params = False
    seen: set[str] = set()
    out: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if in_params:
                for k, v in overrides.items():
                    if k not in seen:
                        out.append(f"{k}={v}\n")
                        changes.append(f"+ {k}={v}")
            in_params = stripped == "[params]"
            out.append(line)
            continue

        if in_params and "=" in stripped:
            key, val = stripped.split("=", 1)
            key = key.strip()
            val = val.strip()
            if key in overrides:
                seen.add(key)
                desired = overrides[key]
                if val != desired:
                    out.append(f"{key}={desired}\n")
                    changes.append(f"~ {key}: {val} -> {desired}")
                    continue
        out.append(line)

    if in_params:
        for k, v in overrides.items():
            if k not in seen:
                out.append(f"{k}={v}\n")
                changes.append(f"+ {k}={v}")

    return "".join(out), changes


def main() -> None:
    ap = argparse.ArgumentParser(description="Batch-patch Godot 4 texture .import files for pixel art")
    ap.add_argument("target_dir", type=Path, help="Godot project or assets directory to scan")
    ap.add_argument("--dry-run", action="store_true", help="Show planned changes without writing files")
    ap.add_argument("--keep-mipmaps", action="store_true", help="Do not force mipmaps/generate=false")
    args = ap.parse_args()

    if not args.target_dir.exists():
        raise SystemExit(f"Directory not found: {args.target_dir}")

    overrides = dict(TARGETS)
    if args.keep_mipmaps:
        overrides.pop("mipmaps/generate", None)

    scanned = 0
    modified = 0
    for imp in sorted(args.target_dir.rglob("*.import")):
        if not re.search(r"\.(png|webp|bmp|jpg|jpeg)\.import$", imp.name, re.IGNORECASE):
            continue
        text = imp.read_text(encoding="utf-8")
        if 'importer="texture"' not in text:
            continue
        scanned += 1
        new_text, changes = patch_content(text, overrides)
        if changes:
            modified += 1
            tag = "[dry-run]" if args.dry_run else "[patched]"
            print(f"{tag} {imp}")
            for ch in changes:
                print(f"    {ch}")
            if not args.dry_run:
                imp.write_text(new_text, encoding="utf-8")

    print(f"Scanned {scanned} texture .import file(s); {modified} {'would be ' if args.dry_run else ''}updated.")


if __name__ == "__main__":
    main()
