#!/usr/bin/env python3
"""
2D Pixel Art Snow & Ice Baker CLI (SpriteCook method)

Bakes deterministic load-time lookup textures for:
  - Ground snow (4 stages, shelter/path/never mask, anisotropic clusters, rings, holes, specks)
  - Prop snow caps (3 stages, top edge + internal lit leaf clumps, outline preservation)
  - Pond ice (shoreline distance field, 5 ice tones, diagonal glare, 5 branching cracks, 3-stage drifts)
  - Preview frame renderer (winter cool light + hard stage switch + ice + 3-layer landing snowfall)

Dependencies: numpy, pillow (PIL)
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image

SNOW_PALETTE = np.array(
    [
        [0x54, 0x60, 0x88],  # #546088
        [0x80, 0x90, 0xBA],  # #8090ba
        [0xB8, 0xC6, 0xE4],  # #b8c6e4
        [0xE2, 0xE9, 0xF7],  # #e2e9f7
        [0xF8, 0xFA, 0xFF],  # #f8faff
    ],
    dtype=np.uint8,
)

ICE_PALETTE = np.array(
    [
        [0x42, 0x62, 0x80],  # #426280
        [0x68, 0x90, 0xAC],  # #6890ac
        [0x92, 0xBA, 0xCE],  # #92bace
        [0xBE, 0xDC, 0xE9],  # #bedce9
        [0xEA, 0xF6, 0xFB],  # #eaf6fb
    ],
    dtype=np.uint8,
)

SNOWFALL_LAYERS = [
    {"count": 150, "speed": 24.0, "size": 1, "color": (0xCD, 0xD6, 0xE8), "stop": 14.5},
    {"count": 105, "speed": 34.0, "size": 1, "color": (0xF0, 0xF4, 0xFC), "stop": 15.5},
    {"count": 40, "speed": 48.0, "size": 2, "color": (0xFF, 0xFF, 0xFF), "stop": 16.2},
]

BASE_AREA = 320 * 180  # 57,600 px


def hash2d_grid(h: int, w: int, seed: int = 0) -> np.ndarray:
    """Deterministic seeded hash of (x, y) returning float32 in [0, 1)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.uint32)
    s = np.uint32(seed & 0xFFFFFFFF)
    with np.errstate(over="ignore"):
        v = (xx * np.uint32(374761393) + yy * np.uint32(668265263) + s * np.uint32(1442695041))
        v = (v ^ (v >> np.uint32(13))) * np.uint32(1274126177)
        v = v ^ (v >> np.uint32(16))
    return (v.astype(np.float64) / 4294967296.0).astype(np.float32)


def box_blur(arr: np.ndarray, radius: int) -> np.ndarray:
    """Separable box blur with edge clamping (radius=1 -> 3x3, radius=2 -> 5x5)."""
    if radius <= 0:
        return arr.astype(np.float32, copy=True)
    k = 2 * radius + 1
    padded = np.pad(arr.astype(np.float32), ((0, 0), (radius, radius)), mode="edge")
    cs = np.cumsum(np.pad(padded, ((0, 0), (1, 0)), mode="constant"), axis=1)
    horiz = (cs[:, k:] - cs[:, :-k]) / float(k)

    padded_v = np.pad(horiz, ((radius, radius), (0, 0)), mode="edge")
    cs_v = np.cumsum(np.pad(padded_v, ((1, 0), (0, 0)), mode="constant"), axis=0)
    return ((cs_v[k:, :] - cs_v[:-k, :]) / float(k)).astype(np.float32)


def smooth_noise(h: int, w: int, radius: int, seed: int) -> np.ndarray:
    """Zero-mean, unit-std smoothed hash noise."""
    raw = hash2d_grid(h, w, seed) - 0.5
    sm = box_blur(raw, radius)
    std = float(np.std(sm))
    if std > 1e-6:
        sm = (sm - float(np.mean(sm))) / std
    return sm.astype(np.float32)


def luminance_25500(rgb: np.ndarray) -> np.ndarray:
    """Integer-weighted brightness: 30*R + 59*G + 11*B in [0, 25500]."""
    return (
        30.0 * rgb[..., 0].astype(np.float32)
        + 59.0 * rgb[..., 1].astype(np.float32)
        + 11.0 * rgb[..., 2].astype(np.float32)
    )


