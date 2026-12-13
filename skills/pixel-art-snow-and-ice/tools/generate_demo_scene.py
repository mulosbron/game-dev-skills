#!/usr/bin/env python3
"""
Generate a synthetic 320x180 3/4 top-down pixel art test scene (ground, mask, oak tree sprite, still pond)
so you can test snow_ice_baker.py and verify_winter_bake.py immediately without game assets.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
from PIL import Image


def generate_demo_assets(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    w, h = 320, 180
    rng = np.random.default_rng(1234)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # 1. Ground: textured grass + dirt path + shaded woods
    noise = rng.integers(-18, 19, size=(h, w))
    ground = np.zeros((h, w, 4), dtype=np.uint8)
    ground[..., 0] = np.clip(68 + noise, 25, 140)
    ground[..., 1] = np.clip(122 + noise, 55, 190)
    ground[..., 2] = np.clip(54 + noise // 2, 20, 110)
    ground[..., 3] = 255

    # Winding dirt path across scene
    path_center = 95.0 + 18.0 * np.sin(xx / 48.0)
    path_dist = np.abs(yy - path_center)
    path_soft = np.clip(1.0 - path_dist / 14.0, 0.0, 1.0)
    trodden = path_dist < 4.5
    dirt_r = np.clip(148 + noise, 90, 200)
    dirt_g = np.clip(122 + noise, 70, 175)
    dirt_b = np.clip(86 + noise // 2, 50, 130)
    ground[..., 0] = (ground[..., 0] * (1 - path_soft) + dirt_r * path_soft).astype(np.uint8)
    ground[..., 1] = (ground[..., 1] * (1 - path_soft) + dirt_g * path_soft).astype(np.uint8)
    ground[..., 2] = (ground[..., 2] * (1 - path_soft) + dirt_b * path_soft).astype(np.uint8)

    # Pond oval (lower right)
    pond = ((xx - 235.0) / 48.0) ** 2 + ((yy - 125.0) / 30.0) ** 2 <= 1.0

    # Tree canopy shadows (upper left woods)
    canopy = np.zeros((h, w), dtype=np.float32)
    for cx, cy, cr in [(45, 38, 28), (95, 30, 26), (140, 44, 24), (35, 92, 22)]:
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        canopy = np.maximum(canopy, np.clip(1.0 - d / cr, 0.0, 1.0))

    # Darken ground under canopy
    shade = 1.0 - 0.35 * canopy
    ground[..., :3] = np.clip(ground[..., :3] * shade[..., None], 0, 255).astype(np.uint8)

    # Mask: R=canopy, G=path, B=flags (255=never/water, 150=clusters_only/trodden)
    mask = np.zeros((h, w, 4), dtype=np.uint8)
    mask[..., 0] = np.clip(canopy * 255.0, 0, 255).astype(np.uint8)
    mask[..., 1] = np.clip(path_soft * 255.0, 0, 255).astype(np.uint8)
    flags = np.zeros((h, w), dtype=np.uint8)
    flags[trodden] = 150
    flags[pond] = 255
    mask[..., 2] = flags
    mask[..., 3] = 255

    # 2. Still water PNG (transparent outside pond)
    water = np.zeros((h, w, 4), dtype=np.uint8)
    w_grad = np.clip((yy - 95.0) / 60.0, 0.0, 1.0)
    water[..., 0] = np.clip(38 + 25 * w_grad + noise // 2, 15, 110).astype(np.uint8)
    water[..., 1] = np.clip(82 + 45 * w_grad + noise // 2, 40, 165).astype(np.uint8)
    water[..., 2] = np.clip(126 + 50 * w_grad + noise // 2, 70, 210).astype(np.uint8)
    water[..., 3] = np.where(pond, 255, 0).astype(np.uint8)

    # 3. Oak tree sprite (48x56) with multiple lit leaf clumps + dark outline
    tw, th = 48, 56
    ty, tx = np.mgrid[0:th, 0:tw].astype(np.float32)
    tree = np.zeros((th, tw, 4), dtype=np.uint8)
    # Trunk
    trunk = (np.abs(tx - 24) <= 4) & (ty >= 36) & (ty <= 52)
    tree[trunk] = [92, 62, 42, 255]
    # Leaf clumps (top-lit, dark bottom gaps to trigger internal clump detection)
    clumps = [(24, 14, 11), (15, 22, 9), (33, 22, 9), (24, 28, 12)]
    foliage = np.zeros((th, tw), dtype=bool)
    for cx, cy, cr in clumps:
        d = np.sqrt((tx - cx) ** 2 + (ty - cy) ** 2)
        in_c = d <= cr
        foliage |= in_c
        # Vertical lighting gradient inside each clump
        lit = np.clip(1.0 - (ty - (cy - cr)) / (2.0 * cr), 0.0, 1.0)
        r = np.clip(40 + 75 * lit, 20, 140).astype(np.uint8)
        g = np.clip(78 + 110 * lit, 35, 205).astype(np.uint8)
        b = np.clip(38 + 45 * lit, 18, 100).astype(np.uint8)
        tree[in_c, 0] = r[in_c]
        tree[in_c, 1] = g[in_c]
        tree[in_c, 2] = b[in_c]
        tree[in_c, 3] = 255

    # Dark 1px outline around foliage
    pad = np.pad(foliage, 1, mode="constant", constant_values=False)
    border = foliage & (~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]))
    tree[border, :3] = [20, 32, 22]

    Image.fromarray(ground, "RGBA").save(out_dir / "ground.png")
    Image.fromarray(mask, "RGBA").save(out_dir / "mask.png")
    Image.fromarray(water, "RGBA").save(out_dir / "water.png")
    Image.fromarray(tree, "RGBA").save(out_dir / "oak_tree.png")
    print(f"Generated demo assets in {out_dir}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Generate synthetic 320x180 pixel art demo assets")
    p.add_argument("--out-dir", default="demo_assets", help="Output folder")
    args = p.parse_args()
    generate_demo_assets(Path(args.out_dir))
