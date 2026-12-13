#!/usr/bin/env python3
"""Exact Python/NumPy reference implementation of all 8 pixel-art screen
transitions and the shared 84-tick state machine.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Optional, Tuple
import numpy as np

BAYER8 = np.array([
    [ 0, 32,  8, 40,  2, 34, 10, 42],
    [48, 16, 56, 24, 50, 18, 58, 26],
    [12, 44,  4, 36, 14, 46,  6, 38],
    [60, 28, 52, 20, 62, 30, 54, 22],
    [ 3, 35, 11, 43,  1, 33,  9, 41],
    [51, 19, 59, 27, 49, 17, 57, 25],
    [15, 47,  7, 39, 13, 45,  5, 37],
    [63, 31, 55, 23, 61, 29, 53, 21],
], dtype=np.float64)

STYLES = (
    "fade",
    "stepped_fade",
    "bayer_dither",
    "pixelate",
    "iris",
    "diagonal_wipe",
    "diamonds",
    "shutters",
)

PALETTE_SAFE_STYLES = (
    "bayer_dither",
    "pixelate",
    "iris",
    "diagonal_wipe",
    "diamonds",
    "shutters",
)


def apply_transition(
    frame_rgb: np.ndarray,
    style: str,
    progress: float,
    pixel_size: float = 1.0,
    reverse: bool = False,
    center: Tuple[float, float] = (0.5, 0.5),
    steps: int = 4,
    block: float = 2.0,
    step_size: float = 6.0,
    tile: float = 12.0,
    bar: float = 8.0,
) -> np.ndarray:
    """Apply a transition shader to an HxWx3 uint8 RGB frame."""
    if progress <= 0.0:
        return frame_rgb.copy()

    h, w, _ = frame_rgb.shape
    # FRAGCOORD.xy center of each screen pixel: 0.5, 1.5, ...
    ys = np.arange(h, dtype=np.float64)[:, None] + 0.5
    xs = np.arange(w, dtype=np.float64)[None, :] + 0.5
    size_x = w / pixel_size
    size_y = h / pixel_size

    if style == "fade":
        alpha = float(np.clip(progress, 0.0, 1.0))
        out = np.round(frame_rgb.astype(np.float64) * (1.0 - alpha))
        return np.clip(out, 0, 255).astype(np.uint8)

    if style == "stepped_fade":
        alpha = np.floor(progress * float(steps)) / float(steps)
        alpha = float(np.clip(alpha, 0.0, 1.0))
        out = np.round(frame_rgb.astype(np.float64) * (1.0 - alpha))
        return np.clip(out, 0, 255).astype(np.uint8)

    if style == "bayer_dither":
        bx = np.floor(xs / (pixel_size * block)).astype(np.int64) % 8
        by = np.floor(ys / (pixel_size * block)).astype(np.int64) % 8
        threshold = (BAYER8[by, bx] + 0.5) / 64.0
        mask = progress > threshold
        out = frame_rgb.copy()
        out[mask] = 0
        return out

    if style == "pixelate":
        k = np.floor(progress * 6.0)
        if k >= 5.0:
            return np.zeros_like(frame_rgb)
        b = 2.0 ** k
        px = np.floor(xs / pixel_size)
        py = np.floor(ys / pixel_size)
        src_x = np.minimum(np.floor(px / b) * b + np.floor(b * 0.5), size_x - 1.0) + 0.5
        src_y = np.minimum(np.floor(py / b) * b + np.floor(b * 0.5), size_y - 1.0) + 0.5
        ix = np.clip(np.floor(src_x * pixel_size).astype(np.int64), 0, w - 1)
        iy = np.clip(np.floor(src_y * pixel_size).astype(np.int64), 0, h - 1)
        return frame_rgb[iy, ix]

    if style == "iris":
        px = np.floor(xs / pixel_size) + 0.5
        py = np.floor(ys / pixel_size) + 0.5
        cx, cy = center[0] * size_x, center[1] * size_y
        corners = [(0.0, 0.0), (size_x, 0.0), (0.0, size_y), (size_x, size_y)]
        r_max = max(np.hypot(cx - kx, cy - ky) for kx, ky in corners)
        dist = np.hypot(px - cx, py - cy)
        mask = dist > (1.0 - progress) * r_max
        out = frame_rgb.copy()
        out[mask] = 0
        return out

    if style == "diagonal_wipe":
        px = np.floor(np.floor(xs / pixel_size) / step_size) * step_size
        py = np.floor(np.floor(ys / pixel_size) / step_size) * step_size
        wv = (px + py + step_size) / (size_x + size_y)
        mask = (wv > 1.0 - progress) if reverse else (wv < progress)
        out = frame_rgb.copy()
        out[mask] = 0
        return out

    if style == "diamonds":
        px = np.floor(xs / pixel_size) + 0.5
        py = np.floor(ys / pixel_size) + 0.5
        cell_x = np.floor(px / tile)
        cell_y = np.floor(py / tile)
        fx = (px - cell_x * tile) / tile - 0.5
        fy = (py - cell_y * tile) / tile - 0.5
        cells_x = np.ceil(size_x / tile)
        cells_y = np.ceil(size_y / tile)
        delay = (cell_x + cell_y) / max(cells_x + cells_y - 2.0, 1.0)
        mask = (np.abs(fx) + np.abs(fy)) < (progress * 2.0 - delay)
        out = frame_rgb.copy()
        out[mask] = 0
        return out

    if style == "shutters":
        y = np.floor(ys / pixel_size)
        mask = np.broadcast_to((y % bar) < (progress * bar), (h, w))
        out = frame_rgb.copy()
        out[mask] = 0
        return out

    raise ValueError(f"Unknown transition style: {style}")


@dataclass
class TransitionStateMachine:
    out_ticks: int = 33
    hold_ticks: int = 9
    in_ticks: int = 33
    wait_ticks: int = 9

    t: int = -1
    path: str = ""
    start_frame: int = -1
    paused: bool = False
    progress: float = 0.0
    reverse: bool = False
    cover_visible: bool = False
    current_scene: str = "courtyard.tscn"
    physics_frame: int = 0
    aim_events: int = 0

    def change_scene(self, path: str) -> bool:
        if self.t >= 0:
            return False
        self.path = path
        self.t = 0
        self.start_frame = self.physics_frame
        self.aim_events += 1
        self.paused = True
        return True

    def step(self, on_load: Optional[Callable[[str], None]] = None) -> None:
        if self.t < 0 or self.physics_frame == self.start_frame:
            return
        self.t += 1
        t_in = self.t - self.out_ticks - self.hold_ticks
        if self.t <= self.out_ticks:
            self._show(self.t / float(self.out_ticks), False)
        elif t_in <= 0:
            self._show(1.0, False)
            if self.t == self.out_ticks + 1:
                self.current_scene = self.path
                if on_load:
                    on_load(self.path)
        elif t_in <= self.in_ticks:
            if t_in == 1:
                self.aim_events += 1
            self._show(1.0 - t_in / float(self.in_ticks), True)
        elif t_in == self.in_ticks + self.wait_ticks:
            self.t = -1
            self._show(0.0, False)
            self.paused = False

    def _show(self, progress: float, reverse: bool) -> None:
        self.progress = progress
        self.reverse = reverse
        self.cover_visible = progress > 0.0