def _pick_weighted_seeds(
    weights: np.ndarray, count: int, rng: np.random.Generator
) -> Tuple[np.ndarray, np.ndarray]:
    flat = np.maximum(weights.ravel().astype(np.float64), 0.0)
    total = flat.sum()
    if total <= 0.0 or count <= 0:
        return np.empty(0, dtype=np.float32), np.empty(0, dtype=np.float32)
    probs = flat / total
    idx = rng.choice(flat.size, size=count, replace=True, p=probs)
    h, w = weights.shape
    ys, xs = np.divmod(idx, w)
    return xs.astype(np.float32), ys.astype(np.float32)


def _min_anisotropic_dist(
    h: int,
    w: int,
    xs: np.ndarray,
    ys: np.ndarray,
    r_min: float,
    r_max: float,
    rng: np.random.Generator,
    stretch_w: Tuple[float, float] = (0.55, 1.0),
    stretch_h: Tuple[float, float] = (0.85, 1.25),
) -> np.ndarray:
    dist = np.full((h, w), 1e6, dtype=np.float32)
    if xs.size == 0:
        return dist
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    radii = rng.uniform(r_min, r_max, size=xs.size).astype(np.float32)
    sw = rng.uniform(stretch_w[0], stretch_w[1], size=xs.size).astype(np.float32)
    sh = rng.uniform(stretch_h[0], stretch_h[1], size=xs.size).astype(np.float32)
    for i in range(xs.size):
        rx = max(radii[i] * sw[i], 0.25)
        ry = max(radii[i] * sh[i], 0.25)
        # Local bounding box optimization for speed (up to 6x radius covers 2.6x growth + ring)
        pad_x = int(math.ceil(rx * 6.0)) + 2
        pad_y = int(math.ceil(ry * 6.0)) + 2
        cx, cy = int(xs[i]), int(ys[i])
        x0, x1 = max(0, cx - pad_x), min(w, cx + pad_x + 1)
        y0, y1 = max(0, cy - pad_y), min(h, cy + pad_y + 1)
        dx = (xx[y0:y1, x0:x1] - xs[i]) / rx
        dy = (yy[y0:y1, x0:x1] - ys[i]) / ry
        d = np.sqrt(dx * dx + dy * dy)
        dist[y0:y1, x0:x1] = np.minimum(dist[y0:y1, x0:x1], d)
    return dist


