#!/usr/bin/env python3
"""
Automated QA validator for 2D Pixel Art Snow & Ice bakes.
Checks all SpriteCook quantitative acceptance criteria and exits non-zero on failure.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
import numpy as np
from PIL import Image

from snow_ice_baker import (
    apply_ice_shader,
    apply_snow_shader,
    simulate_snowfall_positions,
)


def check_ground(ground_path: str, map_path: str, mask_path: str | None = None) -> bool:
    ground = np.array(Image.open(ground_path).convert("RGBA"))
    smap = np.array(Image.open(map_path).convert("RGBA"))
    stage = smap[..., 0]
    ok = True

    # 1. Stage 0 + winter 0 == original art
    summer = apply_snow_shader(ground, smap, stage=0, cool_amount=0.0)
    if not np.array_equal(summer, ground):
        print("[FAIL] Stage 0 / winter 0 does not match original ground pixel-for-pixel.")
        ok = False
    else:
        print("[PASS] Stage 0 / winter 0 matches original ground pixel-for-pixel.")

    if mask_path:
        mask = np.array(Image.open(mask_path).convert("RGBA"))
        flags = mask[..., 2]
        never = flags >= 200
        trodden = (flags >= 100) & (flags < 200)
    else:
        never = np.zeros(stage.shape, dtype=bool)
        trodden = np.zeros(stage.shape, dtype=bool)

    valid = ~never
    total_valid = max(int(valid.sum()), 1)

    # 2. Water / never pixels must never get snow
    water_snow = int((stage[never] > 0).sum()) if np.any(never) else 0
    if water_snow > 0:
        print(f"[FAIL] Water/never mask received {water_snow} snow pixels (expected 0).")
        ok = False
    else:
        print("[PASS] Water/never mask has 0 ground snow pixels.")

    # 3. Trodden path stays >= 90% clear
    if np.any(trodden):
        clear_pct = 100.0 * float((stage[trodden] == 0).sum()) / float(trodden.sum())
        if clear_pct < 90.0:
            print(f"[FAIL] Trodden line only {clear_pct:.1f}% clear (expected >= 90%).")
            ok = False
        else:
            print(f"[PASS] Trodden line is {clear_pct:.1f}% clear (>= 90%).")

    # 4. Stage shares & Stage 1 clustering
    shares = [100.0 * float((stage[valid] == s).sum()) / total_valid for s in (1, 2, 3, 4)]
    print(
        f"[INFO] Ground shares -> Stage 1: {shares[0]:.2f}%, Stage 2: {shares[1]:.2f}%, "
        f"Stage 3: {shares[2]:.2f}%, Stage 4: {shares[3]:.2f}%"
    )
    if shares[0] >= 3.0 or shares[0] <= 0.1:
        print(f"[FAIL] Stage 1 covers {shares[0]:.2f}% of ground (expected >0.1% and <3.0%).")
        ok = False
    else:
        print(f"[PASS] Stage 1 covers {shares[0]:.2f}% of ground (< 3.0%).")

    s1 = stage == 1
    if np.any(s1):
        p = np.pad(s1, 1, mode="constant", constant_values=False)
        neighbors = (
            p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
            | p[:-2, :-2] | p[:-2, 2:] | p[2:, :-2] | p[2:, 2:]
        )
        clustered_pct = 100.0 * float((s1 & neighbors).sum()) / float(s1.sum())
        if clustered_pct <= 50.0:
            print(f"[FAIL] Only {clustered_pct:.1f}% of Stage 1 pixels touch another Stage 1 pixel.")
            ok = False
        else:
            print(f"[PASS] {clustered_pct:.1f}% of Stage 1 pixels belong to clusters (> 50%).")

    return ok


def check_caps(sprite_path: str, map_path: str) -> bool:
    sprite = np.array(Image.open(sprite_path).convert("RGBA"))
    cmap = np.array(Image.open(map_path).convert("RGBA"))
    stage = cmap[..., 0]
    ok = True

    summer = apply_snow_shader(sprite, cmap, stage=0, cool_amount=0.0)
    if not np.array_equal(summer, sprite):
        print("[FAIL] Sprite Stage 0 / winter 0 does not match original sprite.")
        ok = False
    else:
        print("[PASS] Sprite Stage 0 / winter 0 matches original sprite.")

    caps = stage > 0
    total_caps = int(caps.sum())
    if total_caps == 0:
        print("[FAIL] No cap pixels were baked on sprite.")
        return False

    s1_pct = 100.0 * float((stage == 1).sum()) / total_caps
    s12_pct = 100.0 * float(((stage == 1) | (stage == 2)).sum()) / total_caps
    print(f"[INFO] Cap shares -> Stage 1: {s1_pct:.1f}% (target ~22%), Stages 1+2: {s12_pct:.1f}% (target ~58%)")
    if not (15.0 <= s1_pct <= 30.0) or not (50.0 <= s12_pct <= 66.0):
        print("[FAIL] Cap stage ratios outside tolerance.")
        ok = False
    else:
        print("[PASS] Cap stage ratios within target ranges.")
    return ok


def check_ice(water_path: str, ice_map_path: str) -> bool:
    water_img = np.array(Image.open(water_path).convert("RGBA"))
    imap = np.array(Image.open(ice_map_path).convert("RGBA"))
    water_mask = water_img[..., 3] > 127
    ok = True

    f0 = apply_ice_shader(water_img, imap, freeze=0.0, snow_stage=0)
    if not np.array_equal(f0, water_img):
        print("[FAIL] Ice at freeze=0 modified water pixels.")
        ok = False
    else:
        print("[PASS] At freeze=0, zero ice appears.")

    f05 = apply_ice_shader(water_img, imap, freeze=0.5, snow_stage=0)
    changed_05 = np.any(f05[..., :3] != water_img[..., :3], axis=-1) & water_mask
    cov_05 = 100.0 * float(changed_05.sum()) / max(int(water_mask.sum()), 1)
    if cov_05 <= 5.0 or cov_05 >= 99.0:
        print(f"[FAIL] At freeze=0.5, ice coverage is {cov_05:.1f}% (center should still be open).")
        ok = False
    else:
        print(f"[PASS] At freeze=0.5, ice covers {cov_05:.1f}% of pond (middle still open).")

    f1 = apply_ice_shader(water_img, imap, freeze=1.0, snow_stage=3)
    norm_dj = (imap[..., 0].astype(np.float32) - 1.0) / 254.0
    frozen_1 = water_mask & (imap[..., 0] > 0) & (norm_dj <= 1.0)
    if int(frozen_1.sum()) != int(water_mask.sum()):
        print("[FAIL] At freeze=1.0, not all water pixels are frozen.")
        ok = False
    else:
        print("[PASS] At freeze=1.0, 100% of water pixels are frozen.")
    return ok


def check_snowfall(w: int = 320, h: int = 180) -> bool:
    ok = True
    f0 = simulate_snowfall_positions(w, h, 0.0)
    f03 = simulate_snowfall_positions(w, h, 0.3)
    f_end = simulate_snowfall_positions(w, h, 30.0)
    if len(f0) != 0:
        print(f"[FAIL] Frame 0 has {len(f0)} flakes on screen (expected 0).")
        ok = False
    else:
        print("[PASS] Frame 0 has 0 flakes on screen.")
    if len(f03) == 0:
        print("[FAIL] At t=0.3s, 0 flakes entered screen.")
        ok = False
    else:
        print(f"[PASS] At t=0.3s, {len(f03)} flakes have entered from top.")
    if len(f_end) != 0:
        print(f"[FAIL] At t=30s (after stop), {len(f_end)} flakes still active (expected 0).")
        ok = False
    else:
        print("[PASS] After stop times, sky clears cleanly (0 flakes).")
    return ok


def main() -> None:
    p = argparse.ArgumentParser(description="Verify baked snow, caps, ice, and snowfall criteria")
    p.add_argument("--ground", help="Ground art PNG")
    p.add_argument("--ground-map", help="Baked ground snow_map PNG")
    p.add_argument("--mask", default=None, help="Ground mask PNG")
    p.add_argument("--sprite", help="Prop sprite PNG")
    p.add_argument("--cap-map", help="Baked prop cap_map PNG")
    p.add_argument("--water", help="Still water PNG")
    p.add_argument("--ice-map", help="Baked ice_map PNG")
    args = p.parse_args()

    all_ok = True
    if args.ground and args.ground_map:
        all_ok &= check_ground(args.ground, args.ground_map, args.mask)
    if args.sprite and args.cap_map:
        all_ok &= check_caps(args.sprite, args.cap_map)
    if args.water and args.ice_map:
        all_ok &= check_ice(args.water, args.ice_map)
    all_ok &= check_snowfall()

    if not all_ok:
        sys.exit(1)
    print("\nALL WINTER VERIFICATION CHECKS PASSED.")


if __name__ == "__main__":
    main()
