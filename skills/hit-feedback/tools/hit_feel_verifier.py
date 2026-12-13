#!/usr/bin/env python3
"""
hit_feel_verifier.py: Automated verification suite asserting all 8 SpriteCook
acceptance criteria plus multi-hit overlap and additive camera offset guarantees.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "generic"))

from hit_feel_reference import Fighter, HitFeelConfig, HitFeelEngine


def verify_normal_hit() -> None:
    engine = HitFeelEngine(HitFeelConfig(), seed=7)
    attacker = Fighter(name="knight", x=100.0, y=90.0)
    target = Fighter(name="slime", x=140.0, y=90.0, hp=100)
    fighters = [attacker, target]

    engine.hit(attacker, target, at=(130.0, 90.0), direction=(1.0, 0.0), damage=14, kill=False)
    frames = [engine.snapshot()]
    for _ in range(50):
        frames.append(engine.step(fighters))

    # 1. Hit stop: exactly 5 skipped updates for both attacker and target
    assert attacker.updates_skipped == 5, f"Expected 5 attacker skips, got {attacker.updates_skipped}"
    assert target.updates_skipped == 5, f"Expected 5 target skips, got {target.updates_skipped}"

    # 2. Hit flash: 1 on frame 0 and 1, 0 on frame 2
    assert frames[0]["flash"] == 1.0, "Frame 0 flash must be 1.0"
    assert frames[1]["flash"] == 1.0, "Frame 1 flash must be 1.0"
    assert frames[2]["flash"] == 0.0, "Frame 2 flash must be 0.0"

    # 3. Knockback: 0 during freeze (ticks 1..5), ~3.96 on first post-freeze tick (6), 12.0 total by tick 13
    for t in range(1, 6):
        assert frames[t]["knock_dx"] == 0.0, f"Target moved during freeze at tick {t}"
    assert math.isclose(frames[6]["knock_dx"], 3.9609, abs_tol=0.01), (
        f"Expected ~3.96 px on tick 6, got {frames[6]['knock_dx']}"
    )
    assert math.isclose(target.x - 140.0, 12.0, abs_tol=1e-4), (
        f"Expected 12.0 px total knockback, got {target.x - 140.0}"
    )

    # 4. Screen shake x sequence: 3, -2, 2, -1, 1, -1, 0, and (0, 0) from tick 10 on
    expected_x = [3, -2, 2, -1, 1, -1, 0]
    actual_x = [frames[t]["camera_offset"][0] for t in range(len(expected_x))]
    assert actual_x == expected_x, f"Shake x mismatch: expected {expected_x}, got {actual_x}"
    for t in range(10, len(frames)):
        assert frames[t]["camera_offset"] == (0, 0), f"Camera offset not (0,0) at tick {t}: {frames[t]['camera_offset']}"

    # 5. Particles: 10 spawn on first tick after freeze (tick 6)
    assert frames[6]["particles_spawned"] == 10, f"Expected 10 particles at tick 6, got {frames[6]['particles_spawned']}"
    assert sum(f["particles_spawned"] for f in frames) == 10, "Particles should only burst once"

    # 6. Damage number: exists for 46 frames (ticks 0..45), 9 px higher at tick 10, hidden on 41, 43, 45
    for t in range(46):
        assert frames[t]["number_alive"] is True, f"Damage number missing at tick {t}"
    assert frames[46]["number_alive"] is False, "Damage number should be removed at tick 46"
    assert frames[10]["number_rise_px"] == 9, f"Expected 9 px rise at tick 10, got {frames[10]['number_rise_px']}"
    for t in (41, 43, 45):
        assert frames[t]["number_visible"] is False, f"Damage number should be hidden at tick {t}"
    for t in (40, 42, 44):
        assert frames[t]["number_visible"] is True, f"Damage number should be visible at tick {t}"


def verify_wall_collision() -> None:
    engine = HitFeelEngine(HitFeelConfig(), seed=7)
    attacker = Fighter(name="knight", x=100.0, y=90.0)
    target = Fighter(name="slime", x=140.0, y=90.0, wall_max_x=146.0)
    fighters = [attacker, target]

    engine.hit(attacker, target, at=(130.0, 90.0), direction=(1.0, 0.0), damage=14, kill=False)
    for _ in range(20):
        engine.step(fighters)

    assert math.isclose(target.x - 140.0, 6.0, abs_tol=1e-4), (
        f"Expected knockback clamped to 6.0 px by wall, got {target.x - 140.0}"
    )


def verify_killing_blow() -> None:
    engine = HitFeelEngine(HitFeelConfig(), seed=7)
    attacker = Fighter(name="knight", x=100.0, y=90.0)
    target = Fighter(name="slime", x=140.0, y=90.0, hp=32)
    fighters = [attacker, target]

    engine.hit(attacker, target, at=(130.0, 90.0), direction=(1.0, 0.0), damage=32, kill=True)
    frames = [engine.snapshot()]
    for _ in range(30):
        frames.append(engine.step(fighters))

    # 9 skipped ticks
    assert attacker.updates_skipped == 9, f"Expected 9 attacker skips on kill, got {attacker.updates_skipped}"
    assert target.updates_skipped == 9, f"Expected 9 target skips on kill, got {target.updates_skipped}"

    # 28 particles on tick 10 (stop + 1)
    assert frames[10]["particles_spawned"] == 28, f"Expected 28 particles at tick 10, got {frames[10]['particles_spawned']}"

    # time_scale = 0.3 for 12 ticks after freeze (ticks 10..21), 1.0 at tick 22+
    for t in range(10, 22):
        assert math.isclose(frames[t]["time_scale"], 0.3, abs_tol=1e-6), (
            f"Expected time_scale 0.3 at tick {t}, got {frames[t]['time_scale']}"
        )
    assert math.isclose(frames[22]["time_scale"], 1.0, abs_tol=1e-6), (
        f"Expected time_scale 1.0 at tick 22, got {frames[22]['time_scale']}"
    )


def verify_all_zero_noop() -> None:
    zero_cfg = HitFeelConfig(
        stop_ticks=0,
        stop_ticks_kill=0,
        flash_ticks=0,
        knock_px=0.0,
        knock_ticks=0,
        shake_px=0.0,
        shake_ticks=0,
        drops=0,
        drops_kill=0,
        spark_ticks=0,
        trail_ticks=0,
        number_ticks=0,
        kill_slow=1.0,
        kill_slow_ticks=0,
    )
    engine = HitFeelEngine(zero_cfg, seed=7)
    attacker = Fighter(name="knight", x=100.0, y=90.0)
    target = Fighter(name="slime", x=140.0, y=90.0, hp=50)
    fighters = [attacker, target]

    engine.hit(attacker, target, at=(130.0, 90.0), direction=(1.0, 0.0), damage=12, kill=True)
    frames = [engine.snapshot()]
    for _ in range(20):
        frames.append(engine.step(fighters))

    assert target.hp == 38, "Health must still decrease"
    assert attacker.updates_skipped == 0 and target.updates_skipped == 0, "No freeze when stop=0"
    assert target.x == 140.0, "No knockback when knock_px=0"
    assert all(f["flash"] == 0.0 for f in frames), "No flash when flash_ticks=0"
    assert all(f["camera_offset"] == (0, 0) for f in frames), "No shake when shake_px=0"
    assert all(f["particles_spawned"] == 0 for f in frames), "No particles when drops=0"
    assert all(f["number_alive"] is False for f in frames), "No damage number when number_ticks=0"
    assert all(f["time_scale"] == 1.0 for f in frames), "No slow-mo when kill_slow=1.0"


def verify_overlapping_hits_and_additive_camera() -> None:
    engine = HitFeelEngine(HitFeelConfig(), seed=7)
    engine.base_camera_offset = (10, -4)
    engine.camera_offset = (10, -4)
    a1 = Fighter(name="knight", x=100.0, y=90.0)
    a2 = Fighter(name="archer", x=80.0, y=90.0)
    target = Fighter(name="slime", x=140.0, y=90.0, hp=100)
    fighters = [a1, a2, target]

    # Hit 1 at tick 0, Hit 2 at tick 2 (inside Hit 1's freeze)
    engine.hit(a1, target, at=(130.0, 90.0), direction=(1.0, 0.0), damage=10, kill=False)
    engine.step(fighters)
    engine.step(fighters)
    engine.hit(a2, target, at=(132.0, 90.0), direction=(1.0, 0.0), damage=10, kill=False)

    for _ in range(20):
        engine.step(fighters)

    # Target frozen across ticks 1..7 (7 skipped updates), not unfrozen prematurely at tick 6
    assert target.updates_skipped == 7, f"Expected 7 overlapping freeze skips, got {target.updates_skipped}"
    # Additive camera returns cleanly to base offset (10, -4)
    assert engine.camera_offset == (10, -4), f"Expected base camera offset (10, -4), got {engine.camera_offset}"


def main() -> None:
    checks = [
        ("Normal hit (stop, flash, knockback, shake, particles, damage number)", verify_normal_hit),
        ("Wall collision clamp (6 px wall)", verify_wall_collision),
        ("Killing blow (9 stop ticks, 28 particles, 0.3x slow-mo for 12 ticks)", verify_killing_blow),
        ("All-zero settings no-op (only health changes)", verify_all_zero_noop),
        ("Overlapping hits freeze counter & additive camera offset", verify_overlapping_hits_and_additive_camera),
    ]
    for label, fn in checks:
        fn()
        print(f"[PASS] {label}")
    print("\nAll 5 verification suites passed.")


if __name__ == "__main__":
    main()
