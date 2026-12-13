"""Core utilities for 2D pixel-art day-night cycle Color Lookup Tables (LUTs).

Implements:
- Exact sRGB <-> Linear RGB <-> OKLab conversion (Björn Ottosson)
- Tested Night OKLab transform + gentler Dusk, Blue Hour, Dawn presets
- Deterministic Row-0 palette extraction
- Index-texture builder (R = column 0..255, A = preserved alpha) with miss counting
- CPU reference shader matching Godot 4.6 (Compatibility & Forward+) within 1/255
- Dark-overlay baseline comparison + average OKLab chroma metric
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image

RGB = Tuple[int, int, int]

DEFAULT_ROW_NAMES: Tuple[str, ...] = ("day", "dusk", "blue_hour", "night", "dawn")


@dataclass(frozen=True)
class OKLabRowTransform:
    """Affine transform in OKLab space: L' = l_bias + l_scale * L, etc."""

    name: str
    l_bias: float
    l_scale: float
    a_scale: float
    a_bias: float
    b_scale: float
    b_bias: float

    def apply(self, L: float, a: float, b: float) -> Tuple[float, float, float]:
        return (
            self.l_bias + self.l_scale * L,
            self.a_scale * a + self.a_bias,
            self.b_scale * b + self.b_bias,
        )


# Night is the exact tested formula from the SpriteCook guide.
# Dusk, Blue Hour, and Dawn are gentler starting points intended for visual review.
DEFAULT_TRANSFORMS: Dict[str, OKLabRowTransform] = {
    "day": OKLabRowTransform("day", 0.0, 1.0, 1.0, 0.0, 1.0, 0.0),
    "dusk": OKLabRowTransform("dusk", 0.06, 0.82, 0.90, 0.032, 0.85, 0.035),
    "blue_hour": OKLabRowTransform("blue_hour", 0.10, 0.62, 0.65, -0.006, 0.60, -0.055),
    "night": OKLabRowTransform("night", 0.13, 0.47, 0.50, -0.018, 0.45, -0.080),
    "dawn": OKLabRowTransform("dawn", 0.08, 0.84, 0.85, 0.022, 0.85, 0.015),
}


def srgb_to_linear(c: float) -> float:
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c: float) -> float:
    c = max(0.0, min(1.0, c))
    if c <= 0.0031308:
        return 12.92 * c
    return 1.055 * (c ** (1.0 / 2.4)) - 0.055


def rgb8_to_oklab(rgb: RGB) -> Tuple[float, float, float]:
    r = srgb_to_linear(rgb[0] / 255.0)
    g = srgb_to_linear(rgb[1] / 255.0)
    b = srgb_to_linear(rgb[2] / 255.0)

    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b

    l_ = math.copysign(abs(l) ** (1.0 / 3.0), l)
    m_ = math.copysign(abs(m) ** (1.0 / 3.0), m)
    s_ = math.copysign(abs(s) ** (1.0 / 3.0), s)

    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    b_val = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return (L, a, b_val)


def oklab_to_rgb8(L: float, a: float, b: float) -> RGB:
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b

    l = l_ * l_ * l_
    m = m_ * m_ * m_
    s = s_ * s_ * s_

    r = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    b_val = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s

    return (
        int(round(linear_to_srgb(r) * 255.0)),
        int(round(linear_to_srgb(g) * 255.0)),
        int(round(linear_to_srgb(b_val) * 255.0)),
    )


def transform_rgb_oklab(rgb: RGB, transform: OKLabRowTransform) -> RGB:
    L, a, b = rgb8_to_oklab(rgb)
    L2, a2, b2 = transform.apply(L, a, b)
    return oklab_to_rgb8(L2, a2, b2)


def rgb_to_hex(rgb: RGB) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def hex_to_rgb(value: str) -> RGB:
    s = value.strip().lstrip("#")
    if len(s) != 6:
        raise ValueError(f"Expected 6-digit hex color, got: {value!r}")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def mix_rgb(c1: RGB, c2: RGB, t: float) -> RGB:
    return (
        int(round(c1[0] * (1.0 - t) + c2[0] * t)),
        int(round(c1[1] * (1.0 - t) + c2[1] * t)),
        int(round(c1[2] * (1.0 - t) + c2[2] * t)),
    )