def bake_ground(
    ground_rgba: np.ndarray, mask_rgba: np.ndarray | None = None, seed: int = 42
) -> np.ndarray:
    """
    Bake 4-stage ground snow lookup map.

    Mask channels (optional; defaults to open ground if None):
      R: canopy/shadow footprint (0..255 -> 0..1)
      G: path intensity (0..255 -> 0..1)
      B: flags (>=200: never [e.g., water], 100..199: clusters_only [trodden line], <100: normal)

    Returns RGBA uint8 image:
      R = snow stage (0=never, 1..4)
      G = snow palette tone index (0..4)
      B = 0
      A = 255
    """
    h, w = ground_rgba.shape[:2]
    rng = np.random.default_rng(seed)

    B_int = luminance_25500(ground_rgba)
    b = B_int / 100.0  # 0..255
    m = box_blur(b, 1)  # 3x3 mean

    # Central difference of m
    gx = np.zeros_like(m)
    gy = np.zeros_like(m)
    gx[:, 1:-1] = (m[:, 2:] - m[:, :-2]) * 0.5
    gy[1:-1, :] = (m[2:, :] - m[:-2, :]) * 0.5
    edge = np.clip(np.sqrt(gx * gx + gy * gy) / 20.0, 0.0, 1.0)
    tex = np.clip((b - m) / 25.0 + 0.5, 0.0, 1.0) * (1.0 - 0.8 * edge)
    darker = tex < 0.45

    if mask_rgba is not None:
        canopy = mask_rgba[..., 0].astype(np.float32) / 255.0
        path = mask_rgba[..., 1].astype(np.float32) / 255.0
        flags = mask_rgba[..., 2]
        never = flags >= 200
        clusters_only = (flags >= 100) & (flags < 200)
    else:
        canopy = np.zeros((h, w), dtype=np.float32)
        path = np.zeros((h, w), dtype=np.float32)
        never = np.zeros((h, w), dtype=bool)
        clusters_only = np.zeros((h, w), dtype=bool)

    valid = ~never
    p45 = float(np.percentile(b[valid], 45)) if np.any(valid) else 128.0
    dark_shelter = np.clip((p45 - b) / 40.0, 0.0, 1.0)
    shelter = np.clip(box_blur(canopy * 0.7 + dark_shelter, 2), 0.0, 1.0)

    noise = 0.28 * smooth_noise(h, w, 1, seed + 11) + 0.12 * smooth_noise(h, w, 2, seed + 23)

    open_mask = (~never) & (path < 0.3) & (edge < 0.7)
    open_weight = np.where(open_mask, (1.0 - shelter) ** 2 + 0.03, 0.0)
    wood_mask = (~never) & (shelter >= 0.5)
    wood_weight = np.where(wood_mask, 1.0, 0.0)

    area_scale = (h * w) / float(BASE_AREA)
    n_s1 = max(1, int(round(55 * area_scale)))
    n_s2 = max(1, int(round(90 * area_scale)))
    n_s2w = max(1, int(round(25 * area_scale)))
    n_s3w = max(1, int(round(70 * area_scale)))

    xs1, ys1 = _pick_weighted_seeds(open_weight, n_s1, rng)
    xs2, ys2 = _pick_weighted_seeds(open_weight, n_s2, rng)
    xs2w, ys2w = _pick_weighted_seeds(wood_weight, n_s2w, rng)
    xs3w, ys3w = _pick_weighted_seeds(wood_weight, n_s3w, rng)

    d1 = _min_anisotropic_dist(h, w, xs1, ys1, 0.7, 2.6, rng) + noise
    d2 = _min_anisotropic_dist(h, w, xs2, ys2, 0.8, 2.8, rng) + noise
    d2w = _min_anisotropic_dist(h, w, xs2w, ys2w, 0.6, 1.8, rng) + noise
    d3w = _min_anisotropic_dist(h, w, xs3w, ys3w, 1.0, 3.2, rng) + noise

    def blob(dn: np.ndarray, ring_chance: float, hole_chance: float, subseed: int):
        r_ring = hash2d_grid(h, w, seed + subseed)
        r_hole = hash2d_grid(h, w, seed + subseed + 100)
        core = dn <= 1.0
        ring = (dn > 1.0) & (dn < 1.9) & (r_ring < ring_chance * (1.9 - dn) / 0.9)
        holes = core & darker & (r_hole < hole_chance)
        return (core & (~holes)) | ring, holes

    s3_blob, holes3 = blob(np.minimum(np.minimum(d1 / 2.6, d2 / 1.9), d3w), 0.32, 0.15, 301)
    s3 = s3_blob | ((shelter < 0.45) & (path < 0.55))

    specks2 = open_mask & (hash2d_grid(h, w, seed + 402) < 0.012)
    s2_blob, holes2 = blob(np.minimum(np.minimum(d1 / 1.8, d2), d2w), 0.32, 0.22, 201)
    s2 = s2_blob | specks2

    specks1 = open_mask & (hash2d_grid(h, w, seed + 401) < 0.004)
    s1_blob, holes1 = blob(d1, 0.38, 0.22, 101)
    s1 = s1_blob | specks1

    stage = np.zeros((h, w), dtype=np.uint8)
    stage[s3] = 3
    stage[s2] = 2
    stage[s1] = 1

    # Holes of stage k move to stage k + 1
    stage[holes3 & (stage == 0)] = 4
    stage[holes2 & (stage != 1)] = np.where(stage[holes2 & (stage != 1)] == 0, 3, np.minimum(stage[holes2 & (stage != 1)], 3))
    stage[holes1 & (stage == 0)] = 2

    # Stage 4: everything else except never and clusters_only
    stage[(stage == 0) & (~never) & (~clusters_only)] = 4
    stage[never] = 0
    # Trodden path line (clusters_only): only keep snow from actual clusters if any, never fill stage 4;
    # keep >=90% clear by suppressing non-cluster fills on clusters_only
    stage[clusters_only & (~s1_blob) & (~s2_blob)] = 0

    # Snow tones from 5th and 97th percentile of valid ground brightness
    if np.any(valid):
        lo = float(np.percentile(B_int[valid], 5))
        hi = float(np.percentile(B_int[valid], 97))
    else:
        lo, hi = 0.0, 25500.0
    span = max(hi - lo, 1.0)
    tone = np.floor(np.clip((B_int - lo) / span * 5.0, 0.0, 4.999)).astype(np.uint8)

    out = np.zeros((h, w, 4), dtype=np.uint8)
    out[..., 0] = stage
    out[..., 1] = tone
    out[..., 3] = 255
    return out


