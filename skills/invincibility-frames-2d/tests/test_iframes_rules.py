#!/usr/bin/env python3
"""Automated verification suite for 2D Invincibility Frames rules."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "generic"))

from iframes_spec import (  # noqa: E402
    ALL_ACTIVE_LOOKS,
    IFramesController,
    JITTER_SEQ,
    Look,
    RAINBOW_COLORS,
    SHADER_FILL,
    SHADER_OFF,
    SHADER_RING,
    SHADER_TINT,
    SpriteState,
    is_outline_rgb,
)


class TestIFramesRules(unittest.TestCase):
    def test_tick_0_30_90_hit_rules(self) -> None:
        ctrl = IFramesController(look=Look.BLINK, duration_ticks=90, hit_stop_ticks=4)
        self.assertTrue(ctrl.hit(), "Hit on tick 0 must land")
        self.assertEqual(ctrl.k, 0)
        self.assertTrue(ctrl.paused, "Game must pause on tick 0 with 4-tick hit stop")

        for t in range(1, 90):
            ctrl.tick()
            self.assertEqual(ctrl.k, t)
            self.assertEqual(ctrl.paused, t < 4, f"Hit stop mismatch on tick {t}")
            if t == 30:
                self.assertFalse(ctrl.hit(), "Hit on tick 30 must be ignored")
                self.assertEqual(ctrl.k, 30, "Ignored hit must not restart timer")

        # Tick 90: advance timer before checking damage -> vulnerable again
        ctrl.tick()
        self.assertEqual(ctrl.k, -1)
        self.assertFalse(ctrl.is_invincible)
        self.assertTrue(ctrl.hit(), "Hit on tick 90 must land and start a new window")
        self.assertEqual(ctrl.k, 0)

    def test_state_restoration_on_tick_90_all_looks(self) -> None:
        custom_initial = SpriteState(
            visible=True,
            alpha=0.8,
            offset_x=3.0,
            offset_y=-2.0,
            scale_x=2.0,
            scale_y=2.0,
        )
        for lk in ALL_ACTIVE_LOOKS:
            with self.subTest(look=lk.value):
                ctrl = IFramesController(look=lk, initial_state=custom_initial)
                self.assertTrue(ctrl.hit())
                for _ in range(90):
                    ctrl.tick()
                self.assertEqual(ctrl.k, -1)
                self.assertEqual(ctrl.sprite.visible, custom_initial.visible)
                self.assertAlmostEqual(ctrl.sprite.alpha, custom_initial.alpha)
                self.assertAlmostEqual(ctrl.sprite.offset_x, custom_initial.offset_x)
                self.assertAlmostEqual(ctrl.sprite.offset_y, custom_initial.offset_y)
                self.assertAlmostEqual(ctrl.sprite.scale_x, custom_initial.scale_x)
                self.assertAlmostEqual(ctrl.sprite.scale_y, custom_initial.scale_y)
                self.assertEqual(ctrl.sprite.shader_mode, SHADER_OFF)
                self.assertEqual(ctrl.sprite.extras_front, [])
                self.assertEqual(ctrl.sprite.extras_back, [])

    def test_look_none_and_zero_duration(self) -> None:
        for kwargs in ({"look": Look.NONE, "duration_ticks": 90}, {"look": Look.BLINK, "duration_ticks": 0}):
            ctrl = IFramesController(**kwargs)
            for _ in range(5):
                self.assertTrue(ctrl.hit())
                self.assertFalse(ctrl.is_invincible)
                self.assertTrue(ctrl.sprite.visible)
                self.assertFalse(ctrl.paused)

    def test_outline_brightness_threshold(self) -> None:
        self.assertTrue(is_outline_rgb(30, 24, 38))
        self.assertTrue(is_outline_rgb(60, 60, 60))
        self.assertFalse(is_outline_rgb(240, 46, 46))

    def test_exact_look_math(self) -> None:
        # Blink: hidden when (k // 4) % 2 == 1
        c = IFramesController(look=Look.BLINK)
        c.hit()
        for k in range(90):
            if k > 0:
                c.tick()
            self.assertEqual(c.sprite.visible, (k // 4) % 2 == 0)

        # See-through: alpha * 0.45
        c = IFramesController(look=Look.SEE_THROUGH)
        c.hit()
        self.assertAlmostEqual(c.sprite.alpha, 0.45)

        # Fade: cos(2*pi*k/15)
        c = IFramesController(look=Look.FADE)
        c.hit()
        self.assertAlmostEqual(c.sprite.alpha, 1.0)
        for _ in range(7):
            c.tick()
        expected = 0.25 + 0.75 * (0.5 + 0.5 * math.cos(2 * math.pi * 7 / 15.0))
        self.assertAlmostEqual(c.sprite.alpha, expected)

        # Flash Red / White / Dark
        for lk, mode, rgb in (
            (Look.FLASH_RED, SHADER_TINT, (240, 46, 46, 255)),
            (Look.FLASH_WHITE, SHADER_FILL, (255, 255, 250, 255)),
            (Look.DARK, SHADER_FILL, (28, 22, 44, 255)),
        ):
            c = IFramesController(look=lk)
            c.hit()
            self.assertEqual(c.sprite.shader_mode, mode)
            self.assertEqual(c.sprite.shader_color, rgb)
            for _ in range(5):
                c.tick()
            self.assertEqual(c.sprite.shader_mode, SHADER_OFF)

        # Rainbow
        c = IFramesController(look=Look.RAINBOW)
        c.hit()
        for k in range(18):
            if k > 0:
                c.tick()
            self.assertEqual(c.sprite.shader_color[:3], RAINBOW_COLORS[(k // 3) % 6])

        # Jitter
        c = IFramesController(look=Look.JITTER)
        c.hit()
        for k in range(12):
            if k > 0:
                c.tick()
            self.assertEqual(c.sprite.offset_x, JITTER_SEQ[(k // 2) % 6])

        # Echo ring expands 1..6 over 12 ticks
        c = IFramesController(look=Look.ECHO)
        c.hit()
        for k in range(12):
            if k > 0:
                c.tick()
            self.assertEqual(c.sprite.shader_mode, SHADER_RING)
            self.assertEqual(c.sprite.shader_ring, 1 + (k % 12) // 2)

        # Bubble blinks in last 24 ticks (66..89)
        c = IFramesController(look=Look.BUBBLE, duration_ticks=90)
        c.hit()
        for k in range(90):
            if k > 0:
                c.tick()
            should_show = (k < 66) or ((k // 4) % 2 == 0)
            self.assertEqual(len(c.sprite.extras_front) == 1, should_show)

        # Sparkles always has 4 stars split between front and back
        c = IFramesController(look=Look.SPARKLES)
        c.hit()
        for k in range(48):
            if k > 0:
                c.tick()
            self.assertEqual(len(c.sprite.extras_front) + len(c.sprite.extras_back), 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
