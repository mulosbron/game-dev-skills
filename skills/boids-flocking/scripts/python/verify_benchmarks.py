#!/usr/bin/env python3
"""
Automated benchmark suite verifying all SpriteCook 2D Boids criteria:
  1. Bird separation ON vs OFF (off-switch collapse test)
  2. Bird speed profile (mean ~108, turn ~53, peak ~151, min >= 25 px/s)
  3. Facing flip count (~4 per 12s), median flip lag (~1-2 ticks), zero backward > 20 px/s
  4. Fish threat skim (scared count, +1.4s depth delta, +5.0s recovery)
  5. Spatial grid equivalence check (brute-force vs grid produces identical state)
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boids_sim import BoidsFacing, BoidsFlock, fish_preset, swallows_preset

DT = 1.0 / 60.0
WARMUP_S = 18.0
RUN_S = 12.0


def run_benchmarks(seed: int = 7) -> dict:
    ticks = int(round(RUN_S / DT))

    # --- 1 & 2 & 3. Birds with rules ON ---
    birds = BoidsFlock(swallows_preset(), seed=seed)
    t = birds.warmup(WARMUP_S, DT)
    facing = BoidsFacing(birds.vx)

    min_pair = float("inf")
    min_spd = float("inf")
    mean_speeds = []
    turn_speeds = []
    prev_mean_vx = None
    prev_vx_sign = [1 if v >= 0 else -1 for v in birds.vx]
    last_sign_change_tick = [-999] * birds.n
    flip_lags = []
    total_flips = 0
    backward_above_20 = 0

    for k in range(ticks):
        birds.step(t, DT)
        flipped = facing.update(birds.vx, birds.vy)
        total_flips += len(flipped)
        t += DT

        for i in range(birds.n):
            cur_sign = 1 if birds.vx[i] >= 0 else -1
            if cur_sign != prev_vx_sign[i]:
                last_sign_change_tick[i] = k
                prev_vx_sign[i] = cur_sign
            if birds.vx[i] * facing.facing[i] < -20.0:
                backward_above_20 += 1

        for i in flipped:
            lag_t = k - last_sign_change_tick[i]
            if 0 <= lag_t <= 30:
                flip_lags.append(lag_t)

        spds = [math.hypot(birds.vx[i], birds.vy[i]) for i in range(birds.n)]
        min_spd = min(min_spd, min(spds))
        m_spd = sum(spds) / birds.n
        mean_speeds.append(m_spd)

        m_vx = sum(birds.vx) / birds.n
        if prev_mean_vx is not None and ((prev_mean_vx <= 0 < m_vx) or (prev_mean_vx >= 0 > m_vx)):
            turn_speeds.append(m_spd)
        prev_mean_vx = m_vx

        for i in range(birds.n):
            for j in range(i + 1, birds.n):
                d = math.hypot(birds.px[i] - birds.px[j], birds.py[i] - birds.py[j])
                if d < min_pair:
                    min_pair = d

    # --- Off-switch check: rules OFF ---
    off_cfg = swallows_preset()
    off_cfg.w_sep = 0.0
    off_cfg.w_ali = 0.0
    off_cfg.w_coh = 0.0
    birds_off = BoidsFlock(off_cfg, seed=seed)
    t_off = birds_off.warmup(WARMUP_S, DT)
    min_pair_off = float("inf")
    for _ in range(ticks):
        birds_off.step(t_off, DT)
        t_off += DT
        for i in range(birds_off.n):
            for j in range(i + 1, birds_off.n):
                d = math.hypot(birds_off.px[i] - birds_off.px[j], birds_off.py[i] - birds_off.py[j])
                if d < min_pair_off:
                    min_pair_off = d

    # --- 4. Fish threat skim vs no-threat baseline ---
    fish_base = BoidsFlock(fish_preset(), seed=seed)
    fish_threat = BoidsFlock(fish_preset(), seed=seed)
    tf = fish_base.warmup(WARMUP_S, DT)
    fish_threat.warmup(WARMUP_S, DT)

    max_scared_at_once = 0
    ever_scared = set()
    depth_delta_14 = 0.0
    recovery_y_50 = 0.0
    recovery_2d_50 = 0.0

    for k in range(ticks):
        rel_t = k * DT
        threat = None
        if 5.0 <= rel_t <= 6.5:
            frac = (rel_t - 5.0) / 1.5
            tx = 420.0 + (200.0 - 420.0) * frac
            threat = (tx, 176.0)
        fish_base.step(tf, DT, threat=None)
        fish_threat.step(tf, DT, threat=threat)
        tf += DT

        scared_now = [i for i in range(fish_threat.n) if fish_threat.scared[i]]
        max_scared_at_once = max(max_scared_at_once, len(scared_now))
        ever_scared.update(scared_now)

        if abs(rel_t - 6.4) < DT * 0.6:
            by = sum(fish_base.py) / fish_base.n
            ty = sum(fish_threat.py) / fish_threat.n
            depth_delta_14 = ty - by

        if abs(rel_t - 10.0) < DT * 0.6:
            bx = sum(fish_base.px) / fish_base.n
            by = sum(fish_base.py) / fish_base.n
            tx_c = sum(fish_threat.px) / fish_threat.n
            ty_c = sum(fish_threat.py) / fish_threat.n
            recovery_y_50 = abs(ty_c - by)
            recovery_2d_50 = math.hypot(tx_c - bx, ty_c - by)

    # --- 5. Spatial grid equivalence check ---
    b_brute = BoidsFlock(swallows_preset(), seed=seed, use_grid_threshold=9999)
    b_grid = BoidsFlock(swallows_preset(), seed=seed, use_grid_threshold=1)
    for k in range(120):
        b_brute.step(k * DT, DT)
        b_grid.step(k * DT, DT)
    max_grid_err = max(
        max(abs(b_brute.px[i] - b_grid.px[i]), abs(b_brute.py[i] - b_grid.py[i]))
        for i in range(b_brute.n)
    )

    results = {
        "seed": seed,
        "birds": {
            "min_pair_rules_on_px": round(min_pair, 3),
            "min_pair_rules_off_px": round(min_pair_off, 4),
            "mean_speed_px_s": round(sum(mean_speeds) / len(mean_speeds), 2),
            "turn_mean_speed_px_s": round(sum(turn_speeds) / len(turn_speeds), 2) if turn_speeds else 0.0,
            "peak_mean_speed_px_s": round(max(mean_speeds), 2),
            "min_speed_px_s": round(min_spd, 2),
            "turns_in_12s": len(turn_speeds),
            "flips_per_bird": round(total_flips / birds.n, 2),
            "median_flip_lag_ticks": statistics.median(flip_lags) if flip_lags else None,
            "backward_draws_above_20": backward_above_20,
        },
        "fish_threat": {
            "peak_scared_simultaneous": max_scared_at_once,
            "total_unique_scared": len(ever_scared),
            "depth_delta_at_1_4s_px": round(depth_delta_14, 2),
            "recovery_y_delta_at_5_0s_px": round(recovery_y_50, 2),
            "recovery_2d_dist_at_5_0s_px": round(recovery_2d_50, 2),
        },
        "spatial_grid_max_error_px": max_grid_err,
    }

    checks = {
        "separation_keeps_birds_apart": min_pair > 1.0,
        "off_switch_collapses_flock": min_pair_off < 0.5,
        "min_speed_enforced": min_spd >= 24.99,
        "mean_speed_in_band": 95.0 <= results["birds"]["mean_speed_px_s"] <= 125.0,
        "four_turns_in_12s": len(turn_speeds) == 4,
        "zero_backward_above_20": backward_above_20 == 0,
        "fish_scared_and_dived": len(ever_scared) >= 12 and depth_delta_14 >= 8.0,
        "fish_recovered_depth": recovery_y_50 <= 8.0,
        "spatial_grid_exact_match": max_grid_err < 1e-9,
    }
    results["checks"] = checks
    results["all_passed"] = all(checks.values())
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify 2D Boids benchmarks.")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--json", action="store_true", help="Output raw JSON only")
    args = parser.parse_args()

    res = run_benchmarks(seed=args.seed)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(json.dumps(res, indent=2))
        print("\nSTATUS:", "ALL PASSED" if res["all_passed"] else "SOME CHECKS FAILED")
    sys.exit(0 if res["all_passed"] else 1)


if __name__ == "__main__":
    main()
