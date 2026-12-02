#!/usr/bin/env python3
"""Unit tests verifying every assertion from the SpriteCook pixel-perfect guide."""

from pathlib import Path
import sys
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

from integer_scale import integer_scale
from pixel_size_checker import pixel_size


class TestIntegerScale(unittest.TestCase):
    def test_guide_reference_cases_384x216(self) -> None:
        self.assertEqual(integer_scale(1920, 1080, 384, 216), (5, 0, 0))
        self.assertEqual(integer_scale(2560, 1440, 384, 216), (6, 128, 72))
        self.assertEqual(integer_scale(1366, 768, 384, 216), (3, 107, 60))

    def test_window_smaller_than_base_never_below_1(self) -> None:
        scale, _, _ = integer_scale(300, 200, 384, 216)
        self.assertEqual(scale, 1)

    def test_320x180_exact_fits(self) -> None:
        self.assertEqual(integer_scale(1920, 1080, 320, 180), (6, 0, 0))
        self.assertEqual(integer_scale(2560, 1440, 320, 180), (8, 0, 0))
        self.assertEqual(integer_scale(3840, 2160, 320, 180), (12, 0, 0))


class TestPixelSize(unittest.TestCase):
    def _make_native_sprite(self) -> Image.Image:
        img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        px = img.load()
        # Draw a small asymmetric pixel-art pattern with 1-px features
        for x in range(1, 7):
            px[x, 2] = (34, 177, 76, 255)
        px[2, 3] = (255, 255, 255, 255)
        px[5, 3] = (255, 255, 255, 255)
        px[3, 5] = (200, 30, 30, 255)
        return img

    def test_native_sprite_is_1(self) -> None:
        sprite = self._make_native_sprite()
        self.assertEqual(pixel_size(sprite), 1)

    def test_upscaled_2x_nearest_is_2(self) -> None:
        sprite = self._make_native_sprite()
        up2 = sprite.resize((sprite.width * 2, sprite.height * 2), Image.Resampling.NEAREST)
        self.assertEqual(pixel_size(up2), 2)

    def test_upscaled_1_5x_nearest_is_1(self) -> None:
        sprite = self._make_native_sprite()
        up15 = sprite.resize((int(sprite.width * 1.5), int(sprite.height * 1.5)), Image.Resampling.NEAREST)
        self.assertEqual(pixel_size(up15), 1)


if __name__ == "__main__":
    unittest.main()
