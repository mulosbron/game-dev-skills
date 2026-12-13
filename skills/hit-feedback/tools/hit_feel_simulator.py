#!/usr/bin/env python3
"""
hit_feel_simulator.py: Tick-by-tick simulator for 2D hit feedback.
Prints a readable timeline table or exports a full JSON trace for inspection
and cross-engine comparison.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "generic"))

from hit_feel_reference import Fighter, HitFeelConfig, HitFeelEngine


def load_preset(path: Path) -> HitFeelConfig:
    data = json.loads(path.read_text(encoding="utf-8"))
    fields = {k: v for k, v in data.items() if hasattr(HitFeelConfig, k)}
    if "spark_rays" in fields and isinstance(fields["spark_rays"], list):
        fields["spark_rays"] = tuple(fields["spark_rays"])
    return HitFeelConfig(**fields)


def run_simulation(
    cfg: HitFeelConfig,
    kill: bool = False,
    ticks: int = 50,
    wall_distance: float | None = None,
    seed: int = 42,
) -> Dict[str, Any]:
    engine = HitFeelEngine(config=cfg, seed=seed)
    attacker = Fighter(name="knight", x=100.0, y=90.0)
    target = Fighter(
        name="slime",
        x=140.0,
        y=90.0,
        hp=32 if kill else 100,
        wall_max_x=(140.0 + wall_distance) if wall_distance is not None else None,
    )
    fighters = [attacker, target]

    engine.hit(
        attacker=attacker,
        target=target,
        at=(130.0, 90.0),
        direction=(1.0, 0.0),
        damage=32 if kill else 14,
        kill=kill,
    )

    frames: List[Dict[str, Any]] = [engine.snapshot()]
    for _ in range(ticks):
        frames.append(engine.step(fighters))

    return {
        "kill": kill,
        "attacker_updates_skipped": attacker.updates_skipped,
        "target_updates_skipped": target.updates_skipped,
        "target_total_knockback_px": round(target.x - 140.0, 4),
        "frames": frames,
    }


def print_table(sim: Dict[str, Any]) -> None:
    header = (
        f"{'Tick':>4} | {'Frz':>3} | {'Flsh':>4} | {'KnockDx':>7} | "
        f"{'Shake(x,y)':>10} | {'Part':>4} | {'Spk':>3} | {'Trl':>5} | "
        f"{'NumY':>4} | {'Vis':>3} | {'TimeS':>5}"
    )
    print(header)
    print("-" * len(header))
    for f in sim["frames"]:
        sx, sy = f["camera_offset"]
        trl = "-" if f["trail_fade"] is None else f"{f['trail_fade']:.2f}"
        ny = "-" if f["number_rise_px"] is None else str(f["number_rise_px"])
        vis = "-" if f["number_visible"] is None else ("Y" if f["number_visible"] else "N")
        print(
            f"{f['tick']:>4} | {'Y' if f['frozen'] else 'N':>3} | {f['flash']:>4.1f} | "
            f"{f['knock_dx']:>7.2f} | {f'({sx:+d},{sy:+d})':>10} | {f['particles_spawned']:>4} | "
            f"{f['spark_ray_px']:>3} | {trl:>5} | {ny:>4} | {vis:>3} | {f['time_scale']:>5.2f}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate 2D hit feedback tick-by-tick.")
    parser.add_argument("--preset", type=Path, default=None, help="Path to JSON preset file.")
    parser.add_argument("--kill", action="store_true", help="Simulate a killing blow.")
    parser.add_argument("--ticks", type=int, default=48, help="Number of ticks to simulate after contact.")
    parser.add_argument("--wall-distance", type=float, default=None, help="Optional wall distance behind target in px.")
    parser.add_argument("--seed", type=int, default=42, help="RNG seed for camera shake y.")
    parser.add_argument("--json", action="store_true", help="Output JSON trace instead of table.")
    args = parser.parse_args()

    cfg = load_preset(args.preset) if args.preset else HitFeelConfig()
    sim = run_simulation(cfg, kill=args.kill, ticks=args.ticks, wall_distance=args.wall_distance, seed=args.seed)

    if args.json:
        print(json.dumps(sim, indent=2))
    else:
        print_table(sim)


if __name__ == "__main__":
    main()
