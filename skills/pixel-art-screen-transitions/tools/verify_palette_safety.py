#!/usr/bin/env python3
"""Automated QA & Palette-Safety Verification Suite for Pixel Art Screen Transitions.
Tests:
  1. 84-tick state machine determinism, pause window, re-entrancy guard, and tick-34 swap.
  2. Palette safety across all 8 styles at pixel_size=1 and pixel_size=2 (0 new colors for styles 3-8).
  3. Zero-progress identity check.
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
import numpy as np

from transition_engine import (
    STYLES,
    PALETTE_SAFE_STYLES,
    TransitionStateMachine,
    apply_transition,
)


def make_25_color_room(width: int = 160, height: int = 90) -> np.ndarray:
    """Generate a deterministic 25-color pixel art dungeon test frame."""
    palette = np.array([
        [ 20,  16,  28], [ 38,  32,  52], [ 58,  50,  76], [ 84,  74, 106], [116, 104, 138],
        [ 44,  28,  24], [ 76,  48,  36], [112,  74,  52], [152, 104,  72], [192, 140,  96],
        [ 24,  52,  44], [ 40,  84,  68], [ 64, 122,  94], [ 98, 162, 120], [146, 202, 148],
        [ 92,  26,  38], [140,  42,  54], [194,  68,  72], [234, 118,  92], [248, 182, 128],
        [ 32,  56,  96], [ 52,  92, 148], [ 86, 138, 198], [142, 190, 232], [220, 236, 248],
    ], dtype=np.uint8)
    img = np.zeros((height, width, 3), dtype=np.uint8)
    for y in range(height):
        for x in range(width):
            idx = ((x // 8) + (y // 6) * 5) % len(palette)
            img[y, x] = palette[idx]
    return img


def unique_colors(img: np.ndarray) -> set[tuple[int, int, int]]:
    flat = img.reshape(-1, 3)
    uniq = np.unique(flat, axis=0)
    return {tuple(int(c) for c in row) for row in uniq}


def verify_state_machine() -> dict:
    sm = TransitionStateMachine()
    assert sm.change_scene("dungeon.tscn") is True
    assert sm.paused is True
    # Duplicate request must return False
    assert sm.change_scene("other.tscn") is False

    # Same physics frame as request: step() must not advance
    sm.step()
    assert sm.t == 0, f"Expected t=0 on same frame, got {sm.t}"

    swap_tick = None
    unpause_tick = None
    paused_ticks = 0

    for tick in range(1, 90):
        sm.physics_frame = tick
        prev_scene = sm.current_scene
        sm.step()
        if prev_scene != sm.current_scene:
            swap_tick = tick
            assert sm.progress == 1.0, "Scene swapped when screen was not full black!"
        if sm.paused:
            paused_ticks += 1
        elif unpause_tick is None and tick > 1:
            unpause_tick = tick

    assert swap_tick == 34, f"Expected scene swap at tick 34, got {swap_tick}"
    assert unpause_tick == 84, f"Expected unpause at tick 84, got {unpause_tick}"
    assert sm.cover_visible is False and sm.progress == 0.0 and sm.reverse is False
    assert sm.aim_events == 2, f"Expected 2 Iris aims (old + new room), got {sm.aim_events}"

    return {
        "passed": True,
        "swap_tick": swap_tick,
        "unpause_tick": unpause_tick,
        "first_player_move_tick": unpause_tick + 1,
        "iris_aims": sm.aim_events,
    }


def verify_shaders(room: np.ndarray) -> dict:
    base_colors = unique_colors(room)
    allowed_colors = base_colors | {(0, 0, 0)}
    results = {}

    for pixel_size in (1, 2):
        scaled = np.repeat(np.repeat(room, pixel_size, axis=0), pixel_size, axis=1)
        ps_key = f"pixel_size_{pixel_size}"
        results[ps_key] = {}

        for style in STYLES:
            # Progress 0 identity check
            p0 = apply_transition(scaled, style, 0.0, pixel_size=float(pixel_size))
            assert np.array_equal(p0, scaled), f"{style} failed progress=0 identity!"

            extra_colors_all: set[tuple[int, int, int]] = set()
            for k in range(1, 34):
                p = k / 33.0
                out_cover = apply_transition(scaled, style, p, pixel_size=float(pixel_size), reverse=False)
                out_uncover = apply_transition(scaled, style, p, pixel_size=float(pixel_size), reverse=True)
                extra_colors_all |= (unique_colors(out_cover) - allowed_colors)
                extra_colors_all |= (unique_colors(out_uncover) - allowed_colors)

            is_safe = len(extra_colors_all) == 0
            if style in PALETTE_SAFE_STYLES:
                assert is_safe, f"{style} at pixel_size={pixel_size} leaked {len(extra_colors_all)} off-palette colors!"

            results[ps_key][style] = {
                "extra_colors": len(extra_colors_all),
                "palette_safe": is_safe,
            }

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify pixel-art transition math, timing, and palette safety.")
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    args = parser.parse_args()

    sm_report = verify_state_machine()
    room = make_25_color_room()
    shader_report = verify_shaders(room)

    report = {
        "state_machine": sm_report,
        "base_room_colors": len(unique_colors(room)),
        "shaders": shader_report,
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("=== Pixel Art Screen Transitions Verification ===")
        print(f"[PASS] State Machine: swap on tick {sm_report['swap_tick']}, "
              f"unpause on tick {sm_report['unpause_tick']}, "
              f"player moves on tick {sm_report['first_player_move_tick']}.")
        for ps_key, styles_map in shader_report.items():
            print(f"\n--- {ps_key} (base room: {report['base_room_colors']} colors) ---")
            for style, info in styles_map.items():
                status = "PALETTE-SAFE (0 extra)" if info["palette_safe"] else f"+{info['extra_colors']} off-palette colors"
                print(f"  {style:15s}: {status}")
        print("\nAll assertions passed!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
