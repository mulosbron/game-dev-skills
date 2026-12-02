#!/usr/bin/env python3
"""
tall_grass_simulator.py — Pixel-exact Python reference implementation of the
Godot 4.6 TallGrass & Wading algorithms.

Used for:
  - Cross-engine parity verification (matching Godot 4.6 pixel for pixel)
  - Headless unit/acceptance testing
  - Generating debug PNG/GIF previews of a grass patch
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Dict, Any, Tuple, Callable, Optional

import numpy as np


def _round_half_up(x: float) -> int:
    """Match GDScript `int(floor(x + 0.5))` rounding exactly."""
    return int(math.floor(x + 0.5))


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


@dataclass
class Tuft:
    x: int
    y: int
    art: List[np.ndarray]  # [normal, dark1, dark2], each (H, W, 4) uint8 RGBA
    edge: bool
    phase: float
    lean: float = 0.0
    vel: float = 0.0
    press: float = 0.0
    cover: float = 0.0
    touch: float = -9.0
    side: int = 0


class TallGrassSim:
    """Exact Python port of `tall_grass.gd`."""

    def __init__(self, tick_rate: int = 60) -> None:
        self.tick_rate = tick_rate
        self.feel_x = 12.0
        self.feel_back = 4.0
        self.feel_front = 10.0
        self.lean_px = 7.0
        self.front_x = 9.0
        self.front_lean_px = 2.0
        self.max_lean_px = 8.0
        self.spring_hz = 2.6
        self.damping = 0.22
        self.press_x = 7.0
        self.press_back = 10.0
        self.press_time = 0.12
        self.recover_time = 0.7
        self.press_squash = 0.67
        self.cover_time = 0.35
        self.cover_squash = 0.1
        self.shake_px = 1.3
        self.shake_speed = 55.0
        self.shake_time = 0.35
        self.touch_lean = 1.5
        self.touch_cooldown = 0.7
        self.sort_offset = 1
        self.enabled = True

        self.tufts: List[Tuft] = []
        self.on_touched: Optional[Callable[[Tuft], None]] = None

    def add_tuft(
        self,
        x: int,
        y: int,
        art: List[np.ndarray],
        edge: bool,
        phase: float,
        flip: bool = False,
    ) -> Tuft:
        images = [np.fliplr(a).copy() if flip else a.copy() for a in art]
        t = Tuft(x=x, y=y, art=images, edge=edge, phase=phase)
        self.tufts.append(t)
        return t

    def step(self, t: float, feet_x: float, feet_y: float) -> None:
        if not self.enabled:
            return
        dt = 1.0 / float(self.tick_rate)
        w = 2.0 * math.pi * self.spring_hz
        for f in self.tufts:
            dx = f.x - feet_x
            dy = f.y - feet_y
            target = 0.0
            if abs(dx) < self.feel_x and dy > -self.feel_back and dy < self.feel_front:
                if f.side == 0:
                    f.side = 1 if (dx > 0 or (dx == 0 and f.phase > 0.5)) else -1
                target = (
                    f.side
                    * self.lean_px
                    * min(1.0, (self.feel_x - abs(dx)) / 6.0)
                    * min(1.0, (self.feel_front - abs(dy - 3.0)) / 5.0)
                )
                if dy > -self.sort_offset and abs(dx) < self.front_x:
                    target = _clamp(target, -self.front_lean_px, self.front_lean_px)
                if abs(target) > self.touch_lean and (t - f.touch) > self.touch_cooldown:
                    f.touch = t
                    if self.on_touched:
                        self.on_touched(f)
                elif abs(target) > self.touch_lean:
                    f.touch = max(f.touch, t - 0.5)
            else:
                f.side = 0

            if abs(dx) < self.press_x and dy > -self.press_back and dy <= -self.sort_offset and not f.edge:
                f.press = min(1.0, f.press + dt / self.press_time)
            else:
                f.press = max(0.0, f.press - dt / self.recover_time)

            ddy = dy + self.sort_offset
            near = 0.0
            if ddy > 0:
                near = (
                    _clamp((11.0 - abs(dx)) / 3.0, 0.0, 1.0)
                    * _clamp((10.0 - ddy) / 3.0, 0.0, 1.0)
                    * min(1.0, ddy / 3.0)
                )
            f.cover += _clamp(near - f.cover, -dt / self.cover_time, dt / self.cover_time)

            acc = w * w * (target - f.lean) - 2.0 * self.damping * w * f.vel
            f.vel += acc * dt
            f.lean = _clamp(f.lean + f.vel * dt, -self.max_lean_px, self.max_lean_px)

    def tuft_image(self, f: Tuft, t: float) -> Tuple[np.ndarray, int]:
        """Returns (rgba_array, x_offset_relative_to_base)."""
        img = f.art[0]
        h, w, _ = img.shape
        if not self.enabled:
            return img, -(w // 2)

        age = t - f.touch
        shake = 0.0
        if age >= 0.0:
            shake = self.shake_px * math.sin(age * self.shake_speed + f.phase * 6.0) * max(0.0, 1.0 - age / self.shake_time)

        p = f.press
        src = f.art[2] if p > 0.6 else (f.art[1] if p > 0.3 else img)
        ease_p = p * p * (3.0 - 2.0 * p)
        nh = max(1, _round_half_up(h * (1.0 - self.press_squash * ease_p) * (1.0 - self.cover_squash * f.cover)))

        if nh < h:
            squashed = np.zeros((nh, w, 4), dtype=np.uint8)
            for i in range(nh):
                row = 0 if nh == 1 else _round_half_up(i * (h - 1) / float(nh - 1))
                squashed[i] = src[row]
            src = squashed

        lean = f.lean + shake
        sh = src.shape[0]
        if abs(lean) < 0.5:
            return src, -(w // 2)

        pad = int(math.ceil(abs(lean))) + 1
        out = np.zeros((sh, w + 2 * pad, 4), dtype=np.uint8)
        for r in range(sh):
            k = ((sh - 1 - r) / float(sh - 1)) ** 1.6 if sh > 1 else 0.0
            s = _round_half_up(lean * k)
            out[r, pad + s : pad + s + w] = src[r]
        return out, -(w // 2) - pad


def wade(
    frame: np.ndarray,
    fx: int,
    fy: int,
    grass: TallGrassSim,
    t: float,
    tip_show: int = 2,
    max_hide: int = 13,
    smooth_columns: int = 5,
    min_piece: int = 12,
) -> Tuple[np.ndarray, List[int]]:
    """Exact Python port of `wading.gd`."""
    n = frame.shape[1]
    if not grass.enabled:
        return frame.copy(), [n] * n

    ox = fx - n // 2
    oy = fy - n

    # 1. Front grass cover mask
    cover = np.zeros((n, n), dtype=bool)
    for f in grass.tufts:
        if f.y <= fy - grass.sort_offset:
            continue
        img, x_off = grass.tuft_image(f, t)
        ih, iw, _ = img.shape
        x0 = f.x + x_off - ox
        y0 = f.y - ih - oy
        for r in range(ih):
            yy = y0 + r
            if yy < 0 or yy >= n:
                continue
            for c in range(iw):
                xx = x0 + c
                if 0 <= xx < n and img[r, c, 3] > 0:
                    cover[yy, xx] = True

    # 2. Per-column cut 2 px below top of front grass
    cuts: List[int] = []
    for c in range(n):
        ys = np.where(cover[:, c])[0]
        cuts.append(int(ys[0]) + tip_show if len(ys) > 0 else n)

    # 3. 5-column min smoothing with mirrored edges
    half = smooth_columns // 2
    smooth: List[int] = []
    for c in range(n):
        best = n
        for k in range(-half, half + 1):
            j = c + k
            if j < 0:
                j = -j - 1
            elif j >= n:
                j = 2 * n - j - 1
            best = min(best, cuts[j])
        smooth.append(best)

    # 4. Clamp to max_hide rows above lowest opaque pixel
    opaque_rows = np.where(np.any(frame[:, :, 3] > 0, axis=1))[0]
    bottom = int(opaque_rows[-1]) if len(opaque_rows) > 0 else n - 1
    floor_cut = bottom + 1 - max_hide
    for c in range(n):
        smooth[c] = max(smooth[c], floor_cut)

    out = frame.copy()
    for c in range(n):
        if smooth[c] < n:
            out[smooth[c] : n, c] = 0

    # 5. Remove 8-connected crumbs smaller than min_piece
    seen = np.zeros((n, n), dtype=bool)
    for y in range(n):
        for x in range(n):
            if seen[y, x] or out[y, x, 3] == 0:
                continue
            stack = [(x, y)]
            piece = []
            seen[y, x] = True
            while stack:
                px, py = stack.pop()
                piece.append((px, py))
                for yy in range(py - 1, py + 2):
                    if yy < 0 or yy >= n:
                        continue
                    for xx in range(px - 1, px + 2):
                        if 0 <= xx < n and not seen[yy, xx] and out[yy, xx, 3] > 0:
                            seen[yy, xx] = True
                            stack.append((xx, yy))
            if len(piece) < min_piece:
                for px, py in piece:
                    out[py, px] = 0

    return out, smooth


def make_dummy_tuft_art(w: int = 16, h: int = 18) -> List[np.ndarray]:
    """Generate a synthetic 16x18 tuft [normal, dark1, dark2] with solid lower 10 rows for testing."""
    normal = np.zeros((h, w, 4), dtype=np.uint8)
    # Lower 10 rows solid
    normal[h - 10 : h, 1 : w - 1] = [76, 150, 58, 255]
    # Blades above
    for bx in (2, 5, 8, 11, 13):
        normal[1 : h - 10, bx : bx + 2] = [96, 178, 68, 255]
    dark1 = normal.copy()
    dark1[:, :, :3] = (dark1[:, :, :3] * 0.76).astype(np.uint8)
    dark2 = normal.copy()
    dark2[:, :, :3] = (dark2[:, :, :3] * 0.58).astype(np.uint8)
    return [normal, dark1, dark2]
