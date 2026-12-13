"""Headless checks for the wind math and the sprite splitter.

    python skills/pixel-art-wind-trees/scripts/test_wind.py

The wind math lives in tools/wind_trees.py (a Python mirror of godot/wind.gd);
this file exercises it and builds a synthetic tree to test split_tree.py.
"""
from __future__ import annotations

import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))

import split_tree  # noqa: E402
import wind_trees as wt  # noqa: E402


def synthetic_oak(size: int = 48, seed: int = 3) -> np.ndarray:
    """Brown trunk, three green leaf balls with highlights and a dark outline."""
    rng = np.random.default_rng(seed)
    img = np.zeros((size, size, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:size, 0:size]
    trunk = (abs(xx - size // 2) <= 2) & (yy >= size // 2)
    img[trunk] = (110, 70, 35, 255)
    balls = [(14, 15, 9), (14, 33, 9), (24, 24, 10)]
    canopy = np.zeros((size, size), dtype=bool)
    for cy, cx, r in balls:
        d = np.hypot(yy - cy, xx - cx)
        inside = d <= r
        canopy |= inside
        shade = np.clip(1.0 - d / (r + 1), 0, 1)
        g = (70 + 130 * shade + rng.integers(0, 6, size=d.shape)).clip(0, 255)
        img[inside, 0] = (30 + 40 * shade[inside]).astype(np.uint8)
        img[inside, 1] = g[inside].astype(np.uint8)
        img[inside, 2] = (25 + 30 * shade[inside]).astype(np.uint8)
        img[inside, 3] = 255
    edge = canopy & ~(np.roll(canopy, 1, 0) & np.roll(canopy, -1, 0) & np.roll(canopy, 1, 1) & np.roll(canopy, -1, 1))
    img[edge] = (20, 30, 18, 255)
    return img


class WindMath(unittest.TestCase):
    def test_verify_suite_passes(self):
        res = wt.run_verify()
        failed = [k for k, v in res["checks"].items() if not v["ok"]]
        self.assertEqual(failed, [], res)

    def test_still_air_is_exactly_zero(self):
        for t in np.linspace(0, 20, 57):
            self.assertEqual(wt.clump_offset((33.0, 12.0), 1.0, float(t), 0.0, []), (0, 0))

    def test_offsets_are_integers_and_bounded(self):
        for i in range(400):
            dx, dy = wt.clump_offset((i * 1.7, 60.0), 1.0, i * 0.05, 0.0)
            self.assertIsInstance(dx, int)
            self.assertIsInstance(dy, int)
            self.assertLessEqual(abs(dx), 4)
            self.assertLessEqual(dy, 0)

    def test_pose_changes_at_most_ten_times_a_second(self):
        # Poses sampled on the 0.1 s POSE_TIME clock stay constant within each tick
        # and transition at most 10 times across a full 1.0 s gust window.
        tick = wt.POSE_TIME
        t_start = 0.8
        prev = None
        transitions = 0
        distinct_poses = set()
        for frame in range(60):
            t = t_start + frame / 60.0
            snapped = math.floor(t / tick) * tick
            pose = wt.clump_offset((20.0, 40.0), 1.0, snapped, 0.0)
            distinct_poses.add(pose)
            if prev is not None and pose != prev:
                transitions += 1
            prev = pose
        self.assertGreater(len(distinct_poses), 1, "Expected wind pose to change during active gust")
        self.assertLessEqual(transitions, 10)


class Splitter(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = Path(self.tmp.name) / "oak.png"
        self.img = synthetic_oak()
        Image.fromarray(self.img, "RGBA").save(self.src)

    def tearDown(self):
        self.tmp.cleanup()

    def load_layers(self, out: Path) -> dict:
        return {p.stem: np.array(Image.open(p).convert("RGBA")) for p in out.glob("*.png")}

    def test_split_finds_clumps_and_restacks_exactly(self):
        out = Path(self.tmp.name) / "layers"
        n = split_tree.split_tree(str(self.src), str(out), min_dist=5, min_size=25, trunk_part=0.4)
        self.assertGreaterEqual(n, 2)
        layers = self.load_layers(out)
        self.assertIn("trunk", layers)
        self.assertIn("inside", layers)
        self.assertEqual(sum(k.startswith("clump_") for k in layers), n)
        for layer in layers.values():
            self.assertEqual(layer.shape, self.img.shape)
        np.testing.assert_array_equal(split_tree.stack(layers), self.img)

    def test_clumps_do_not_overlap_and_trunk_stays_put(self):
        out = Path(self.tmp.name) / "layers"
        split_tree.split_tree(str(self.src), str(out))
        layers = self.load_layers(out)
        owners = np.zeros(self.img.shape[:2], dtype=int)
        for k, v in layers.items():
            if k.startswith("clump_"):
                owners += (v[..., 3] > 0).astype(int)
        self.assertLessEqual(int(owners.max()), 1)
        trunk_px = (self.img[..., 0] == 110) & (self.img[..., 1] == 70)
        self.assertTrue((layers["trunk"][trunk_px, 3] == 255).all())

    def test_inside_layer_is_darker_and_hidden_at_rest(self):
        out = Path(self.tmp.name) / "layers"
        split_tree.split_tree(str(self.src), str(out))
        layers = self.load_layers(out)
        inside = layers["inside"]
        on = inside[..., 3] > 0
        self.assertTrue(on.any())
        self.assertTrue((inside[on, 1] <= self.img[on, 1]).all())
        covered = np.zeros(on.shape, dtype=bool)
        for k, v in layers.items():
            if k.startswith("clump_"):
                covered |= v[..., 3] > 0
        self.assertTrue((covered[on]).all())


if __name__ == "__main__":
    unittest.main(verbosity=2)
