#!/usr/bin/env python3
"""Automated verification suite covering all 13 behavioral & mathematical assertions
from the 2D see-through specification."""

import math
import unittest
from bayer_dither_simulator import (
    BAYER_4X4,
    cover_grid_points,
    is_behind,
    should_drop_pixel,
    step_amount,
)


class TestSeeThroughReference(unittest.TestCase):
    def test_depth_check(self):
        always_opaque = lambda x, y: True
        # Level with base or in front (y >= base_y): never on
        self.assertFalse(is_behind((50, 100), 100, always_opaque))
        self.assertFalse(is_behind((50, 101), 100, always_opaque))
        # 1 px behind base and covered: on
        self.assertTrue(is_behind((50, 99), 100, always_opaque))

    def test_bounding_box_transparent_stays_off(self):
        never_opaque = lambda x, y: False
        self.assertFalse(is_behind((50, 90), 100, never_opaque))

    def test_cover_grid_threshold_3_vs_2(self):
        pts = cover_grid_points((50, 90))
        self.assertEqual(len(pts), 12)
        first_two = set(pts[:2])
        first_three = set(pts[:3])
        self.assertFalse(is_behind((50, 90), 100, lambda x, y: (x, y) in first_two))
        self.assertTrue(is_behind((50, 90), 100, lambda x, y: (x, y) in first_three))

    def test_easing_60fps_timing(self):
        dt = 1.0 / 60.0
        amt = 0.0
        for frame in range(1, 13):
            amt = step_amount(amt, True, dt, ease_time=0.2)
            if frame == 6:
                self.assertAlmostEqual(amt, 0.5, places=6)
        self.assertAlmostEqual(amt, 1.0, places=6)

        for frame in range(1, 13):
            amt = step_amount(amt, False, dt, ease_time=0.2)
        self.assertAlmostEqual(amt, 0.0, places=6)

        # ease_time = 0 snaps in 1 frame
        self.assertEqual(step_amount(0.0, True, dt, ease_time=0.0), 1.0)
        self.assertEqual(step_amount(1.0, False, dt, ease_time=0.0), 0.0)

    def test_dither_radii(self):
        tx, ty = 50.0, 50.0
        for y in range(100):
            for x in range(100):
                d = math.hypot((x + 0.5) - tx, (y + 0.5) - ty)
                dropped = should_drop_pixel(x, y, tx, ty, amount=1.0, clear_radius=18.0, soft=16.0, keep=0.0)
                if d < 18.0:
                    self.assertTrue(dropped, f"Expected drop at d={d}")
                elif d > 34.0:
                    self.assertFalse(dropped, f"Expected solid at d={d}")

    def test_dithered_fade_keep_6_of_16(self):
        tx, ty = 50.0, 50.0
        for keep_val in (0.375, 0.4):
            kept = 0
            total = 0
            for y in range(44, 56):
                for x in range(44, 56):
                    d = math.hypot((x + 0.5) - tx, (y + 0.5) - ty)
                    if d < 18.0:
                        total += 1
                        dropped = should_drop_pixel(x, y, tx, ty, amount=1.0, clear_radius=18.0, soft=16.0, keep=keep_val)
                        bayer = BAYER_4X4[(y % 4) * 4 + (x % 4)]
                        if bayer < 6:
                            self.assertFalse(dropped, f"Bayer {bayer} should stay for keep={keep_val}")
                            kept += 1
                        else:
                            self.assertTrue(dropped, f"Bayer {bayer} should drop for keep={keep_val}")
            # 12x12 = 144 pixels = 9 full 4x4 blocks -> exactly 9 * 6 = 54 kept
            self.assertEqual(total, 144)
            self.assertEqual(kept, 54)

    def test_cutout_hard_edge(self):
        tx, ty = 50.0, 50.0
        for y in range(100):
            for x in range(100):
                d = math.hypot((x + 0.5) - tx, (y + 0.5) - ty)
                dropped = should_drop_pixel(x, y, tx, ty, amount=1.0, clear_radius=22.0, soft=0.0, keep=0.0)
                if d < 22.0:
                    self.assertTrue(dropped)
                elif d > 22.0:
                    self.assertFalse(dropped)

    def test_disabled_radius_zero_identity(self):
        tx, ty = 50.0, 50.0
        for keep_val in (0.0, 0.375):
            for y in range(40, 60):
                for x in range(40, 60):
                    self.assertFalse(
                        should_drop_pixel(x, y, tx, ty, amount=1.0, clear_radius=0.0, soft=0.0, keep=keep_val)
                    )


if __name__ == "__main__":
    unittest.main(verbosity=2)