def extract_palette(images: Sequence[Image.Image], sort_by_oklab: bool = True) -> List[RGB]:
    """Extract all distinct opaque RGB colors (alpha > 0) across one or more RGBA images."""
    seen: Dict[RGB, None] = {}
    for img in images:
        arr = np.asarray(img.convert("RGBA"), dtype=np.uint8)
        opaque = arr[arr[..., 3] > 0][:, :3]
        if opaque.size == 0:
            continue
        # Fast unique extraction via packed 24-bit integer keys
        keys = (
            (opaque[:, 0].astype(np.uint32) << 16)
            | (opaque[:, 1].astype(np.uint32) << 8)
            | opaque[:, 2].astype(np.uint32)
        )
        for k in np.unique(keys):
            rgb = (int((k >> 16) & 0xFF), int((k >> 8) & 0xFF), int(k & 0xFF))
            seen[rgb] = None

    colors = list(seen.keys())
    if sort_by_oklab:
        colors.sort(key=lambda c: (round(rgb8_to_oklab(c)[0], 5), c[0], c[1], c[2]))
    return colors


def build_lut_image(
    row0_colors: Sequence[RGB],
    row_names: Sequence[str] = DEFAULT_ROW_NAMES,
    transforms: Optional[Dict[str, OKLabRowTransform]] = None,
    overrides: Optional[Dict[RGB, Dict[str, RGB]]] = None,
    water_colors: Optional[Iterable[RGB]] = None,
    sky_by_row: Optional[Dict[str, RGB]] = None,
    water_sky_mix: float = 0.35,
) -> Image.Image:
    """Build a (width=len(row0_colors), height=len(row_names)) RGBA LUT PNG."""
    if not row0_colors:
        raise ValueError("row0_colors cannot be empty")
    if len(row0_colors) > 256:
        raise ValueError(
            f"Palette has {len(row0_colors)} colors; 1-channel red index supports at most 256."
        )

    active_transforms = transforms or DEFAULT_TRANSFORMS
    override_map = overrides or {}
    water_set = set(water_colors or ())
    sky_map = sky_by_row or {}

    width = len(row0_colors)
    height = len(row_names)
    lut_arr = np.zeros((height, width, 4), dtype=np.uint8)

    for col, day_rgb in enumerate(row0_colors):
        color_overrides = override_map.get(day_rgb, {})
        for row_idx, rname in enumerate(row_names):
            if row_idx == 0:
                out_rgb = day_rgb
            elif rname in color_overrides:
                out_rgb = color_overrides[rname]
            else:
                tf = active_transforms.get(rname)
                if tf is None:
                    raise KeyError(f"No OKLab transform defined for row {rname!r}")
                out_rgb = transform_rgb_oklab(day_rgb, tf)
                if day_rgb in water_set and rname in sky_map:
                    out_rgb = mix_rgb(out_rgb, sky_map[rname], water_sky_mix)
            lut_arr[row_idx, col, 0] = out_rgb[0]
            lut_arr[row_idx, col, 1] = out_rgb[1]
            lut_arr[row_idx, col, 2] = out_rgb[2]
            lut_arr[row_idx, col, 3] = 255

    return Image.fromarray(lut_arr, mode="RGBA")


def build_index_image(
    art: Image.Image,
    lut: Image.Image,
) -> Tuple[Image.Image, int, np.ndarray]:
    """Encode each opaque art pixel's Row-0 column into R (0..255), preserving A.

    Returns:
        (index_image, miss_count, miss_mask_bool_2d)
    """
    art_arr = np.asarray(art.convert("RGBA"), dtype=np.uint8)
    lut_arr = np.asarray(lut.convert("RGBA"), dtype=np.uint8)

    entries = lut_arr.shape[1]
    if entries > 256:
        raise ValueError(f"LUT has {entries} columns; red channel holds 256 at most.")

    row0 = lut_arr[0, :, :3]  # (entries, 3)
    row0_lookup: Dict[int, int] = {}
    for x in range(entries):
        key = (int(row0[x, 0]) << 16) | (int(row0[x, 1]) << 8) | int(row0[x, 2])
        if key not in row0_lookup:
            row0_lookup[key] = x

    h, w, _ = art_arr.shape
    out = np.zeros((h, w, 4), dtype=np.uint8)
    miss_mask = np.zeros((h, w), dtype=bool)
    misses = 0

    row0_f = row0.astype(np.float32) / 255.0
    nearest_cache: Dict[int, int] = {}

    alpha = art_arr[..., 3]
    opaque_ys, opaque_xs = np.nonzero(alpha > 0)

    for y, x in zip(opaque_ys.tolist(), opaque_xs.tolist()):
        r = int(art_arr[y, x, 0])
        g = int(art_arr[y, x, 1])
        b = int(art_arr[y, x, 2])
        a = int(art_arr[y, x, 3])
        key = (r << 16) | (g << 8) | b
        col = row0_lookup.get(key, -1)
        if col < 0:
            col = nearest_cache.get(key, -1)
            if col < 0:
                px = np.array([r / 255.0, g / 255.0, b / 255.0], dtype=np.float32)
                diffs = row0_f - px
                dists = np.sum(diffs * diffs, axis=1)
                col = int(np.argmin(dists))
                nearest_cache[key] = col
            misses += 1
            miss_mask[y, x] = True
        out[y, x, 0] = col
        out[y, x, 3] = a

    return Image.fromarray(out, mode="RGBA"), misses, miss_mask


