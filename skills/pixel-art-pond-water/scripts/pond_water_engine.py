#!/usr/bin/env python3
"""
Layered Pixel Art Pond Water Engine (6-Layer Tone-Indexed System).

Implements the full 6-layer tone-indexed pond water algorithm:
  1. Depth bands from smoothed shore distance transform
  2. Sky light gradient on the near half (rows below far shore)
  3. Tree & bush reflections (flipped, 55% squashed, 3 flat tones, whole-pixel line scroll)
  4. Shore edges (damp ground 82%, shallow water, smoothed lapping dashes, solid contact)
  5. Quiet back bank (dark contact, 6-row broken mirror, faint ripples, creeping waterline)
  6. Life (5-frame drop rings, 20 sky glints, falling/floating/sinking leaves, bobbing lily pads)

Zero alpha blending inside water: every water pixel holds an integer tone index (0..9)
until the single final palette lookup `RAMP[tone]`.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy import ndimage

TAU = 2.0 * math.pi
LOOP = 5.0  # seconds

# Default 10-tone palette (0-6 water dark->light, 7 shallow, 8 bank mud, 9 bank grass)
DEFAULT_RAMP = np.array(
    [
        [0x1D, 0x3A, 0x44],  # 0
        [0x24, 0x50, 0x5A],  # 1
        [0x2E, 0x64, 0x68],  # 2
        [0x3F, 0x84, 0x84],  # 3
        [0x5D, 0x9F, 0xA6],  # 4
        [0x6F, 0xB3, 0xA8],  # 5
        [0xC4, 0xEC, 0xE2],  # 6
        [0x5A, 0x93, 0x84],  # 7 shallow water over mud
        [0x2C, 0x3B, 0x36],  # 8 bank mud
        [0x2D, 0x52, 0x46],  # 9 bank grass
    ],
    dtype=np.uint8,
)

LUMA = np.array([0.3, 0.59, 0.11], dtype=np.float64)

# Glint lifecycle over 0.6 s: (until_fraction, [(dx, tone), ...])
GLINT_FRAMES: List[Tuple[float, List[Tuple[int, int]]]] = [
    (0.15, [(0, 6)]),
    (0.30, [(-1, 5), (0, 6), (1, 5)]),
    (0.65, [(-2, 5), (-1, 6), (0, 6), (1, 6), (2, 5)]),
    (0.85, [(-2, 5), (-1, 6), (1, 6), (2, 5)]),
    (1.00, [(-2, 5), (2, 5)]),
]

RIPPLE_RADII: List[Tuple[int, int]] = [(1, 0), (2, 1), (4, 2), (6, 3), (8, 4)]


def phase(t: float, cycles: int, loop: float = LOOP) -> float:
    """Angle for periodic motion running an integer number of cycles per loop."""
    if not isinstance(cycles, (int, np.integer)):
        raise ValueError(f"cycles must be a whole integer to avoid loop seams, got {cycles!r}")
    return TAU * int(cycles) * t / loop


def compute_dark_cut(sprites: Sequence[np.ndarray], percentile: float = 15.0) -> float:
    """Compute brightness threshold below which the darkest 15% of opaque tree/bush pixels fall."""
    samples: List[np.ndarray] = []
    for sp in sprites:
        if sp.ndim != 3 or sp.shape[2] < 4:
            raise ValueError("Each sprite must be an RGBA array of shape (H, W, 4).")
        opaque = sp[..., 3] > 0
        if np.any(opaque):
            lum = sp[..., :3].astype(np.float64) @ LUMA
            samples.append(lum[opaque])
    if not samples:
        return 60.0
    return float(np.percentile(np.concatenate(samples), percentile))


def shore_depth(filled: np.ndarray, sigma: float = 2.0, threshold: float = 0.5) -> np.ndarray:
    """Euclidean distance (px) from each pond pixel to the smoothed shore."""
    smooth = ndimage.gaussian_filter(filled.astype(np.float64), sigma) > threshold
    return ndimage.distance_transform_edt(smooth)


def build_ripple_frames() -> List[List[Tuple[int, int]]]:
    """Precompute pixel offsets (dx, dy) for the 5-frame expanding ellipse ripple."""
    frames: List[List[Tuple[int, int]]] = []
    for idx, (rx, ry) in enumerate(RIPPLE_RADII):
        if ry == 0:
            pts = [(dx, 0) for dx in range(-rx, rx + 1)]
        else:
            # Fill interior ellipse then extract 4-connected boundary ring pixels
            w, h = 2 * rx + 3, 2 * ry + 3
            cx, cy = rx + 1, ry + 1
            yy, xx = np.mgrid[0:h, 0:w]
            inside = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
            eroded = ndimage.binary_erosion(inside)
            ring = inside & ~eroded
            ys, xs = np.nonzero(ring)
            pts = []
            for y, x in zip(ys, xs):
                dx, dy = int(x - cx), int(y - cy)
                # Frames 4 and 5 (indices 3, 4) keep only top/bottom arcs: |dy| >= ry / 2
                if idx >= 3 and abs(dy) < ry / 2.0:
                    continue
                pts.append((dx, dy))
        frames.append(pts)
    return frames


@dataclass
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
    def all_off(cls) -> "LayerFlags":
        return cls(
            depth=False,
            sky=False,
            reflections=False,
            edges=False,
            back_bank=False,
            life=False,
            damp_ground=False,
            overlay_pads_and_leaves=False,
        )


@dataclass
class TreeInstance:
    """A tree or bush standing behind the pond."""

    x0: int
    base_y: int
    sprite_fn: Callable[[float], np.ndarray]  # returns RGBA (h, w, 4) for frame time t


@dataclass
class LeafEvent:
    """Falling -> floating -> sinking leaf on the 5 s loop."""

    land_x: float
    land_y: float
    t0: float
    drift_dir: float = 1.0  # +1 right, -1 left
    color: Tuple[int, int, int] = (178, 122, 54)
    fall_height: float = 28.0


@dataclass
class PondWaterEngine:
    ground: np.ndarray  # RGB uint8 (H, W, 3)
    water: np.ndarray  # bool (H, W)
    filled: np.ndarray  # bool (H, W)
    lily_pad_mask: np.ndarray  # bool (H, W)
    ramp: np.ndarray = field(default_factory=lambda: DEFAULT_RAMP.copy())
    loop: float = LOOP
    seed: int = 42
    trees: List[TreeInstance] = field(default_factory=list)
    dark_cut: float = 64.0
    glints: List[Tuple[int, int, float]] = field(default_factory=list)
    drops: List[Tuple[int, int, float]] = field(default_factory=list)
    leaves: List[LeafEvent] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.H, self.W = self.water.shape
        self.yy, self.xx = np.mgrid[0 : self.H, 0 : self.W]
        self.depth = shore_depth(self.filled)

        # Far shore row per column & pond height metrics
        self.far_row = np.full(self.W, self.H, dtype=np.int32)
        pond_ys, pond_xs = np.nonzero(self.filled)
        if len(pond_ys) == 0:
            raise ValueError("Water mask is empty.")
        self.mid_y = float(np.median(pond_ys))
        self.pond_top = int(pond_ys.min())
        self.pond_bottom = int(pond_ys.max())
        self.pond_height = max(1, self.pond_bottom - self.pond_top + 1)

        # Scale sky rows proportionally to reference 60 px pond (14 and 28)
        self.sky_row_1 = max(1, round(self.pond_height * 14.0 / 60.0))
        self.sky_row_2 = max(self.sky_row_1 + 1, round(self.pond_height * 28.0 / 60.0))

        for x in range(self.W):
            ys = np.nonzero(self.filled[:, x])[0]
            if len(ys) > 0:
                self.far_row[x] = int(ys[0])

        self.row = np.maximum(0, self.yy - self.far_row[np.newaxis, :])
        self.back_cols = [x for x in range(self.W) if self.far_row[x] < self.mid_y]

        # Setup shore edges, solid obstacles, lily pads, and damp ground
        self._setup_edges()
        self._ripple_frames = build_ripple_frames()
        self._setup_life_defaults()

    def _setup_edges(self) -> None:
        things = self.filled & ~self.water
        self.solid = things & ~self.lily_pad_mask

        # Dilate solid by 2 px for exclusion zone
        solid_dist = ndimage.distance_transform_edt(~self.solid) if np.any(self.solid) else np.full((self.H, self.W), 999.0)
        self.near_solid = solid_dist <= 2.0

        # Dry pixels touching pond
        dry = ~self.filled
        touching_dry = ndimage.binary_dilation(dry) & self.water
        self.shallow = touching_dry & (self.yy > self.mid_y) & ~self.near_solid

        # Smoothed shore distance for lapping (5x5 morphological closing of dry area)
        closed_dry = ndimage.binary_closing(dry, structure=np.ones((5, 5), dtype=bool))
        self.lap_dist = np.round(ndimage.distance_transform_edt(~closed_dry)).astype(np.int32)

        # Angular coordinate around pond center
        pond_ys, pond_xs = np.nonzero(self.filled)
        cx, cy = float(pond_xs.mean()), float(pond_ys.mean())
        self.along = np.arctan2((self.yy - cy) * 2.2, self.xx - cx) * 60.0

        # Contact mask: water touching each solid piece at or below that piece's middle row
        self.contact = np.zeros((self.H, self.W), dtype=bool)
        if np.any(self.solid):
            labeled, n_comp = ndimage.label(self.solid)
            for comp_id in range(1, n_comp + 1):
                comp = labeled == comp_id
                cys = np.nonzero(comp)[0]
                comp_mid_y = float(np.median(cys))
                around = ndimage.binary_dilation(comp) & self.water & (self.yy >= comp_mid_y)
                self.contact |= around

        # Damp ground: dry pixels touching water with y > mid_y - 6
        self.damp = dry & ndimage.binary_dilation(self.water) & (self.yy > self.mid_y - 6)

        # Connected lily pad components
        self.lily_pads: List[Tuple[np.ndarray, np.ndarray]] = []
        if np.any(self.lily_pad_mask):
            labeled_pads, n_pads = ndimage.label(self.lily_pad_mask)
            for pid in range(1, n_pads + 1):
                ys, xs = np.nonzero(labeled_pads == pid)
                self.lily_pads.append((ys, xs))

    def _setup_life_defaults(self) -> None:
        rng = np.random.default_rng(self.seed)

        # 20 glints in sky zone (depth >= 3, row >= sky_row_1, away from solid)
        if not self.glints:
            sky_candidates = np.argwhere(self.water & (self.depth >= 3) & (self.row >= self.sky_row_1) & ~self.near_solid)
            if len(sky_candidates) > 0:
                chosen = rng.choice(len(sky_candidates), size=min(20, len(sky_candidates)), replace=False)
                for cidx in chosen:
                    gy, gx = sky_candidates[cidx]
                    self.glints.append((int(gx), int(gy), float(rng.uniform(0.0, self.loop))))

        # 2 leaves per loop + 1 standalone drop per loop
        open_water = np.argwhere(self.water & (self.depth >= 5) & ~self.near_solid)
        if not self.leaves and len(open_water) >= 2:
            chosen = rng.choice(len(open_water), size=2, replace=False)
            for i, cidx in enumerate(chosen):
                ly, lx = open_water[cidx]
                self.leaves.append(
                    LeafEvent(
                        land_x=float(lx),
                        land_y=float(ly),
                        t0=(i * 2.5 + 0.4) % self.loop,
                        drift_dir=1.0 if i % 2 == 0 else -1.0,
                    )
                )

        if not self.drops and len(open_water) >= 1:
            cidx = int(rng.integers(0, len(open_water)))
            dy, dx = open_water[cidx]
            self.drops.append((int(dx), int(dy), 1.3))

    @staticmethod
    def load_palette(path: str | Path) -> np.ndarray:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        tones = sorted(data["tones"], key=lambda item: item["index"])
        return np.array([item["rgb"] for item in tones], dtype=np.uint8)

    def _bank_tone(self, rgb: np.ndarray) -> int:
        lum = float(rgb @ LUMA)
        if lum < 36.0:
            return 0
        if float(rgb[1]) > float(rgb[0]) + 12.0:
            return 9
        return 8

    def pad_bob_offsets(self, t: float) -> List[Tuple[Tuple[np.ndarray, np.ndarray], int]]:
        out: List[Tuple[Tuple[np.ndarray, np.ndarray], int]] = []
        p1 = phase(t, 1, self.loop)
        for k, pad in enumerate(self.lily_pads):
            dy = 1 if math.sin(p1 + 1.7 * k) > 0.4 else 0
            out.append((pad, dy))
        return out

    def reflect_sprite(
        self,
        idx: np.ndarray,
        sprite: np.ndarray,
        x0: int,
        base_y: int,
        t: float,
        squash: float = 0.55,
    ) -> np.ndarray:
        """Draw a single tree/bush reflection into tone buffer `idx`."""
        flipped = sprite[::-1]
        lum = flipped[..., :3].astype(np.float64) @ LUMA
        p2 = phase(t, 2, self.loop)
        r = 0
        h_sp, w_sp = flipped.shape[:2]
        x_offsets = np.arange(w_sp, dtype=np.int32)
        while int(math.floor(r / squash)) < h_sp:
            src = int(math.floor(r / squash))
            y = base_y + r
            amp = 0 if r < 3 else (1 if r < 30 else 2)
            dx = round(amp * math.sin(y * 0.75 - p2))
            if 0 <= y < self.H:
                xs = x_offsets + x0 + dx
                ok = (xs >= 0) & (xs < self.W) & (flipped[src, :, 3] > 0)
                if np.any(ok):
                    xs_ok = xs[ok]
                    lr = lum[src, ok]
                    tone = np.where(lr < self.dark_cut, 0, np.where(lr < 110.0, 1, 2))
                    hit = self.water[y, xs_ok]
                    if np.any(hit):
                        idx[y, xs_ok[hit]] = np.minimum(idx[y, xs_ok[hit]], tone[hit])
            r += 1
        return idx

    def render_tone_buffer(self, t: float, flags: Optional[LayerFlags] = None) -> np.ndarray:
        """Compute the integer tone buffer (0..9) for all six water layers."""
        flags = flags or LayerFlags()

        # Baseline flat tone (tone 2) when depth is disabled
        if flags.depth:
            idx = np.where(self.depth > 7.0, 1, 2).astype(np.int32)
            idx[self.depth < 3.0] = 3
        else:
            idx = np.full((self.H, self.W), 2, dtype=np.int32)

        # Layer 2: Sky light on near half
        if flags.sky:
            inner = self.filled & (self.depth >= 3.0)
            idx[inner & (self.row >= self.sky_row_1)] = 3
            idx[inner & (self.row >= self.sky_row_2)] = 4

        # Layer 3: Tree & bush reflections
        if flags.reflections:
            for tree in self.trees:
                sp = tree.sprite_fn(t)
                center_x = min(max(tree.x0 + sp.shape[1] // 2, 0), self.W - 1)
                if tree.base_y <= self.far_row[center_x]:
                    self.reflect_sprite(idx, sp, tree.x0, tree.base_y, t)

        # Layer 4: Shore edges (shallow, lapping, contact)
        if flags.edges:
            idx[self.shallow & (idx >= 3)] = 7
            p1 = phase(t, 1, self.loop)
            p2 = phase(t, 2, self.loop)
            dash = (np.sin(self.along * 0.55 - p2) + 0.6 * np.sin(self.along * 0.23 + 1.3 - p1)) > 0.55
            ring = 3 if math.sin(p2) > 0.35 else 2
            lap = self.water & (self.lap_dist == ring) & dash & ~self.near_solid
            idx[lap & (idx >= 2)] = 5
            pulse = np.sin(self.xx * 0.9 + self.yy * 0.4 - p2) > 0.3
            idx[self.contact & pulse & (idx >= 1)] = 5

        # Layer 5: Quiet back bank mirror + faint ripples
        if flags.back_bank:
            p1 = phase(t, 1, self.loop)
            p2 = phase(t, 2, self.loop)
            for x in self.back_cols:
                top = int(self.far_row[x])
                if 0 <= top < self.H and self.water[top, x]:
                    idx[top, x] = 0
                for k in (1, 2, 3, 4, 6):
                    y = top + k
                    if y >= self.H or not self.water[y, x]:
                        continue
                    dx = round(math.sin(y * 0.45 - p2)) if k >= 4 else 0
                    sy = top - k
                    sx = min(max(x + dx, 0), self.W - 1)
                    if sy >= 0 and not self.filled[sy, sx]:
                        idx[y, x] = self._bank_tone(self.ground[sy, sx].astype(np.float64))
                for k in range(2, 6):
                    y = top + k
                    if y >= self.H or not self.water[y, x]:
                        continue
                    w = math.sin(x * 0.6 - p1 + k * 1.7) + 0.6 * math.sin(x * 0.23 + k - p1)
                    if w > 0.95 and idx[y, x] in (0, 8, 9):
                        idx[y, x] = 0 if idx[y, x] == 9 else 1

        # Layer 6: Life written into tone buffer (glints, ripples, leaf wake/shadow, pad shadows)
        if flags.life:
            def put(px: int, py: int, tone: int) -> None:
                if 0 <= py < self.H and 0 <= px < self.W and self.water[py, px]:
                    idx[py, px] = tone

            # Glints
            for gx, gy, t0 in self.glints:
                u = ((t - t0) % self.loop) / 0.6
                if u < 1.0:
                    for until, pts in GLINT_FRAMES:
                        if u < until:
                            for dx, tone in pts:
                                put(gx + dx, gy, tone)
                            break

            # Standalone drops + leaf landing drops
            all_drops: List[Tuple[int, int, float]] = list(self.drops)
            for leaf in self.leaves:
                all_drops.append((round(leaf.land_x), round(leaf.land_y), (leaf.t0 + 1.2) % self.loop))

            for rx, ry, t0 in all_drops:
                elapsed = (t - t0) % self.loop
                k = int(elapsed / 0.2)
                if 0 <= k < len(self._ripple_frames):
                    tone = 6 if k < 3 else 5
                    for dx, dy in self._ripple_frames[k]:
                        put(rx + dx, ry + dy, tone)

            # Floating leaf 1 px shadow under + tone-5 pixel behind
            for leaf in self.leaves:
                dt = (t - leaf.t0) % self.loop
                if 1.2 <= dt < 4.2:
                    float_t = dt - 1.2
                    lx = round(leaf.land_x + leaf.drift_dir * 3.0 * float_t)
                    ly = round(leaf.land_y)
                    put(lx, ly + 1, 0)
                    put(lx - int(math.copysign(1, leaf.drift_dir)), ly, 5)

            # Lily pad 1 px tone-0 shadow below bobbed pad
            for (ys, xs), dy in self.pad_bob_offsets(t):
                sy = ys + dy + 1
                ok = (sy >= 0) & (sy < self.H)
                sy_ok, xs_ok = sy[ok], xs[ok]
                w_ok = self.water[sy_ok, xs_ok]
                idx[sy_ok[w_ok], xs_ok[w_ok]] = 0

        return idx

    def render_frame(self, t: float, flags: Optional[LayerFlags] = None) -> np.ndarray:
        """Render a complete RGB uint8 frame (H, W, 3) at time `t` seconds."""
        flags = flags or LayerFlags()
        idx = self.render_tone_buffer(t, flags=flags)

        frame = self.ground.copy()

        # Damp ground (82% brightness on dry shore pixels)
        if flags.edges and flags.damp_ground:
            frame[self.damp] = np.clip(np.round(frame[self.damp].astype(np.float64) * 0.82), 0, 255).astype(np.uint8)

        # Single palette lookup for all water pixels (zero alpha blending)
        frame[self.water] = self.ramp[idx[self.water]]

        # Back bank waterline creep (1 px above far_row painted tone 0)
        if flags.back_bank:
            p1 = phase(t, 1, self.loop)
            for x in self.back_cols:
                y = int(self.far_row[x]) - 1
                if y >= 0:
                    val = math.sin(x * 0.35 - p1) + 0.5 * math.sin(x * 0.13 + 1.0 - p1)
                    if val > 0.6:
                        frame[y, x] = self.ramp[0]

        # Overlay bobbing lily pads and falling/floating/sinking leaves
        if flags.life and flags.overlay_pads_and_leaves:
            # Repaint original pad location with tone-2 water if pad bobbed down 1 px
            for (ys, xs), dy in self.pad_bob_offsets(t):
                if dy != 0:
                    frame[ys, xs] = self.ramp[np.clip(idx[ys, xs], 0, len(self.ramp) - 1)]
                ny = ys + dy
                ok = (ny >= 0) & (ny < self.H)
                frame[ny[ok], xs[ok]] = self.ground[ys[ok], xs[ok]]

            # Draw leaves (1.2 s fall, 3.0 s float at 3 px/s, 0.6 s sink)
            for leaf in self.leaves:
                dt = (t - leaf.t0) % self.loop
                if dt < 1.2:
                    frac = dt / 1.2
                    sway = round(math.sin(frac * math.pi * 2.0) * 3.0)
                    lx = round(leaf.land_x) + sway
                    ly = round(leaf.land_y - (1.0 - frac) * leaf.fall_height)
                    for dx in (0, 1):
                        if 0 <= ly < self.H and 0 <= lx + dx < self.W:
                            frame[ly, lx + dx] = leaf.color
                elif dt < 4.2:
                    float_t = dt - 1.2
                    lx = round(leaf.land_x + leaf.drift_dir * 3.0 * float_t)
                    ly = round(leaf.land_y)
                    for dx in (0, 1):
                        if 0 <= ly < self.H and 0 <= lx + dx < self.W and self.water[ly, lx + dx]:
                            frame[ly, lx + dx] = leaf.color
                elif dt < 4.8:
                    # Sinking phase: shrinks to 1 px darkened leaf
                    lx = round(leaf.land_x + leaf.drift_dir * 9.0)
                    ly = round(leaf.land_y)
                    if 0 <= ly < self.H and 0 <= lx < self.W and self.water[ly, lx]:
                        frame[ly, lx] = self.ramp[1]

        return frame
