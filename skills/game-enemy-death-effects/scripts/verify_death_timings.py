#!/usr/bin/env python3
"""Deterministic 60 Hz tick-by-tick verifier for the 6 2D enemy death effects.

Usage:
    python3 verify_death_timings.py
    python3 verify_death_timings.py --sprite-size 64
"""

import argparse
import sys

EPS = 1e-6


def steps(t: float, size: float) -> int:
    return int(t / size + EPS)


def tick_of(t: float, fps: int = 60) -> int:
    return int(t * fps + EPS)


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def verify_animation(fps: int = 60) -> dict:
    dt = 1.0 / fps
    frame_time = 0.075
    lie_time = 0.92
    fade_time = 0.26
    first_frame, last_frame = 4, 11

    first_last_frame_s = None
    gone_s = None
    for n in range(1, fps * 3):
        age = n * dt
        frame = min(first_frame + steps(age, frame_time), last_frame)
        alpha = 1.0 - clamp((age - lie_time) / fade_time, 0.0, 1.0)
        if frame == last_frame and first_last_frame_s is None:
            first_last_frame_s = age
        if alpha <= 0.0:
            gone_s = age
            break

    assert first_last_frame_s is not None and abs(first_last_frame_s - 0.5333) < 0.02
    assert gone_s is not None and abs(gone_s - 1.1833) < 0.02
    return {"last_frame_s": round(first_last_frame_s, 3), "gone_s": round(gone_s, 3)}


def verify_poof(fps: int = 60) -> dict:
    dt = 1.0 / fps
    blink_time = 0.36
    smoke_time = 0.62

    white_runs = 0
    prev_white = False
    gone_s = None
    for n in range(0, fps * 3):
        age = n * dt
        visible = age < blink_time
        white = visible and ((tick_of(age, fps) // 4) % 2 == 0)
        if white and not prev_white:
            white_runs += 1
        prev_white = white
        if age >= blink_time + smoke_time - EPS:
            gone_s = age
            break

    assert white_runs == 3
    assert gone_s is not None and abs(gone_s - 0.9833) < 0.02
    return {"white_blinks": white_runs, "gone_s": round(gone_s, 3)}


def verify_knockdown(fps: int = 60) -> dict:
    dt = 1.0 / fps
    angles = [15.0, 35.0, 60.0, 90.0]
    tip_step = 0.05
    knock_blink = 0.60
    knock_gone = 1.04

    angle_ticks = {15.0: 0, 35.0: 0, 60.0: 0}
    first_hidden_tick = None
    gone_s = None

    for n in range(0, fps * 3):
        age = n * dt
        s = steps(age, tip_step)
        angle = angles[min(s, 3)]
        if angle in angle_ticks:
            angle_ticks[angle] += 1
        blink_off = (age >= knock_blink - EPS) and ((tick_of(age - knock_blink, fps) // 4) % 2 == 1)
        visible = (age < knock_gone - EPS) and not blink_off
        if not visible and first_hidden_tick is None:
            first_hidden_tick = n
        if age >= knock_gone - EPS:
            gone_s = age
            break

    assert angle_ticks == {15.0: 3, 35.0: 3, 60.0: 3}
    assert first_hidden_tick == 40
    assert gone_s is not None and abs(gone_s - 1.05) < 0.02
    return {
        "angle_ticks": angle_ticks,
        "first_hidden_tick": first_hidden_tick,
        "gone_s": round(gone_s, 3),
    }


def verify_dissolve(fps: int = 60) -> dict:
    dt = 1.0 / fps
    dissolve_time = 0.38
    body_gone_s = None
    for n in range(1, fps * 2):
        age = n * dt
        threshold = (age / dissolve_time) * 1.24 - 0.12
        if threshold >= 1.12 - EPS:
            body_gone_s = age
            break

    assert body_gone_s is not None and abs(body_gone_s - 0.3833) < 0.02
    return {"body_gone_s": round(body_gone_s, 3)}


def verify_sink(scale: float = 1.0, fps: int = 60) -> dict:
    dt = 1.0 / fps
    hop_speed = 150.0 * scale
    gravity = 1400.0 * scale
    visible_height = round(35 * scale)

    peak_up = 0
    peak_s = 0.0
    under_floor_s = None

    for n in range(1, fps * 2):
        age = n * dt
        drop = round(-hop_speed * age + 0.5 * gravity * age * age)
        if -drop > peak_up:
            peak_up = -drop
            peak_s = age
        if drop >= visible_height:
            under_floor_s = age
            break

    expected_hop = round(8 * scale)
    assert abs(peak_up - expected_hop) <= max(1, round(scale))
    assert abs(peak_s - 0.10) < 0.025
    assert under_floor_s is not None and abs(under_floor_s - 0.367) < 0.02
    return {
        "peak_hop_px": peak_up,
        "peak_s": round(peak_s, 3),
        "under_floor_s": round(under_floor_s, 3),
    }


def verify_ghost(scale: float = 1.0, fps: int = 60) -> dict:
    dt = 1.0 / fps
    tint_time = 0.06
    rise_time = 0.42
    rise_height = 34.0 * scale

    ghostly_tick = None
    gone_s = None
    max_rise = 0

    for n in range(1, fps * 2):
        age = n * dt
        k = min(age / tint_time, 1.0)
        v = clamp((age - tint_time) / rise_time, 0.0, 1.0)
        rise = round(rise_height * (v ** 1.6))
        max_rise = max(max_rise, rise)
        if k >= 1.0 - EPS and ghostly_tick is None:
            ghostly_tick = n
        if v >= 1.0 - EPS:
            gone_s = age
            break

    assert ghostly_tick == 4
    assert gone_s is not None and abs(gone_s - 0.4833) < 0.02
    return {
        "ghostly_tick": ghostly_tick,
        "max_rise_px": max_rise,
        "gone_s": round(gone_s, 3),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify 6 2D enemy death effects at 60 Hz.")
    parser.add_argument("--sprite-size", type=float, default=32.0, help="Enemy sprite height in px (baseline: 32)")
    parser.add_argument("--fps", type=int, default=60, help="Simulation tick rate (baseline: 60)")
    args = parser.parse_args()

    scale = args.sprite_size / 32.0
    results = {
        "animation": verify_animation(args.fps),
        "poof": verify_poof(args.fps),
        "knockdown": verify_knockdown(args.fps),
        "dissolve": verify_dissolve(args.fps),
        "sink": verify_sink(scale, args.fps),
        "ghost": verify_ghost(scale, args.fps),
    }

    print(f"PASS: All 6 death effects verified (sprite_size={args.sprite_size:g}px, scale={scale:.2f}x, fps={args.fps})")
    for name, info in results.items():
        print(f"  - {name:10s}: {info}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
