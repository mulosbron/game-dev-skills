#!/usr/bin/env python3
"""Run the 6-point acceptance verification suite on an art PNG + palette_lut.png."""

from __future__ import annotations

import argparse

import numpy as np
from PIL import Image

from lut_core import build_index_image, extract_palette, render_lut_frame


def _find_isolated_pixel(art_arr: np.ndarray, lut_arr: np.ndarray, opaque_mask: np.ndarray) -> tuple[int, int]:
    """Find an opaque pixel whose Row-0 color is well-separated (>6 RGB steps) from other palette colors."""
    row0 = lut_arr[0, :, :3].astype(np.int32)
    isolated_colors: set[tuple[int, int, int]] = set()
    for i in range(len(row0)):
        if len(row0) == 1:
            isolated_colors.add(tuple(int(v) for v in row0[i]))
            continue
        diffs = row0 - row0[i]
        dists = np.sum(diffs * diffs, axis=1)
        dists[i] = 10**9
        if int(np.min(dists)) > 36:  # > 6 RGB steps away from every other entry
            isolated_colors.add(tuple(int(v) for v in row0[i]))

    ys, xs = np.nonzero(opaque_mask)
    for y, x in zip(ys.tolist(), xs.tolist()):
        rgb = (int(art_arr[y, x, 0]), int(art_arr[y, x, 1]), int(art_arr[y, x, 2]))
        if rgb in isolated_colors:
            return y, x
    return int(ys[0]), int(xs[0])


def verify(art_path: str, lut_path: str) -> bool:
    art = Image.open(art_path).convert("RGBA")
    lut = Image.open(lut_path).convert("RGBA")
    rows = lut.height
    row0_count = lut.width

    ok = True

    def check(name: str, passed: bool, detail: str) -> None:
        nonlocal ok
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}: {detail}")
        if not passed:
            ok = False

    # 1. time_of_day = 0 reproduces day art bit-for-bit with 0 misses
    idx, misses, _ = build_index_image(art, lut)
    frame0 = render_lut_frame(idx, lut, 0.0)
    art_arr = np.asarray(art, dtype=np.uint8)
    lut_arr = np.asarray(lut, dtype=np.uint8)
    f0_arr = np.asarray(frame0, dtype=np.uint8)
    opaque = art_arr[..., 3] > 0
    exact_opaque = bool(np.array_equal(art_arr[opaque], f0_arr[opaque]))
    exact_clear = bool(np.all(f0_arr[~opaque, 3] == 0))
    check(
        "1. Day identity & 0 misses",
        misses == 0 and exact_opaque and exact_clear,
        f"misses={misses}, opaque_exact={exact_opaque}, clear_exact={exact_clear}",
    )

    # 2. Test pixel shifted 3 steps off its color counts as 1 miss and gets that color's column
    mut_arr = art_arr.copy()
    ty, tx = _find_isolated_pixel(art_arr, lut_arr, opaque)
    orig_col = int(np.asarray(idx, dtype=np.uint8)[ty, tx, 0])
    c0 = int(mut_arr[ty, tx, 0])
    mut_arr[ty, tx, 0] = c0 + 3 if c0 <= 252 else c0 - 3
    mut_idx, mut_misses, _ = build_index_image(Image.fromarray(mut_arr, mode="RGBA"), lut)
    got_col = int(np.asarray(mut_idx, dtype=np.uint8)[ty, tx, 0])
    check(
        "2. 3-step miss snapping",
        mut_misses == 1 and got_col == orig_col,
        f"pixel=({tx},{ty}), misses={mut_misses}, snapped_col={got_col}, expected_col={orig_col}",
    )

    # 3. Wrap-around & interpolation checks
    f_wrap = np.asarray(render_lut_frame(idx, lut, float(rows)), dtype=np.uint8)
    wrap_ok = bool(np.array_equal(f0_arr, f_wrap))
    f_25 = np.asarray(render_lut_frame(idx, lut, 2.5), dtype=np.uint8)
    f_75 = np.asarray(render_lut_frame(idx, lut, 2.5 + float(rows)), dtype=np.uint8)
    wrap_75_ok = bool(np.array_equal(f_25, f_75))

    f_neg = np.asarray(render_lut_frame(idx, lut, -0.5), dtype=np.uint8)
    f_last_half = np.asarray(render_lut_frame(idx, lut, rows - 0.5), dtype=np.uint8)
    neg_ok = bool(np.array_equal(f_neg, f_last_half))
    check(
        "3. Wrap-around & fractional blend",
        wrap_ok and wrap_75_ok and neg_ok,
        f"t={rows}==t=0 ({wrap_ok}), t={2.5+rows}==t=2.5 ({wrap_75_ok}), t=-0.5==t={rows-0.5} ({neg_ok})",
    )

    # 4. No frame shows more distinct colors than Row 0
    max_colors = 0
    for t in [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5]:
        fr = render_lut_frame(idx, lut, t)
        max_colors = max(max_colors, len(extract_palette([fr], sort_by_oklab=False)))
    check(
        "4. Distinct color cap",
        max_colors <= row0_count,
        f"max_frame_colors={max_colors} <= row0_colors={row0_count}",
    )

    # 5. Modulate (0.5, 0.5, 0.5) halves output within 1/255
    f_night = np.asarray(render_lut_frame(idx, lut, min(3.0, rows - 1.0)), dtype=np.int16)
    f_half = np.asarray(
        render_lut_frame(idx, lut, min(3.0, rows - 1.0), modulate=(0.5, 0.5, 0.5, 1.0)),
        dtype=np.int16,
    )
    expected_half = np.rint(f_night[..., :3] * 0.5).astype(np.int16)
    max_err = int(np.max(np.abs(f_half[opaque, :3] - expected_half[opaque])))
    check(
        "5. Vertex modulate (0.5, 0.5, 0.5)",
        max_err <= 1,
        f"max_channel_error={max_err}/255 (threshold <= 1)",
    )

    # 6. Original source image remains unmodified (bypass)
    reloaded = np.asarray(Image.open(art_path).convert("RGBA"), dtype=np.uint8)
    bypass_ok = bool(np.array_equal(art_arr, reloaded))
    check(
        "6. Non-destructive source / bypass",
        bypass_ok,
        "source art untouched on disk",
    )

    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify pixel-art LUT invariants.")
    parser.add_argument("art", help="Day-art PNG")
    parser.add_argument("lut", help="palette_lut.png")
    args = parser.parse_args()
    return 0 if verify(args.art, args.lut) else 1


if __name__ == "__main__":
    raise SystemExit(main())
