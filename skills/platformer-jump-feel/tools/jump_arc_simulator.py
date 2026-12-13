#!/usr/bin/env python3
"""Fixed-tick jump arc simulator comparing plain jumps vs all 9 Celeste jump feel tricks.

Usage:
    python3 jump_arc_simulator.py --mode compare
    python3 jump_arc_simulator.py --mode trace --hold-ticks 40
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "generic"))

from platformer_jump_engine import JumpFeelConfig, PlatformerJumpEngine, Rect, TickInput  # noqa: E402


def simulate_jump(cfg: JumpFeelConfig, hold_ticks: int) -> dict[str, float | int]:
    floor = [Rect(-100.0, 0.0, 400.0, 16.0)]
    start_y = -cfg.body_h
    eng = PlatformerJumpEngine(cfg, floor, x=0.0, y=start_y)

    # Settle 1 tick on ground
    eng.step(TickInput())

    peak_height = 0.0
    rise_ticks = 0
    fall_ticks = 0
    apex_ticks = 0
    max_down_speed = 0.0
    airborne = False

    for t in range(1, 120):
        pressed = t == 1
        held = 1 <= t <= hold_ticks
        tel = eng.step(TickInput(jump_pressed=pressed, jump_held=held))
        height = start_y - tel.y
        if height > peak_height:
            peak_height = height
        if tel.vy < 0.0:
            rise_ticks += 1
        if tel.vy > 0.0:
            max_down_speed = max(max_down_speed, tel.vy)
        if tel.apex_active:
            apex_ticks += 1
        if not tel.on_ground:
            airborne = True
            if tel.vy > 0.0:
                fall_ticks += 1
        elif airborne:
            # Count the landing tick as final fall tick if vy was downward before collision
            fall_ticks += 1
            break

    return {
        "peak_px": round(peak_height, 2),
        "rise_ticks": rise_ticks,
        "fall_ticks": fall_ticks,
        "apex_ticks": apex_ticks,
        "max_down_speed": round(max_down_speed, 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate 2D platformer jump arcs tick-by-tick.")
    parser.add_argument("--mode", choices=("compare", "trace"), default="compare")
    parser.add_argument("--hold-ticks", type=int, default=40, help="Number of ticks jump is held in trace mode.")
    args = parser.parse_args()

    if args.mode == "compare":
        scenarios = [
            ("Plain jump (all off), tap", JumpFeelConfig.all_off(), 1),
            ("Plain jump (all off), hold", JumpFeelConfig.all_off(), 40),
            ("Var jump only, tap", JumpFeelConfig(fall_factor=1.0, apex_speed=0.0), 1),
            ("Var jump only, hold", JumpFeelConfig(fall_factor=1.0, apex_speed=0.0), 40),
            ("Var jump + fast fall, hold", JumpFeelConfig(fall_factor=2.0, apex_speed=0.0), 40),
            ("All tricks on, hold", JumpFeelConfig(), 40),
        ]
        print(f"{'Scenario':32s} | {'Peak px':>7s} | {'Rise':>4s} | {'Fall':>4s} | {'Apex':>4s} | {'MaxVy':>6s}")
        print("-" * 72)
        for label, cfg, hold in scenarios:
            res = simulate_jump(cfg, hold)
            print(
                f"{label:32s} | {res['peak_px']:7.2f} | {res['rise_ticks']:4d} | "
                f"{res['fall_ticks']:4d} | {res['apex_ticks']:4d} | {res['max_down_speed']:6.1f}"
            )
    else:
        cfg = JumpFeelConfig()
        floor = [Rect(-100.0, 0.0, 400.0, 16.0)]
        start_y = -cfg.body_h
        eng = PlatformerJumpEngine(cfg, floor, x=0.0, y=start_y)
        eng.step(TickInput())
        print(f"{'Tick':>4s} | {'Height':>6s} | {'Vy':>7s} | {'Ground':>6s} | {'Apex':>4s} | {'Scale':>14s} | {'Dust':>4s}")
        airborne = False
        for t in range(1, 60):
            tel = eng.step(TickInput(jump_pressed=(t == 1), jump_held=(1 <= t <= args.hold_ticks)))
            print(
                f"{t:4d} | {start_y - tel.y:6.2f} | {tel.vy:7.2f} | {str(tel.on_ground):>6s} | "
                f"{str(tel.apex_active):>4s} | {str(tel.sprite_scale):>14s} | {tel.dust_bursts:4d}"
            )
            if not tel.on_ground:
                airborne = True
            elif airborne:
                break


if __name__ == "__main__":
    main()