def bake_caps(sprite_rgba: np.ndarray, depth: float = 4.5, seed: int = 42) -> np.ndarray:
    """
    Bake 3-stage snow caps for a transparent-background sprite.

    Depth defaults: 4.5 (big trees), 3.5 (thin trees), 3.0 (bushes/rocks), 2.0 (grass).
    Returns RGBA uint8 image: R = stage (0..3), G = tone (0..4), B = 0, A = sprite alpha.
    """
    h, w = sprite_rgba.shape[:2]
    alpha = sprite_rgba[..., 3]
    opaque = alpha > 127

    B_int = luminance_25500(sprite_rgba)
    b = B_int / 100.0

    if not np.any(opaque):
        out = np.zeros((h, w, 4), dtype=np.uint8)
        out[..., 3] = alpha
        return out

    b_vals = B_int[opaque]
    min_b, max_b = float(b_vals.min()), float(b_vals.max())
    lo = float(np.percentile(b_vals, 10))
    hi = float(np.percentile(b_vals, 95))
    bright_floor = min_b + 0.10 * (max_b - min_b)

    noise = smooth_noise(h, w, 1, seed + 501)
    # Normalize noise to [0, 1]
    noise01 = np.clip(noise * 0.25 + 0.5, 0.0, 1.0)

    depth_map = np.full((h, w), 999.0, dtype=np.float32)
    is_top_outline = np.zeros((h, w), dtype=bool)

    for x in range(w):
        cur_depth = 999.0
        for y in range(h):
            if not opaque[y, x]:
                cur_depth = 999.0
                continue
            prev_opaque = (y > 0) and opaque[y - 1, x]
            if not prev_opaque:
                # Top pixel of sprite: preserve dark outline, start surface right below
                is_top_outline[y, x] = True
                cur_depth = 0.0
                continue
            # Internal lit leaf clump: brightness rises > 28 (of 255) over 2 rows
            if y >= 2 and opaque[y - 2, x] and (b[y, x] - b[y - 2, x] > 28.0):
                cur_depth = 1.0
            else:
                cur_depth += 1.0
            depth_map[y, x] = cur_depth

    max_d = max(float(depth), 1.0)
    eligible = (
        opaque
        & (~is_top_outline)
        & (depth_map >= 1.0)
        & (depth_map <= min(max_d, 6.0))
        & (B_int >= bright_floor)
    )

    stage = np.zeros((h, w), dtype=np.uint8)
    if np.any(eligible):
        norm_b = np.clip((B_int - min_b) / max(max_b - min_b, 1.0), 0.0, 1.0)
        rank_score = (
            0.35 * (depth_map / max_d)
            + 0.25 * (1.0 - norm_b)
            + 0.40 * noise01
        )
        scores = rank_score[eligible]
        t1 = float(np.percentile(scores, 22))
        t2 = float(np.percentile(scores, 58))
        stage[eligible] = 3
        stage[eligible & (rank_score <= t2)] = 2
        stage[eligible & (rank_score <= t1)] = 1

    span = max(hi - lo, 1.0)
    tone = np.floor(np.clip((B_int - lo) / span * 5.0, 0.0, 4.999)).astype(np.uint8)

    out = np.zeros((h, w, 4), dtype=np.uint8)
    out[..., 0] = stage
    out[..., 1] = tone
    out[..., 3] = alpha
    return out


def _distance_to_non_water(water_mask: np.ndarray) -> np.ndarray:
    """Exact Euclidean distance transform to nearest False pixel using Chamfer/BFS + exact refinement."""
    h, w = water_mask.shape
    non_water = ~water_mask
    if not np.any(water_mask):
        return np.zeros((h, w), dtype=np.float32)
    if not np.any(non_water):
        return np.full((h, w), float(min(h, w)), dtype=np.float32)

    # Find shoreline boundary pixels (non-water pixels adjacent to water)
    padded = np.pad(water_mask, 1, mode="constant", constant_values=False)
    adj_water = (
        padded[:-2, 1:-1]
        | padded[2:, 1:-1]
        | padded[1:-1, :-2]
        | padded[1:-1, 2:]
        | padded[:-2, :-2]
        | padded[:-2, 2:]
        | padded[2:, :-2]
        | padded[2:, 2:]
    )
    shore_y, shore_x = np.nonzero(non_water & adj_water)
    wy, wx = np.nonzero(water_mask)

    # Chunked exact Euclidean distance (very fast for pixel-art resolutions)
    dists = np.full(wy.shape[0], 1e9, dtype=np.float32)
    chunk = 1024
    sx = shore_x.astype(np.float32)[None, :]
    sy = shore_y.astype(np.float32)[None, :]
    for i in range(0, wy.shape[0], chunk):
        dx = wx[i : i + chunk].astype(np.float32)[:, None] - sx
        dy = wy[i : i + chunk].astype(np.float32)[:, None] - sy
        dists[i : i + chunk] = np.sqrt(np.min(dx * dx + dy * dy, axis=1))

    out = np.zeros((h, w), dtype=np.float32)
    out[wy, wx] = dists
    return out


