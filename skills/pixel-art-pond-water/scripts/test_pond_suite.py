#!/usr/bin/env python3
"""Unit test suite verifying every specification invariant for the pond water engine."""

from __future__ import annotations

import math
import unittest

import numpy as np

from generate_demo_scene import build_demo_engine, make_pixel_tree
from pond_water_engine import LOOP, LayerFlags, PondWaterEngine, TreeInstance, build_ripple_frames, phase


class TestPondWaterSpec(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine, cls.ground = build_demo_engine(seed=42)

    def test_palette_purity_before_overlays(self) -> None:
        flags = LayerFlags(overlay_pads_and_leaves=False)
        frame = self.engine.render_frame(2.1, flags=flags)
        water_rgb = np.unique(frame[self.engine.water].reshape(-1, 3), axis=0)
        allowed = {tuple(int(c) for c in row) for row in self.engine.ramp}
        for rgb in water_rgb:
            self.assertIn(tuple(int(c) for c in rgb), allowed)

    def test_exact_loop_seam_with_raw_t(self) -> None:
        for t in (0.0, 0.37, 1.85, 3.62, 4.91):
            f_t = self.engine.render_frame(t)
            f_t_loop = self.engine.render_frame(t + LOOP)
            np.testing.assert_array_equal(f_t, f_t_loop)

    def test_fractional_cycles_rejected(self) -> None:
        with self.assertRaises(ValueError):
            phase(1.0, 2.3)  # type: ignore[arg-type]

    def test_depth_and_sky_bands(self) -> None:
        depth_only = self.engine.render_tone_buffer(
            0.0,
            flags=LayerFlags(depth=True, sky=False, reflections=False, edges=False, back_bank=False, life=False),
        )
        self.assertTrue(np.all(depth_only[self.engine.water & (self.engine.depth > 7.0)] == 1))
        self.assertTrue(np.all(depth_only[self.engine.water & (self.engine.depth < 3.0)] == 3))

        sky_on = self.engine.render_tone_buffer(
            0.0,
            flags=LayerFlags(depth=True, sky=True, reflections=False, edges=False, back_bank=False, life=False),
        )
        inner = self.engine.water & (self.engine.depth >= 3.0)
        self.assertTrue(np.all(sky_on[inner & (self.engine.row >= self.engine.sky_row_2)] == 4))

    def test_reflection_height_for_80px_sprite(self) -> None:
        sp = make_pixel_tree(80, 44)
        h, w = 96, 80
        water = np.zeros((h, w), dtype=bool)
        water[10:, 8:72] = True
        ground = np.full((h, w, 3), 120, dtype=np.uint8)
        tree = TreeInstance(x0=18, base_y=10, sprite_fn=lambda _t: sp)
        eng = PondWaterEngine(ground=ground, water=water, filled=water, trees=(tree,), dark_cut=40.0)
        tones = eng.render_tone_buffer(
            0.0,
            flags=LayerFlags(depth=False, sky=False, reflections=True, edges=False, back_bank=False, life=False),
        )
        reflected_rows = np.flatnonzero((tones < 2).any(axis=1))
        self.assertGreater(len(reflected_rows), 0)
        self.assertEqual(int(reflected_rows.min()), 10)
        self.assertLessEqual(int(reflected_rows.max()), 10 + 44 - 1)
        # Rows past base_y + ceil(80 * 0.55) = 54 must remain unreflected (tone 2)
        self.assertTrue(np.all(tones[10 + 44 :] == 2))

    def test_damp_ground_82_percent_and_outside_water(self) -> None:
        self.assertEqual(int(np.count_nonzero(self.engine.damp & self.engine.water)), 0)
        frame = self.engine.render_frame(0.0, flags=LayerFlags(back_bank=False, life=False))
        expected = np.clip(np.round(self.ground[self.engine.damp].astype(np.float64) * 0.82), 0, 255).astype(np.uint8)
        np.testing.assert_array_equal(frame[self.engine.damp], expected)

    def test_ripple_frames_count_and_arc_breakup(self) -> None:
        frames = build_ripple_frames()
        self.assertEqual(len(frames), 5)
        # Frames 4 and 5 (indices 3, 4) keep only |dy| >= ry / 2
        for dy_pt in frames[3]:
            self.assertGreaterEqual(abs(dy_pt[1]), 3 / 2.0)
        for dy_pt in frames[4]:
            self.assertGreaterEqual(abs(dy_pt[1]), 4 / 2.0)

    def test_all_layers_off_is_flat_tone_2(self) -> None:
        idx = self.engine.render_tone_buffer(1.0, flags=LayerFlags.all_off())
        self.assertEqual(np.unique(idx[self.engine.water]).tolist(), [2])


if __name__ == "__main__":
    unittest.main(verbosity=2)
