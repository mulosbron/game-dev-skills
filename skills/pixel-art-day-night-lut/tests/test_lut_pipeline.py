"""Unit tests for the pixel-art day-night LUT pipeline."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

TOOLS_DIR = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS_DIR))

from lut_core import (  # noqa: E402
    DEFAULT_TRANSFORMS,
    build_index_image,
    build_lut_image,
    extract_palette,
    mean_oklab_chroma,
    oklab_to_rgb8,
    render_dark_overlay,
    render_lut_frame,
    rgb8_to_oklab,
    transform_rgb_oklab,
)


class TestLUTPipeline(unittest.TestCase):
    def setUp(self) -> None:
        # 8x8 synthetic hard-edged pixel art with 5 opaque colors + transparent pixels
        arr = np.zeros((8, 8, 4), dtype=np.uint8)
        arr[0:3, :, :] = [110, 175, 235, 255]  # sky
        arr[1, 2, :] = [112, 175, 235, 255]    # star (2 steps off sky)
        arr[3:6, :, :] = [88, 152, 74, 255]    # grass
        arr[6:8, 0:6, :] = [132, 126, 118, 255]  # stone
        arr[4:6, 3:5, :] = [24, 26, 34, 255]   # window glass (near-black by day)
        arr[6:8, 6:8, :] = [0, 0, 0, 0]        # transparent
        self.art = Image.fromarray(arr, mode="RGBA")
        self.row0 = extract_palette([self.art])
        self.overrides = {
            (112, 175, 235): {"night": (245, 248, 255)},
            (24, 26, 34): {"night": (255, 204, 96)},
        }
        self.lut = build_lut_image(self.row0, overrides=self.overrides)

    def test_oklab_roundtrip(self) -> None:
        for rgb in [(0, 0, 0), (255, 255, 255), (110, 175, 235), (88, 152, 74), (255, 204, 96)]:
            L, a, b = rgb8_to_oklab(rgb)
            back = oklab_to_rgb8(L, a, b)
            for c1, c2 in zip(rgb, back):
                self.assertLessEqual(abs(c1 - c2), 1)

    def test_day_identity_and_zero_misses(self) -> None:
        idx, misses, _ = build_index_image(self.art, self.lut)
        self.assertEqual(misses, 0)
        f0 = render_lut_frame(idx, self.lut, 0.0)
        self.assertTrue(np.array_equal(np.asarray(self.art), np.asarray(f0)))

    def test_three_step_miss_snapping_and_clear_preserved(self) -> None:
        mut = np.asarray(self.art).copy()
        mut[3, 0, 0] = 91  # +3 steps from grass (88, 152, 74)
        idx_orig, _, _ = build_index_image(self.art, self.lut)
        idx_mut, misses, _ = build_index_image(Image.fromarray(mut, mode="RGBA"), self.lut)
        self.assertEqual(misses, 1)
        self.assertEqual(np.asarray(idx_mut)[3, 0, 0], np.asarray(idx_orig)[3, 0, 0])
        self.assertEqual(np.asarray(idx_mut)[7, 7, 3], 0)

    def test_wraparound_and_negative_time(self) -> None:
        idx, _, _ = build_index_image(self.art, self.lut)
        f0 = np.asarray(render_lut_frame(idx, self.lut, 0.0))
        f5 = np.asarray(render_lut_frame(idx, self.lut, 5.0))
        self.assertTrue(np.array_equal(f0, f5))

        f25 = np.asarray(render_lut_frame(idx, self.lut, 2.5))
        f75 = np.asarray(render_lut_frame(idx, self.lut, 7.5))
        self.assertTrue(np.array_equal(f25, f75))

        f_neg = np.asarray(render_lut_frame(idx, self.lut, -0.5))
        f_45 = np.asarray(render_lut_frame(idx, self.lut, 4.5))
        self.assertTrue(np.array_equal(f_neg, f_45))

    def test_modulate_scaling(self) -> None:
        idx, _, _ = build_index_image(self.art, self.lut)
        f_night = np.asarray(render_lut_frame(idx, self.lut, 3.0), dtype=np.int16)
        f_half = np.asarray(
            render_lut_frame(idx, self.lut, 3.0, modulate=(0.5, 0.5, 0.5, 1.0)),
            dtype=np.int16,
        )
        opaque = f_night[..., 3] > 0
        expected = np.rint(f_night[..., :3] * 0.5).astype(np.int16)
        self.assertLessEqual(int(np.max(np.abs(f_half[opaque, :3] - expected[opaque]))), 1)

    def test_lut_night_retains_more_chroma_than_overlay(self) -> None:
        idx, _, _ = build_index_image(self.art, self.lut)
        f_night = render_lut_frame(idx, self.lut, 3.0)
        f_ov = render_dark_overlay(self.art, opacity=0.61)
        self.assertGreater(mean_oklab_chroma(f_night), mean_oklab_chroma(f_ov))

    def test_night_emissive_window_and_star(self) -> None:
        idx, _, _ = build_index_image(self.art, self.lut)
        f_night = np.asarray(render_lut_frame(idx, self.lut, 3.0))
        self.assertEqual(tuple(f_night[4, 3, :3].tolist()), (255, 204, 96))
        self.assertEqual(tuple(f_night[1, 2, :3].tolist()), (245, 248, 255))

    def test_ground_night_formula_darkens_and_cools(self) -> None:
        grass = (88, 152, 74)
        night_grass = transform_rgb_oklab(grass, DEFAULT_TRANSFORMS["night"])
        L_day, _, b_day = rgb8_to_oklab(grass)
        L_night, _, b_night = rgb8_to_oklab(night_grass)
        self.assertLess(L_night, L_day)
        self.assertLess(b_night, b_day)  # shifted toward blue (-b)


if __name__ == "__main__":
    unittest.main()