def bake_ice(still_water_rgba: np.ndarray, seed: int = 42) -> Tuple[np.ndarray, float]:
    """
    Bake shoreline distance field, ice tones, diagonal glare, 5 branching cracks, and 3-stage snow drifts.

    Input: still_water_rgba where alpha > 127 marks water pixels.
    Returns (ice_map_rgba, max_shore_distance):
      R = normalized jittered shore distance in 1..255 (0 = non-water), representing dj / (max_d + 3)
      G = bit-packed: bits 0..2 = ice tone (0..4), bits 3..4 = snow stage (0..3), bit 5 = glare (0/1)
      B = crack progress threshold 1..255 (0 = no crack)
      A = 255
    """
    h, w = still_water_rgba.shape[:2]
    rng = np.random.default_rng(seed + 777)
    water = still_water_rgba[..., 3] > 127

    d = _distance_to_non_water(water)
    max_d = float(d[water].max()) if np.any(water) else 1.0
    dj = np.maximum(d + 1.2 * smooth_noise(h, w, 2, seed + 701), 0.01)

    b = luminance_25500(still_water_rgba) / 100.0
    tone = np.minimum(np.clip(np.floor((b - 50.0) / 150.0 * 5.0), 0, 4) + 1, 4).astype(np.uint8)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    diag = (xx - 1.4 * yy) % 46.0
    diag2 = (xx - 1.4 * yy + 5.0) % 46.0
    glare = water & (d > 3.0) & ((diag < 1.5) | (diag2 < 0.8))

    # Snow on ice in 3 stages, shore first
    snow_stage = np.zeros((h, w), dtype=np.uint8)
    if np.any(water):
        sm7 = smooth_noise(h, w, 3, seed + 709)
        sm7_01 = np.clip(sm7 * 0.25 + 0.5, 0.0, 1.0)
        rnd = hash2d_grid(h, w, seed + 719)
        score = 0.55 * (d / max(max_d, 1.0)) + 0.40 * sm7_01 + 0.10 * rnd
        w_scores = score[water]
        p15, p42, p68 = np.percentile(w_scores, [15, 42, 68])
        snow_stage[water & (score <= p68)] = 3
        snow_stage[water & (score <= p42)] = 2
        snow_stage[water & (score <= p15)] = 1

    # 5 procedural cracks from random spots with d > 5
    crack_prog = np.zeros((h, w), dtype=np.uint8)
    deep_y, deep_x = np.nonzero(water & (d > 5.0))
    if deep_y.size > 0:
        for _ in range(5):
            idx = int(rng.integers(0, deep_y.size))
            cx, cy = float(deep_x[idx]), float(deep_y[idx])
            angle = float(rng.uniform(0.0, 2.0 * math.pi))
            steps = int(rng.integers(12, 26))
            path_pts: List[Tuple[int, int]] = []
            for s in range(steps):
                ix, iy = int(round(cx)), int(round(cy))
                if 0 <= ix < w and 0 <= iy < h and water[iy, ix]:
                    path_pts.append((ix, iy))
                # 12% chance of 3..6 step side branch at +-1.1 rad
                if rng.random() < 0.12:
                    b_ang = angle + (1.1 if rng.random() < 0.5 else -1.1)
                    bx, by = cx, cy
                    for _ in range(int(rng.integers(3, 7))):
                        bx += math.cos(b_ang)
                        by += 0.5 * math.sin(b_ang)
                        bix, biy = int(round(bx)), int(round(by))
                        if 0 <= bix < w and 0 <= biy < h and water[biy, bix]:
                            path_pts.append((bix, biy))
                angle += float(rng.uniform(-0.6, 0.6))
                cx += math.cos(angle)
                cy += 0.5 * math.sin(angle)

            n = max(len(path_pts), 1)
            for i, (px, py) in enumerate(path_pts):
                val = int(round(((i + 1) / float(n)) * 254.0)) + 1
                if crack_prog[py, px] == 0 or val < crack_prog[py, px]:
                    crack_prog[py, px] = np.uint8(min(val, 255))

    out = np.zeros((h, w, 4), dtype=np.uint8)
    norm_dj = np.clip(dj / (max_d + 3.0) * 254.0 + 1.0, 1.0, 255.0).astype(np.uint8)
    out[..., 0] = np.where(water, norm_dj, 0)
    out[..., 1] = np.where(
        water,
        (tone & 0x07) | ((snow_stage & 0x03) << 3) | (glare.astype(np.uint8) << 5),
        0,
    )
    out[..., 2] = crack_prog
    out[..., 3] = 255
    return out, max_d


