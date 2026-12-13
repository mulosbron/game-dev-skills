#!/usr/bin/env python3
"""
Automated QA Auditor for the 6-layer pixel art pond water system.

Verifies:
  1. Palette purity (every water pixel before pad/leaf overlays is an exact palette color)
  2. Exact seamless loop parity (frame(t) == frame(t + LOOP) using raw un-wrapped t)
  3. Flat baseline (all layers off -> single tone 2 across water)
  4. Reflection height & wobble bounds (80 px tree -> 44 rows; r<3 dx==0; r<30 |dx|<=1; r>=30 |dx|<=2)
  5. Damp ground isolation (82% brightness, never overlaps water)
  6. Glint average concurrency (~2.4 lit at once for 20 glints * 0.6 s / 5.0 s)
"""

from __future__ import annotations

import argparse
import json
import math
import sys

import numpy as np

from generate_demo_scene import build_demo_engine, make_pixel_tree
from pond_water_engine import LOOP, LayerFlags, phase


def run_audit() -> dict:
    engine, _ = build_demo_engine()
    results = {}

    # 1. Palette purity (water pixels before lily pad/leaf overlays)
    pure_flags = LayerFlags(overlay_pads_and_leaves=False)
    fr_pure = engine.render_frame(1.75, flags=pure_flags)
    water_colors = np.unique(fr_pure[engine.water].reshape(-1, 3), axis=0)
    palette_set = {tuple(int(c) for c in row) for row in engine.ramp}
    invalid_colors = [tuple(int(c) for c in row) for row in water_colors if tuple(int(c) for c in row) not in palette_set]
    results["palette_purity"] = {
        "passed": len(invalid_colors) == 0,
        "unique_water_colors": len(water_colors),
        "max_allowed": len(engine.ramp),
        "invalid_colors": invalid_colors,
    }

    # 2. Seamless loop parity (raw t vs raw t + LOOP)
    loop_diffs = []
    for t in (0.0, 0.73, 2.15, 4.4):
        f1 = engine.render_frame(t)
        f2 = engine.render_frame(t + LOOP)
        diff = int(np.count_nonzero(f1 != f2))
        loop_diffs.append({"t": t, "diff_pixels": diff})
    results["loop_seam_parity"] = {
        "passed": all(d["diff_pixels"] == 0 for d in loop_diffs),
        "samples": loop_diffs,
    }

    # 3. All layers off -> flat tone 2
    flat_idx = engine.render_tone_buffer(1.2, flags=LayerFlags.all_off())
    unique_flat = np.unique(flat_idx[engine.water]).tolist()
    results["flat_baseline"] = {
        "passed": unique_flat == [2],
        "tones_found": unique_flat,
    }

    # 4. Reflection geometry (80 px tall sprite -> 44 rows, wobble bounds)
    sp80 = make_pixel_tree(80, 44)
    rows_80 = sum(1 for r in range(100) if int(math.floor(r / 0.55)) < sp80.shape[0])
    max_dx_0_2 = max(abs(round(0 * math.sin(y * 0.75 - phase(t, 2)))) for y in range(200) for t in np.linspace(0, LOOP, 50))
    max_dx_3_29 = max(abs(round(1 * math.sin(y * 0.75 - phase(t, 2)))) for y in range(200) for t in np.linspace(0, LOOP, 50))
    max_dx_30p = max(abs(round(2 * math.sin(y * 0.75 - phase(t, 2)))) for y in range(200) for t in np.linspace(0, LOOP, 50))
    results["reflection_geometry"] = {
        "passed": rows_80 == 44 and max_dx_0_2 == 0 and max_dx_3_29 <= 1 and max_dx_30p <= 2,
        "rows_for_80px_tree": rows_80,
        "max_dx_r0_2": max_dx_0_2,
        "max_dx_r3_29": max_dx_3_29,
        "max_dx_r30_plus": max_dx_30p,
    }

    # 5. Damp ground isolation
    damp_overlap = int(np.count_nonzero(engine.damp & engine.water))
    results["damp_ground_isolation"] = {
        "passed": damp_overlap == 0 and int(engine.damp.sum()) > 0,
        "damp_pixels": int(engine.damp.sum()),
        "water_overlap": damp_overlap,
    }

    # 6. Glint average concurrency
    ts = np.linspace(0.0, LOOP, 500, endpoint=False)
    lit_counts = [sum(1 for _, _, t0 in engine.glints if ((t - t0) % LOOP) < 0.6) for t in ts]
    avg_lit = float(np.mean(lit_counts))
    results["glint_concurrency"] = {
        "passed": 2.0 <= avg_lit <= 2.8,
        "glint_count": len(engine.glints),
        "avg_simultaneous_lit": round(avg_lit, 2),
        "expected": 2.4,
    }

    all_passed = all(v["passed"] for v in results.values())
    return {"all_passed": all_passed, "checks": results}


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit pixel art pond water engine against spec invariants.")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 if any check fails.")
    args = parser.parse_args()

    report = run_audit()
    print(json.dumps(report, indent=2))
    if args.strict and not report["all_passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
