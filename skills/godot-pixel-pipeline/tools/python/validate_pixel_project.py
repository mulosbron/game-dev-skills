#!/usr/bin/env python3
"""
validate_pixel_project.py — Audit a Godot 4.x project against the Pixel Texture checklist.

Checks:
  1. project.godot settings (Nearest filter, stretch mode/aspect/scale_mode, 2D pixel snap, AA disabled)
  2. assets/raw/.gdignore presence
  3. *.import texture files (Lossless, Mipmaps Off, Detect 3D Off, Fix Alpha Border On)
  4. .gdshader files (source_color + filter_nearest hints on sampler2D uniforms)

Usage:
  python3 validate_pixel_project.py ./my_game
"""
import argparse
from pathlib import Path
import re
import sys

REQUIRED_PROJECT_PATTERNS = [
    ("Default Texture Filter = Nearest (0)", r"textures/canvas_textures/default_texture_filter\s*=\s*0"),
    ("Stretch Mode = canvas_items or viewport", r'window/stretch/mode\s*=\s*"(canvas_items|viewport)"'),
    ("Stretch Aspect = keep", r'window/stretch/aspect\s*=\s*"keep"'),
    ("Stretch Scale Mode = integer", r'window/stretch/scale_mode\s*=\s*"integer"'),
    ("Snap 2D Transforms to Pixel = true", r"2d/snap/snap_2d_transforms_to_pixel\s*=\s*true"),
    ("MSAA 3D = Disabled (0)", r"anti_aliasing/quality/msaa_3d\s*=\s*0"),
    ("Screen Space AA = Disabled (0)", r"anti_aliasing/quality/screen_space_aa\s*=\s*0"),
]


def main() -> None:
    ap = argparse.ArgumentParser(description="Validate a Godot 4.x pixel-art project")
    ap.add_argument("project_dir", type=Path, help="Path to Godot project root")
    args = ap.parse_args()

    root = args.project_dir
    if not root.exists():
        raise SystemExit(f"Project directory not found: {root}")

    failures = 0
    warnings = 0

    print("=== 1. project.godot ===")
    proj = root / "project.godot"
    if not proj.exists():
        print("[FAIL] project.godot not found")
        failures += 1
    else:
        content = proj.read_text(encoding="utf-8")
        for label, pattern in REQUIRED_PROJECT_PATTERNS:
            if re.search(pattern, content):
                print(f"[PASS] {label}")
            else:
                print(f"[FAIL] {label}")
                failures += 1

    print("\n=== 2. assets/raw/.gdignore ===")
    raw_dir = root / "assets/raw"
    if raw_dir.exists():
        if (raw_dir / ".gdignore").exists():
            print("[PASS] assets/raw/.gdignore exists")
        else:
            print("[FAIL] assets/raw/ exists without .gdignore")
            failures += 1
    else:
        print("[WARN] assets/raw/ directory not present")
        warnings += 1

    print("\n=== 3. Texture .import Audit ===")
    imp_checked = 0
    imp_issues = 0
    for imp in sorted(root.rglob("*.import")):
        if not re.search(r"\.(png|webp|bmp|jpg|jpeg)\.import$", imp.name, re.IGNORECASE):
            continue
        text = imp.read_text(encoding="utf-8")
        if 'importer="texture"' not in text:
            continue
        imp_checked += 1
        bad = []
        if "compress/mode=0" not in text:
            bad.append("compress/mode!=0 (not Lossless)")
        if "mipmaps/generate=true" in text:
            bad.append("mipmaps/generate=true")
        if re.search(r"detect_3d/compress_to\s*=\s*[12]", text):
            bad.append("detect_3d enabled")
        if "process/fix_alpha_border=false" in text:
            bad.append("fix_alpha_border=false")
        if bad:
            imp_issues += 1
            failures += 1
            print(f"[FAIL] {imp.relative_to(root)}: {', '.join(bad)}")
    if imp_issues == 0:
        print(f"[PASS] {imp_checked} texture .import file(s) clean")

    print("\n=== 4. Shader Uniform Audit ===")
    shader_checked = 0
    for sh in sorted(root.rglob("*.gdshader")):
        shader_checked += 1
        text = sh.read_text(encoding="utf-8")
        for m in re.finditer(r"uniform\s+sampler2D\s+(\w+)([^;]*);", text):
            uname, hints = m.group(1), m.group(2)
            if "filter_nearest" not in hints:
                print(f"[WARN] {sh.relative_to(root)}: sampler2D '{uname}' missing filter_nearest")
                warnings += 1
            if "source_color" not in hints:
                print(f"[WARN] {sh.relative_to(root)}: sampler2D '{uname}' missing source_color")
                warnings += 1
    print(f"[INFO] Checked {shader_checked} .gdshader file(s)")

    print(f"\nSummary: {failures} failure(s), {warnings} warning(s).")
    sys.exit(1 if failures > 0 else 0)


if __name__ == "__main__":
    main()