def cool_color(rgb: np.ndarray, k: float) -> np.ndarray:
    """Apply SpriteCook winter cooling formula to RGB uint8 array."""
    if k <= 0.0:
        return rgb.copy()
    c = rgb.astype(np.float32) / 255.0
    grey = (c[..., 0] * 0.30 + c[..., 1] * 0.59 + c[..., 2] * 0.11)[..., None]
    tint = np.array([1.0 - 0.12 * k, 1.0 - 0.05 * k, 1.0 + 0.10 * k], dtype=np.float32)
    cooled = (c * (1.0 - 0.35 * k) + grey * (0.35 * k)) * tint
    return np.clip(np.round(cooled * 255.0), 0, 255).astype(np.uint8)


def apply_snow_shader(art_rgba: np.ndarray, snow_map: np.ndarray, stage: int, cool_amount: float) -> np.ndarray:
    """CPU reference equivalent of snow.gdshader."""
    out = art_rgba.copy()
    out[..., :3] = cool_color(art_rgba[..., :3], cool_amount)
    st = snow_map[..., 0]
    tone = np.clip(snow_map[..., 1], 0, 4)
    mask = (st > 0) & (st <= stage)
    out[mask, :3] = SNOW_PALETTE[tone[mask]]
    return out


def apply_ice_shader(
    still_water_rgba: np.ndarray, ice_map: np.ndarray, freeze: float, snow_stage: int
) -> np.ndarray:
    """CPU reference equivalent of ice.gdshader."""
    out = still_water_rgba.copy()
    if freeze <= 0.0:
        return out
    r = ice_map[..., 0]
    water = r > 0
    norm_dj = (r.astype(np.float32) - 1.0) / 254.0
    frozen = water & (norm_dj <= freeze)
    if not np.any(frozen):
        return out

    g = ice_map[..., 1]
    tone = np.clip(g & 0x07, 0, 4)
    ice_snow = (g >> 3) & 0x03
    glare = ((g >> 5) & 0x01) > 0
    crack_val = ice_map[..., 2]

    # Base ice color
    out[frozen, :3] = ICE_PALETTE[tone[frozen]]

    # Glare lines
    glare_mask = frozen & glare
    out[glare_mask, :3] = ICE_PALETTE[np.minimum(tone[glare_mask] + 1, 4)]

    # Snow drifts on ice
    drift_mask = frozen & (ice_snow > 0) & (ice_snow <= snow_stage)
    out[drift_mask, :3] = ICE_PALETTE[np.minimum(tone[drift_mask] + 1, 4)]

    # Advancing light rim next to open water
    if freeze < 0.999:
        rim = frozen & ((freeze - norm_dj) <= 0.04)
        out[rim, :3] = ICE_PALETTE[4]

    # Procedural cracks over last 20% of freeze
    if freeze > 0.8:
        crack_t = (freeze - 0.8) / 0.2
        crack_norm = (crack_val.astype(np.float32) - 1.0) / 254.0
        crack_mask = frozen & (crack_val > 0) & (crack_t >= crack_norm)
        out[crack_mask, :3] = ICE_PALETTE[0]

    return out


