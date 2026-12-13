"""Palette-index renderer for a looping, layered pixel-art pond."""

from dataclasses import dataclass
from math import ceil, sin, tau
from numbers import Integral
from typing import Callable

import numpy as np
from scipy import ndimage

LOOP = 5.0
DEFAULT_RAMP = np.array(
    [(29, 58, 68), (36, 80, 90), (46, 100, 104), (63, 132, 132), (93, 159, 166),
     (111, 179, 168), (196, 236, 226), (90, 147, 132), (44, 59, 54), (45, 82, 70)],
    dtype=np.uint8,
)
LUMA = np.array([0.30, 0.59, 0.11])


def phase(t: float, cycles: int, loop: float = LOOP) -> float:
    if not isinstance(cycles, Integral):
        raise ValueError("cycles must be an integer")
    return tau * cycles * (t % loop) / loop


def compute_dark_cut(sprites, percentile: float = 15.0) -> float:
    samples = [image[image[..., 3] > 0, :3] @ LUMA for image in sprites]
    samples = [sample for sample in samples if sample.size]
    return float(np.percentile(np.concatenate(samples), percentile)) if samples else 36.0


def build_ripple_frames() -> list[list[tuple[int, int]]]:
    frames = [[(-1, 0), (1, 0)]]
    for rx, ry in [(2, 1), (4, 2), (6, 3), (8, 4)]:
        points = set()
        for angle in np.arange(128) * tau / 128:
            x, y = round(rx * np.cos(angle)), round(ry * np.sin(angle))
            if rx < 6 or abs(y) >= ry / 2:
                points.add((x, y))
        frames.append(sorted(points))
    return frames


@dataclass(frozen=True)
class LayerFlags:
    depth: bool = True
    sky: bool = True
    reflections: bool = True
    edges: bool = True
    back_bank: bool = True
    life: bool = True
    damp_ground: bool = True
    overlay_pads_and_leaves: bool = True

    @classmethod
    def all_off(cls):
        return cls(**dict.fromkeys(cls.__dataclass_fields__, False))


@dataclass(frozen=True)
class TreeInstance:
    x0: int
    base_y: int
    sprite_fn: Callable[[float], np.ndarray]


