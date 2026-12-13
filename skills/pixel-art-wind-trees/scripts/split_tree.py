"""Cut one tree or bush sprite into stackable wind layers.

Writes, on the sprite's own canvas size:
  trunk.png      everything that never moves (wood, roots, unassigned pixels)
  inside.png     darkened, eroded copy of the canopy shown through gaps
  clump_NN.png   one image per leaf clump

Drawn in the order inside -> trunk -> clumps at one position, the layers
rebuild the original sprite exactly.

    python split_tree.py oak.png -o oak_layers --min-dist 5 --min-size 25 --trunk-part 0.4
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from skimage.feature import peak_local_max
from skimage.segmentation import watershed

CANOPY_TOP_SHARE = 0.78   # leaves are searched in the top 78% of the sprite
BLUR_SIGMA = 1.6
INSIDE_ERODE_PX = 2
INSIDE_SHADE = 0.55
OUTLINE_LUMA = 0.22       # darker than this counts as an outline pixel


def _rgb01(img: np.ndarray) -> np.ndarray:
    return img[..., :3].astype(np.float64) / 255.0


def luminance(img: np.ndarray) -> np.ndarray:
    rgb = _rgb01(img)
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def wood_mask(img: np.ndarray) -> np.ndarray:
    """Brown/bark pixels: red >= green > blue, warm and not too bright."""
    rgb = _rgb01(img)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    hi = rgb.max(axis=-1)
    lo = rgb.min(axis=-1)
    sat = np.where(hi > 0, (hi - lo) / np.maximum(hi, 1e-6), 0.0)
    warm = (r >= g) & (g > b) & ((r - b) > 0.08)
    return warm & (sat > 0.18) & (hi < 0.8)


def outline_mask(img: np.ndarray, opaque: np.ndarray) -> np.ndarray:
    return opaque & (luminance(img) < OUTLINE_LUMA)


def add_outline(labels: np.ndarray, outline: np.ndarray) -> np.ndarray:
    """Give dark outline pixels to the clump they border, so they move with it."""
    out = labels.copy()
    todo = outline & (out == 0)
    for _ in range(3):
        if not todo.any():
            break
        grown = ndimage.grey_dilation(out, size=(3, 3))
        take = todo & (grown > 0)
        out[take] = grown[take]
        todo &= ~take
    return out


def find_clumps(img: np.ndarray, min_dist: int, min_size: int, trunk_part: float) -> np.ndarray:
    h, w = img.shape[:2]
    opaque = img[..., 3] > 0
    canopy_rows = np.zeros((h, w), dtype=bool)
    canopy_rows[: int(round(h * CANOPY_TOP_SHARE)), :] = True
    outline = outline_mask(img, opaque)
    leaves = opaque & canopy_rows & ~wood_mask(img) & ~outline
    if not leaves.any():
        return np.zeros((h, w), dtype=np.int32)

    bright = ndimage.gaussian_filter(np.where(leaves, luminance(img), 0.0), BLUR_SIGMA)
    peaks = peak_local_max(bright, min_distance=max(1, int(min_dist)), labels=leaves.astype(np.int32),
                           exclude_border=False)
    markers = np.zeros((h, w), dtype=np.int32)
    for i, (y, x) in enumerate(peaks, start=1):
        markers[y, x] = i
    labels = watershed(-bright, markers, mask=leaves)

    # Drop clumps that are too small or whose center sits in the trunk zone.
    trunk_top = h * (1.0 - trunk_part)
    keep = np.zeros(labels.max() + 1, dtype=bool)
    for lab in range(1, labels.max() + 1):
        ys, xs = np.nonzero(labels == lab)
        if ys.size < min_size:
            continue
        if trunk_part > 0 and ys.mean() >= trunk_top:
            continue
        keep[lab] = True
    labels = np.where(keep[labels], labels, 0)

    # Renumber 1..n, ordered top to bottom then left to right.
    order = []
    for lab in np.unique(labels):
        if lab == 0:
            continue
        ys, xs = np.nonzero(labels == lab)
        order.append((ys.mean(), xs.mean(), lab))
    order.sort()
    remap = np.zeros(labels.max() + 1, dtype=np.int32)
    for new, (_, _, old) in enumerate(order, start=1):
        remap[old] = new
    labels = remap[labels]
    return add_outline(labels, outline)


def build_layers(img: np.ndarray, labels: np.ndarray) -> dict:
    blank = np.zeros_like(img)
    canopy = labels > 0
    trunk = np.where(canopy[..., None], blank, img)

    inner = ndimage.binary_erosion(canopy, iterations=INSIDE_ERODE_PX)
    inside = blank.copy()
    inside[..., :3] = np.clip(img[..., :3].astype(np.float64) * INSIDE_SHADE, 0, 255).astype(np.uint8)
    inside[..., 3] = img[..., 3]
    inside[~inner] = 0

    layers = {"trunk": trunk, "inside": inside}
    for lab in range(1, int(labels.max()) + 1):
        layer = blank.copy()
        m = labels == lab
        layer[m] = img[m]
        layers[f"clump_{lab:02d}"] = layer
    return layers


def split_tree(src: str, out_dir: str, min_dist: int = 5, min_size: int = 25, trunk_part: float = 0.4) -> int:
    """Split ``src`` into layers in ``out_dir``; returns the clump count."""
    img = np.array(Image.open(src).convert("RGBA"))
    labels = find_clumps(img, min_dist, min_size, trunk_part)
    layers = build_layers(img, labels)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, data in layers.items():
        Image.fromarray(data, "RGBA").save(out / f"{name}.png")
    return int(labels.max())


def stack(layers: dict) -> np.ndarray:
    """Composite in draw order inside -> trunk -> clumps (alpha is 0 or 255)."""
    names = ["inside", "trunk"] + sorted(k for k in layers if k.startswith("clump_"))
    canvas = np.zeros_like(layers["trunk"])
    for name in names:
        layer = layers[name]
        on = layer[..., 3] > 0
        canvas[on] = layer[on]
    return canvas


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input", help="RGBA tree or bush sprite")
    ap.add_argument("-o", "--out-dir", required=True)
    ap.add_argument("--min-dist", type=int, default=5)
    ap.add_argument("--min-size", type=int, default=25)
    ap.add_argument("--trunk-part", type=float, default=0.4)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    n = split_tree(a.input, a.out_dir, a.min_dist, a.min_size, a.trunk_part)
    if a.json:
        print(json.dumps({"ok": True, "clumps": n, "out_dir": a.out_dir}))
    else:
        print(f"{n} clumps -> {a.out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