def simulate_snowfall_positions(
    w: int, h: int, t: float, seed: int = 42
) -> List[Tuple[int, int, int, Tuple[int, int, int]]]:
    """Return list of (x, y, size, rgb) flakes visible on screen at time t."""
    rng = np.random.default_rng(seed + 909)
    visible: List[Tuple[int, int, int, Tuple[int, int, int]]] = []
    for layer in SNOWFALL_LAYERS:
        count = layer["count"]
        base_speed = layer["speed"]
        size = layer["size"]
        color = layer["color"]
        base_stop = layer["stop"]
        for _ in range(count):
            speed = base_speed * float(rng.uniform(0.85, 1.15))
            sway_amp = float(rng.uniform(1.5, 4.0))
            sway_freq = float(rng.uniform(0.3, 0.7))
            phase = float(rng.uniform(0.0, 2.0 * math.pi))
            base_x = float(rng.uniform(0.0, w))
            land_y = float(rng.uniform(18.0, max(19.0, h - 1.0)))
            start = float(rng.uniform(0.0, 1.1 * (h + 4.0) / speed))
            stop = base_stop + float(rng.uniform(-1.5, 0.8))
            vanishes = rng.random() < (1.0 / 3.0)

            if t < start or t <= 0.0:
                continue
            fall_time = (land_y + 2.0) / speed
            rest_time = 0.0 if vanishes else 0.55
            cycle = fall_time + rest_time
            k = int(math.floor((t - start) / cycle))
            t0 = start + k * cycle
            if t0 > stop:
                continue
            dt = t - t0
            x0 = (base_x + 37.0 * k) % float(w)
            if dt < fall_time:
                fx = (x0 + 4.0 * dt + sway_amp * math.sin(2.0 * math.pi * sway_freq * dt + phase)) % float(w)
                fy = -2.0 + speed * dt
                if 0 <= int(fy) < h:
                    visible.append((int(fx), int(fy), size, color))
            elif rest_time > 0.0:
                fx = (x0 + 4.0 * fall_time + sway_amp * math.sin(2.0 * math.pi * sway_freq * fall_time + phase)) % float(w)
                fy = land_y
                if 0 <= int(fy) < h:
                    visible.append((int(fx), int(fy), 1, color))
    return visible


def main() -> None:
    parser = argparse.ArgumentParser(description="2D Pixel Art Snow & Ice Baker CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_g = sub.add_parser("ground", help="Bake 4-stage ground snow map")
    p_g.add_argument("--ground", required=True, help="Input ground PNG")
    p_g.add_argument("--mask", default=None, help="Optional mask PNG (R=canopy, G=path, B=flags)")
    p_g.add_argument("--out", required=True, help="Output snow_map PNG")
    p_g.add_argument("--seed", type=int, default=42)

    p_c = sub.add_parser("caps", help="Bake 3-stage prop snow cap map")
    p_c.add_argument("--sprite", required=True, help="Input transparent sprite PNG")
    p_c.add_argument("--depth", type=float, default=4.5, help="Cap depth in rows (4.5, 3.5, 3.0, 2.0)")
    p_c.add_argument("--out", required=True, help="Output cap snow_map PNG")
    p_c.add_argument("--seed", type=int, default=42)

    p_i = sub.add_parser("ice", help="Bake pond shoreline ice map")
    p_i.add_argument("--water", required=True, help="Input still water PNG (alpha > 127 = water)")
    p_i.add_argument("--out", required=True, help="Output ice_map PNG")
    p_i.add_argument("--seed", type=int, default=42)

    args = parser.parse_args()
    if args.cmd == "ground":
        g_img = np.array(Image.open(args.ground).convert("RGBA"))
        m_img = np.array(Image.open(args.mask).convert("RGBA")) if args.mask else None
        res = bake_ground(g_img, m_img, seed=args.seed)
        Image.fromarray(res, mode="RGBA").save(args.out)
        print(f"Saved ground snow map -> {args.out}")
    elif args.cmd == "caps":
        s_img = np.array(Image.open(args.sprite).convert("RGBA"))
        res = bake_caps(s_img, depth=args.depth, seed=args.seed)
        Image.fromarray(res, mode="RGBA").save(args.out)
        print(f"Saved prop cap map -> {args.out}")
    elif args.cmd == "ice":
        w_img = np.array(Image.open(args.water).convert("RGBA"))
        res, max_d = bake_ice(w_img, seed=args.seed)
        Image.fromarray(res, mode="RGBA").save(args.out)
        print(f"Saved ice map -> {args.out} (max_shore_distance={max_d:.2f} px)")


if __name__ == "__main__":
    main()