class PondWaterEngine:
    def __init__(
        self, ground, water, filled, lily_pad_mask=None, ramp=DEFAULT_RAMP,
        loop=LOOP, seed=42, trees=(), dark_cut=None,
    ):
        self.ground = np.asarray(ground, dtype=np.uint8).copy()
        self.water = np.asarray(water, dtype=bool).copy()
        self.filled = np.asarray(filled, dtype=bool).copy()
        self.ramp = np.asarray(ramp, dtype=np.uint8).copy()
        self.lilies = (
            np.zeros_like(self.water) if lily_pad_mask is None
            else np.asarray(lily_pad_mask, dtype=bool).copy()
        )
        if (self.water.ndim != 2 or self.ground.shape != (*self.water.shape, 3)
                or self.filled.shape != self.water.shape or self.lilies.shape != self.water.shape):
            raise ValueError("ground and pond masks must have matching dimensions")
        if (not self.water.any() or np.any(self.water & ~self.filled)
                or np.any(self.lilies & (~self.filled | self.water))):
            raise ValueError("water and lily holes must lie inside the pond silhouette")
        if self.ramp.shape != (10, 3) or not np.isfinite(loop) or loop <= 0:
            raise ValueError("expected a ten-color RGB palette and positive loop duration")
        self.H, self.W = self.water.shape
        self.loop = loop
        self.trees = tuple(trees)
        self.dark_cut = (
            compute_dark_cut(tree.sprite_fn(0) for tree in self.trees)
            if dark_cut is None else dark_cut
        )
        self.y, self.x = np.indices(self.water.shape)
        self._bake_maps()
        self._seed_animation(seed)

    def _bake_maps(self):
        pond_y, pond_x = np.nonzero(self.filled)
        self.pond_top, self.pond_bottom = int(pond_y.min()), int(pond_y.max())
        self.pond_height = self.pond_bottom - self.pond_top + 1
        self.mid_y = float(np.median(pond_y))
        self.sky_row_1 = round(self.pond_height * 14 / 60)
        self.sky_row_2 = round(self.pond_height * 28 / 60)
        self.far_row = np.where(self.filled.any(axis=0), self.filled.argmax(axis=0), -1)
        self.row = np.where(self.filled, self.y - self.far_row, 0)
        self.back_cols = np.flatnonzero((self.far_row >= 0) & (self.far_row < self.mid_y))
        smooth = ndimage.gaussian_filter(self.filled.astype(float), 2.0, mode="constant")
        self.depth = self._distance_inside(smooth > 0.5)
        dry = np.pad(~self.filled, 2, constant_values=True)
        closed = ndimage.binary_closing(dry, structure=np.ones((5, 5)), border_value=1)
        self.lap_dist = np.rint(self._distance_inside(~closed[2:-2, 2:-2])).astype(int)
        self.along = 60 * np.arctan2((self.y - pond_y.mean()) * 2.2, self.x - pond_x.mean())

        solid = self.filled & ~self.water & ~self.lilies
        self.near_solid = (
            ndimage.distance_transform_edt(~solid) <= 2 if solid.any() else np.zeros_like(solid)
        )
        neighbors = np.ones((3, 3), dtype=bool)
        self.shallow = (
            self.water & ndimage.binary_dilation(~self.filled, neighbors, border_value=1)
            & (self.y > self.mid_y) & ~self.near_solid
        )
        self.damp = (
            ~self.filled & ndimage.binary_dilation(self.filled, neighbors)
            & (self.y > self.mid_y - 6)
        )
        self.contact = np.zeros_like(self.water)
        pieces, count = ndimage.label(solid, neighbors)
        for index in range(1, count + 1):
            piece = pieces == index
            rows = self.y[piece]
            self.contact |= ndimage.binary_dilation(piece, neighbors) & (
                self.y >= (rows.min() + rows.max()) / 2
            )
        self.contact &= self.water
        pads, count = ndimage.label(self.lilies)
        self.pads = [np.nonzero(pads == index) for index in range(1, count + 1)]

    @staticmethod
    def _distance_inside(mask):
        return ndimage.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1]

    def _seed_animation(self, seed):
        rng = np.random.default_rng(seed)
        water_points = np.argwhere(self.water)
        sky_points = np.argwhere(self.water & (self.row >= self.sky_row_2) & (self.depth >= 3))
        if not len(sky_points):
            sky_points = water_points
        glint_rows = rng.choice(len(sky_points), 20, replace=len(sky_points) < 20)
        self.glints = [
            (int(x), int(y), float(start))
            for (y, x), start in zip(sky_points[glint_rows], rng.uniform(0, self.loop, 20))
        ]
        leaf_points = np.argwhere(self.water & (self.depth >= 5))
        if not len(leaf_points):
            leaf_points = water_points
        self.leaves = [(int(x), int(y), start * self.loop)
                       for (y, x), start in zip(leaf_points[rng.integers(len(leaf_points), size=2)],
                                               (0.04, 0.51))]
        y, x = water_points[rng.integers(len(water_points))]
        self.ripples = [(int(x), int(y), self.loop * 0.21)]
        self.ripples.extend((x, y, start + 1.2) for x, y, start in self.leaves)
        self.ripple_frames = build_ripple_frames()

    def _reflect(self, tones, t, wave):
        for tree in self.trees:
            sprite = tree.sprite_fn(t)
            height, width = sprite.shape[:2]
            center = tree.x0 + width // 2
            if not 0 <= center < self.W or tree.base_y > self.far_row[center]:
                continue
            for row in range(min(ceil(height * 0.55), self.H - tree.base_y)):
                y = tree.base_y + row
                if y < 0:
                    continue
                width_px = int(row >= 3) + int(row >= 30)
                offset = round(width_px * sin(y * 0.75 - wave))
                scanline = sprite[height - 1 - int(row / 0.55)]
                source = np.flatnonzero(scanline[:, 3])
                dest = tree.x0 + offset + source
                inside = (dest >= 0) & (dest < self.W)
                source, dest = source[inside], dest[inside]
                luma = scanline[source, :3] @ LUMA
                reflected = np.select([luma < self.dark_cut, luma < 110], [0, 1], default=2)
                tones[y, dest] = np.minimum(tones[y, dest], reflected)

    def _bank(self, tones, wave, drift):
        cols = self.back_cols
        rows = self.far_row[cols]
        tones[rows, cols] = 0
        for k in (1, 2, 3, 4, 6):
            y = rows + k
            dx = np.rint(np.sin(y * 0.45 - wave)).astype(int) if k >= 4 else 0
            x = cols + dx
            valid = (rows >= k) & (y < self.H) & (x >= 0) & (x < self.W)
            color = self.ground[rows[valid] - k, cols[valid]].astype(float)
            tones[y[valid], x[valid]] = np.select(
                [color @ LUMA < 36, color[:, 1] > color[:, 0] + 12], [0, 9], default=8
            )
        for k in range(2, 6):
            y = rows + k
            bright = np.sin(cols * 0.6 - drift + k * 1.7) + 0.6 * np.sin(cols * 0.23 + k - drift)
            valid = (y < self.H) & (bright > 0.95)
            location = y[valid], cols[valid]
            prev = tones[location]
            tones[location] = np.select([prev == 9, (prev == 0) | (prev == 8)], [0, 1], default=prev)

    def _water_pixel(self, x, y):
        return 0 <= y < self.H and 0 <= x < self.W and self.water[y, x]

    def _life(self, tones, t, drift):
        for x, y, start in self.ripples:
            stage = int(((t - start) % self.loop) / 0.2)
            if stage < len(self.ripple_frames):
                for dx, dy in self.ripple_frames[stage]:
                    if self._water_pixel(x + dx, y + dy):
                        tones[y + dy, x + dx] = 6 if stage < 3 else 5
        glint_shapes = [(0,), (-1, 0, 1), (-2, -1, 0, 1, 2), (-2, -1, 1, 2), (-2, 2)]
        for x, y, start in self.glints:
            age = (t - start) % self.loop
            if age < 0.6:
                for dx in glint_shapes[min(4, int(age / 0.12))]:
                    if self._water_pixel(x + dx, y):
                        tones[y, x + dx] = 6 if not dx else 5
        for index, (y, x) in enumerate(self.pads):
            shadow_y = y + 1 + int(sin(drift + 1.7 * index) > 0.4)
            valid = shadow_y < self.H
            tones[shadow_y[valid], x[valid]] = 0

    def render_tone_buffer(self, t, flags=LayerFlags()):
        t = round(t % self.loop, 12) % self.loop
        wave, drift = phase(t, 2, self.loop), phase(t, 1, self.loop)
        tones = np.full(self.water.shape, 2, dtype=np.uint8)
        if flags.depth:
            tones[self.depth > 7] = 1
            tones[self.depth < 3] = 3
        if flags.sky:
            tones[(self.depth >= 3) & (self.row >= self.sky_row_1)] = 3
            tones[(self.depth >= 3) & (self.row >= self.sky_row_2)] = 4
        if flags.reflections:
            self._reflect(tones, t, wave)
        if flags.edges:
            tones[self.shallow & (tones >= 3)] = 7
            ring = 3 if sin(wave) > 0.35 else 2
            dash = np.sin(self.along * 0.55 - wave) + 0.6 * np.sin(self.along * 0.23 + 1.3 - drift)
            tones[(self.lap_dist == ring) & (dash > 0.55) & (tones >= 2) & ~self.near_solid] = 5
            contact = np.sin(self.x * 0.9 + self.y * 0.4 - wave) > 0.3
            tones[self.contact & contact & (tones >= 1)] = 5
        if flags.back_bank:
            self._bank(tones, wave, drift)
        if flags.life:
            self._life(tones, t, drift)
        return tones

    def render_frame(self, t, flags=LayerFlags()):
        t = round(t % self.loop, 12) % self.loop
        drift = phase(t, 1, self.loop)
        tones = self.render_tone_buffer(t, flags)
        frame = self.ground.copy()
        frame[self.water] = self.ramp[tones[self.water]]
        if flags.damp_ground:
            frame[self.damp] = np.rint(self.ground[self.damp] * 0.82).astype(np.uint8)
        if flags.back_bank:
            x = self.back_cols
            y = self.far_row[x] - 1
            creep = np.sin(x * 0.35 - drift) + 0.5 * np.sin(x * 0.13 + 1 - drift)
            valid = (y >= 0) & (creep > 0.6)
            frame[y[valid], x[valid]] = self.ramp[0]
        if flags.overlay_pads_and_leaves:
            self._overlay(frame, tones, t, drift)
        return frame

    def _overlay(self, frame, tones, t, drift):
        for index, (y, x) in enumerate(self.pads):
            if sin(drift + 1.7 * index) > 0.4:
                frame[y, x] = self.ramp[tones[y, x]]
                valid = y + 1 < self.H
                frame[y[valid] + 1, x[valid]] = self.ground[y[valid], x[valid]]
        for x, y, start in self.leaves:
            age = (t - start) % self.loop
            if age < 1.2:
                y -= round((1 - age / 1.2) * 15)
                x -= round((1 - age / 1.2) * 4)
            elif age < 4.8:
                x += round(3 * min(age - 1.2, 3.0))
                if not self._water_pixel(x, y):
                    continue
                if self._water_pixel(x, y + 1):
                    frame[y + 1, x] = self.ramp[0]
                if age < 4.2 and self._water_pixel(x - 1, y):
                    frame[y, x - 1] = self.ramp[5]
            else:
                continue
            if 0 <= x < self.W and 0 <= y < self.H:
                frame[y, x] = (143, 118, 61) if age < 4.2 else self.ramp[2]


if __name__ == "__main__":
    from generate_demo_scene import main

    main()
