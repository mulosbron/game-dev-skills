#!/usr/bin/env python3
"""Static pitfall auditor for 2D platformer jump-forgiveness controllers (Godot .gd / Unity .cs).

Checks for common bugs documented in SpriteCook's guide:
- Frame-rate dependent timers in _process() or Update()
- Unity GetButtonDown() called directly inside FixedUpdate() (drops presses)
- Missing reset/clear helper for death/respawn/pause
- Missing grounded early-return in corner correction
- Missing double collision check in corner correction
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
from dataclasses import dataclass
from typing import List


@dataclass
class Finding:
    severity: str  # ERROR, WARN, INFO
    rule: str
    message: str
    line: int | None = None


def _extract_block(source: str, pattern: str) -> str:
    match = re.search(pattern, source, re.MULTILINE)
    if not match:
        return ""
    return source[match.start() : match.start() + 1800]


def audit_godot(source: str) -> List[Finding]:
    findings: List[Finding] = []

    if "func _process(" in source and re.search(r"coyote|buffer|air_tick|press_tick", _extract_block(source, r"func _process\(")):
        findings.append(
            Finding(
                "ERROR",
                "godot-frame-dependent-timer",
                "Coyote/buffer state appears inside _process(). Move counters into _physics_process() so windows do not shrink at high frame rates.",
            )
        )

    if "func _physics_process(" not in source:
        findings.append(
            Finding(
                "WARN",
                "godot-no-physics-process",
                "No _physics_process() found. Jump forgiveness should run in the fixed physics step.",
            )
        )

    if "test_move(" in source:
        if source.count("test_move(") < 3:
            findings.append(
                Finding(
                    "WARN",
                    "corner-single-check",
                    "Few test_move() calls found. Verify corner correction checks BOTH that the offset is free AND the intended move after the offset is free.",
                )
            )
        corner_block = _extract_block(source, r"func\s+_?correct_corners")
        if corner_block and "is_on_floor()" not in corner_block:
            findings.append(
                Finding(
                    "ERROR",
                    "corner-missing-ground-guard",
                    "Corner correction function does not check is_on_floor(). Running corner correction on the ground turns bumps into stairs.",
                )
            )

    if not re.search(r"reset_jump_forgiveness|clear_.*buffer|reset_.*buffer", source, re.IGNORECASE):
        findings.append(
            Finding(
                "INFO",
                "missing-reset-helper",
                "No explicit reset helper found for clearing jump buffer/coyote state on death, respawn, or pause/menu close.",
            )
        )

    return findings


def audit_unity(source: str) -> List[Finding]:
    findings: List[Finding] = []

    fixed_block = _extract_block(source, r"void\s+FixedUpdate\s*\(")
    if "GetButtonDown" in fixed_block or "GetKeyDown" in fixed_block:
        findings.append(
            Finding(
                "ERROR",
                "unity-getbuttondown-in-fixedupdate",
                "Input.GetButtonDown / GetKeyDown detected inside FixedUpdate(). Latch the press in Update() and consume it in FixedUpdate() so presses are never dropped.",
            )
        )

    update_block = _extract_block(source, r"void\s+Update\s*\(")
    if re.search(r"airTicks|coyoteTimer|bufferTimer", update_block) and "FixedUpdate" not in source:
        findings.append(
            Finding(
                "ERROR",
                "unity-frame-dependent-update",
                "Jump forgiveness timers run in Update() without FixedUpdate(). Use FixedUpdate() ticks for frame-rate independence.",
            )
        )

    corner_block = _extract_block(source, r"void\s+CorrectCorners\s*\(")
    if corner_block and not re.search(r"if\s*\(\s*grounded|if\s*\(\s*isGrounded|if\s*\(\s*IsOnGround", corner_block):
        findings.append(
            Finding(
                "ERROR",
                "corner-missing-ground-guard",
                "CorrectCorners() should return early when grounded so small floor bumps do not become stairs.",
            )
        )

    if not re.search(r"ResetJumpForgiveness|ClearJumpBuffer", source, re.IGNORECASE):
        findings.append(
            Finding(
                "INFO",
                "missing-reset-helper",
                "Consider adding ResetJumpForgiveness() and calling it on death, respawn, and pause/menu close.",
            )
        )

    return findings


def audit_file(path: pathlib.Path) -> List[Finding]:
    source = path.read_text(encoding="utf-8", errors="replace")
    suffix = path.suffix.lower()
    if suffix == ".gd":
        return audit_godot(source)
    if suffix == ".cs":
        return audit_unity(source)

    # Generic fallback checks
    findings: List[Finding] = []
    if not re.search(r"coyote", source, re.IGNORECASE):
        findings.append(Finding("INFO", "generic-no-coyote", "No coyote time logic detected."))
    if not re.search(r"buffer", source, re.IGNORECASE):
        findings.append(Finding("INFO", "generic-no-buffer", "No jump buffer logic detected."))
    if not re.search(r"corner", source, re.IGNORECASE):
        findings.append(Finding("INFO", "generic-no-corner", "No corner correction logic detected."))
    return findings


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Static pitfall auditor for 2D platformer jump-forgiveness scripts."
    )
    parser.add_argument("files", nargs="+", type=pathlib.Path, help="Controller source file(s) to audit (.gd, .cs, etc.)")
    args = parser.parse_args(argv)

    has_error = False
    for path in args.files:
        if not path.exists():
            print(f"[ERROR] File not found: {path}")
            has_error = True
            continue

        findings = audit_file(path)
        print(f"=== Audit: {path} ===")
        if not findings:
            print("  [PASS] No pitfalls detected.")
            continue

        for f in findings:
            loc = f" (line {f.line})" if f.line else ""
            print(f"  [{f.severity}] {f.rule}{loc}: {f.message}")
            if f.severity == "ERROR":
                has_error = True

    return 1 if has_error else 0


if __name__ == "__main__":
    sys.exit(main())