def render_lut_frame(
    index_img: Image.Image,
    lut_img: Image.Image,
    time_of_day: float,
    modulate: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
) -> Image.Image:
    """Exact Python reference implementation of palette_time.gdshader."""
    idx_arr = np.asarray(index_img.convert("RGBA"), dtype=np.uint8)
    lut_arr = np.asarray(lut_img.convert("RGBA"), dtype=np.float32) / 255.0

    rows = lut_arr.shape[0]
    # GLSL mod(x, y) = x - y * floor(x / y), always in [0, rows)
    t = float(time_of_day) - rows * math.floor(float(time_of_day) / rows)
    a = int(math.floor(t)) % rows
    b = (a + 1) % rows
    frac = t - math.floor(t)

    columns = idx_arr[..., 0].astype(np.int32)
    alpha_f = idx_arr[..., 3].astype(np.float32) / 255.0

    from_rgb = lut_arr[a, columns, :3]
    to_rgb = lut_arr[b, columns, :3]
    blended = from_rgb * (1.0 - frac) + to_rgb * frac

    mod_rgb = np.array(modulate[:3], dtype=np.float32)
    out_rgb = np.clip(blended * mod_rgb, 0.0, 1.0)
    out_a = np.clip(alpha_f * float(modulate[3]), 0.0, 1.0)

    out = np.zeros_like(idx_arr)
    out[..., :3] = np.rint(out_rgb * 255.0).astype(np.uint8)
    out[..., 3] = np.rint(out_a * 255.0).astype(np.uint8)
    # Zero out RGB where alpha is 0 for clean transparent pixels
    out[out[..., 3] == 0, :3] = 0
    return Image.fromarray(out, mode="RGBA")


def render_dark_overlay(
    art: Image.Image,
    opacity: float = 0.61,
    overlay_rgb: RGB = (18, 20, 26),
) -> Image.Image:
    """Render a classic flat dark overlay for side-by-side comparison."""
    arr = np.asarray(art.convert("RGBA"), dtype=np.float32)
    ov = np.array(overlay_rgb, dtype=np.float32)
    out = arr.copy()
    mask = arr[..., 3] > 0
    out[mask, :3] = arr[mask, :3] * (1.0 - opacity) + ov * opacity
    return Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8), mode="RGBA")


def mean_oklab_chroma(img: Image.Image) -> float:
    """Compute average OKLab chroma sqrt(a^2 + b^2) across opaque pixels."""
    arr = np.asarray(img.convert("RGBA"), dtype=np.uint8)
    opaque = arr[arr[..., 3] > 0][:, :3]
    if len(opaque) == 0:
        return 0.0
    # Compute per unique color weighted by pixel frequency for speed
    keys = (
        (opaque[:, 0].astype(np.uint32) << 16)
        | (opaque[:, 1].astype(np.uint32) << 8)
        | opaque[:, 2].astype(np.uint32)
    )
    uniq, counts = np.unique(keys, return_counts=True)
    total_chroma = 0.0
    total_px = int(np.sum(counts))
    for k, cnt in zip(uniq.tolist(), counts.tolist()):
        rgb = ((k >> 16) & 0xFF, (k >> 8) & 0xFF, k & 0xFF)
        _, a, b = rgb8_to_oklab(rgb)
        total_chroma += math.hypot(a, b) * cnt
    return total_chroma / total_px
