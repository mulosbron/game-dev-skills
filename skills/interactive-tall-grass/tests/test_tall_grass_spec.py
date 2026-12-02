#!/usr/bin/env python3
"""
test_tall_grass_spec.py — Automated verification suite for the Interactive Tall Grass
skillset, validating every deterministic benchmark from the specification plus all CLI tools.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from tall_grass_simulator import TallGrassSim, wade, make_dummy_tuft_art
from patch_layout_generator import generate_patch_layout
from param_scaler import scale_params


def _connected_components_8(mask: np.ndarray) -> list[int]:
    h, w = mask.shape
    seen = np.zeros((h, w), dtype=bool)
    sizes = []
    for y in range(h):
        for x in range(w):
            if seen[y, x] or not mask[y, x]:
                continue
            stack = [(x, y)]
            seen[y, x] = True
            count = 0
            while stack:
                px, py = stack.pop()
                count += 1
                for yy in range(py - 1, py + 2):
                    if yy < 0 or yy >= h:
                        continue
                    for xx in range(px - 1, px + 2):
                        if 0 <= xx < w and not seen[yy, xx] and mask[yy, xx]:
                            seen[yy, xx] = True
                            stack.append((xx, yy))
            sizes.append(count)
    return sizes


def _make_dummy_player(n: int = 32) -> np.ndarray:
    """32x32 player silhouette with head, torso, and two legs touching bottom row."""
    img = np.zeros((n, n, 4), dtype=np.uint8)
    img[2:12, 11:21] = [230, 120, 40, 255]   # head
    img[12:24, 10:22] = [210, 90, 30, 255]   # torso
    img[24:32, 11:15] = [160, 70, 25, 255]   # left leg
    img[24:32, 17:21] = [160, 70, 25, 255]   # right leg
    return img


class TestTallGrassSpec(unittest.TestCase):
    def test_spring_engage_and_release(self) -> None:
        g = TallGrassSim(tick_rate=60)
        f = g.add_tuft(7, -3, make_dummy_tuft_art(), edge=False, phase=0.5)
        dt = 1.0 / 60.0

        peak = 0.0
        peak_tick = 0
        for tick in range(1, 90):
            g.step(tick * dt, 0.0, 0.0)
            if f.lean > peak:
                peak = f.lean
                peak_tick = tick
            if tick >= 35:
                self.assertLessEqual(
                    abs(f.lean - 4.67), 0.5,
                    f"Tick {tick}: expected within 0.5 of 4.67, got {f.lean:.3f}"
                )

        self.assertEqual(peak_tick, 11, f"Expected peak on tick 11, got tick {peak_tick}")
        self.assertAlmostEqual(peak, 6.9, delta=0.15)

        min_lean = 0.0
        for tick in range(1, 90):
            g.step((90 + tick) * dt, 999.0, 999.0)
            min_lean = min(min_lean, f.lean)
            if tick >= 36:
                self.assertLessEqual(
                    abs(f.lean), 0.5,
                    f"Release tick {tick}: expected within 0.5 of 0, got {f.lean:.3f}"
                )

        self.assertAlmostEqual(min_lean, -2.3, delta=0.15)

    def test_trample_press_and_recovery(self) -> None:
        g = TallGrassSim(tick_rate=60)
        f = g.add_tuft(0, -3, make_dummy_tuft_art(), edge=False, phase=0.5)
        dt = 1.0 / 60.0

        for tick in range(1, 9):
            g.step(tick * dt, 0.0, 0.0)

        self.assertAlmostEqual(f.press, 1.0, places=5)
        img_flat, _ = g.tuft_image(f, 8 * dt)
        self.assertEqual(img_flat.shape[0], 6, "Expected flattened height 6 px on tick 8")

        for tick in range(1, 43):
            t = (8 + tick) * dt
            g.step(t, 999.0, 999.0)
            if tick == 37:
                img_rec, _ = g.tuft_image(f, t)
                self.assertEqual(img_rec.shape[0], 18, "Expected 18 px height again on tick 37")
            if tick == 42:
                self.assertAlmostEqual(f.press, 0.0, places=5)

    def test_edge_tuft_never_flattens(self) -> None:
        g = TallGrassSim(tick_rate=60)
        f = g.add_tuft(0, -3, make_dummy_tuft_art(), edge=True, phase=0.5)
        dt = 1.0 / 60.0
        for tick in range(1, 20):
            g.step(tick * dt, 0.0, 0.0)
        self.assertEqual(f.press, 0.0)
        img, _ = g.tuft_image(f, 19 * dt)
        self.assertEqual(img.shape[0], 18)

    def test_wading_cut_limits_and_crumb_removal(self) -> None:
        layout = generate_patch_layout(width=120, height=72, shape="oval", seed=42)
        g = TallGrassSim(tick_rate=60)
        art = make_dummy_tuft_art()
        for t in layout["tufts"]:
            g.add_tuft(t["x"], t["y"], art, edge=t["edge"], phase=t["phase"], flip=t["flip"])

        player = _make_dummy_player(32)
        bottom_row = 31
        dt = 1.0 / 60.0

        # Walk down through the middle of the patch
        for step_i in range(1, 100):
            t_sec = step_i * dt
            fx = 60
            fy = 12 + int(step_i * 0.5)
            g.step(t_sec, float(fx), float(fy))
            out, cuts = wade(player, fx, fy, g, t_sec)

            # No column cut higher than bottom_row + 1 - 13
            for c, cut in enumerate(cuts):
                self.assertGreaterEqual(cut, bottom_row + 1 - 13, f"Col {c} cut {cut} exceeded 13 rows")

            # No 8-connected piece under 12 pixels remains
            comp_sizes = _connected_components_8(out[:, :, 3] > 0)
            for sz in comp_sizes:
                self.assertGreaterEqual(sz, 12, f"Found crumb piece of size {sz} < 12")

    def test_master_toggle_off(self) -> None:
        g = TallGrassSim(tick_rate=60)
        g.enabled = False
        f = g.add_tuft(0, 2, make_dummy_tuft_art(), edge=False, phase=0.5)
        g.step(1.0 / 60.0, 0.0, 0.0)
        self.assertEqual(f.lean, 0.0)
        self.assertEqual(f.press, 0.0)

        player = _make_dummy_player(32)
        out, cuts = wade(player, 0, 0, g, 1.0 / 60.0)
        self.assertTrue(np.array_equal(out, player))
        self.assertEqual(cuts, [32] * 32)

    def test_cli_tools_end_to_end(self) -> None:
        # 1. param_scaler
        scaled = scale_params(48.0, 60)
        self.assertEqual(scaled["art_and_layout"]["tuft_width_px"], 24)
        self.assertEqual(scaled["art_and_layout"]["tuft_height_px"], 27)
        self.assertEqual(scaled["wading"]["min_piece"], 27)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # 2. tuft_palette_tool
            sample = Image.fromarray(make_dummy_tuft_art()[0], mode="RGBA")
            # Poke a hole in the lower 10 rows to test hole detection & fill
            sample.putpixel((8, 14), (0, 0, 0, 0))
            in_png = tmp_path / "tuft_0.png"
            sample.save(in_png)

            res = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "tuft_palette_tool.py"),
                    "--input", str(in_png),
                    "--output-dir", str(tmp_path / "out"),
                    "--solid-rows", "10",
                    "--fill-holes",
                ],
                capture_output=True, text=True, check=True,
            )
            reports = json.loads(res.stdout)
            self.assertEqual(reports[0]["interior_holes_found"], 1)
            self.assertEqual(reports[0]["holes_filled"], 1)
            self.assertTrue((tmp_path / "out" / "tuft_0_dark1.png").exists())
            self.assertTrue((tmp_path / "out" / "tuft_0_dark2.png").exists())

            # 3. patch_layout_generator
            layout_out = tmp_path / "layout.json"
            preview_out = tmp_path / "preview.png"
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "patch_layout_generator.py"),
                    "--width", "120", "--height", "72",
                    "--output", str(layout_out),
                    "--preview", str(preview_out),
                ],
                capture_output=True, text=True, check=True,
            )
            data = json.loads(layout_out.read_text(encoding="utf-8"))
            self.assertGreater(data["tuft_count"], 30)
            self.assertGreater(data["edge_count"], 0)
            self.assertTrue(preview_out.exists())


if __name__ == "__main__":
    unittest.main()
