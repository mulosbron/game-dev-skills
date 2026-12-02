#!/usr/bin/env python3
"""
Bake static load-time spatial maps for the 6-layer pixel art pond water shader.

Given a binary water mask PNG (and optional lily pad mask PNG), outputs:
  - pond_maps.npz         (exact float/int/bool arrays for CPU/Python engines)
  - depth_row_rg.png      (R=depth/32, G=row/pond_height, B=lap_dist/16, A=water)
  - edge_flags_rgba.png   (R=shallow, G=contact, B=near_solid, A=damp)
  - along_r.png           (R=(along + 200)/400 for shoreline lapping)
  - metadata.json         (pond dimensions, mid_y, sky_row_1, sky_row_2)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from pond_water_engine import PondWaterEngine


def load_binary_mask(path: Path) -> np.ndarray:
    img = Image.open(path).convert("L")
    return np.array(img) > 127


def bake_maps(water_mask_path: Path, out_dir: Path, lily_mask_path: Path | None = None) -> dict:
    water = load_binary_mask(water_mask_path)
    filled = ndimage.binary_fill_holes(water)
    if lily_mask_path and lily_mask_path.exists():
        lily_mask = load_binary_mask(lily_mask_path) & filled & ~water
    else:
        lily_mask = np.zeros_like(water, dtype=bool)

    dummy_ground = np.zeros((water.shape[0], water.shape[1], 3), dtype=np.uint8)
    engine = PondWaterEngine(ground=dummy_ground, water=water, filled=filled, lily_pad_mask=lily_mask)

    out_dir.mkdir(parents=True, exist_ok=True)

    # Save exact arrays
    np.savez_compressed(
        out_dir / "pond_maps.npz",
        water=engine.water,
        filled=engine.filled,
        depth=engine.depth.astype(np.float32),
        far_row=engine.far_row,
        row=engine.row.astype(np.int32),
        lap_dist=engine.lap_dist.astype(np.int32),
        along=engine.along.astype(np.float32),
        shallow=engine.shallow,
        contact=engine.contact,
        near_solid=engine.near_solid,
        damp=engine.damp,
    )

    # Pack depth_row_rg.png: R=depth/32, G=row/pond_height, B=lap_dist/16, A=water
    dr = np.zeros((engine.H, engine.W, 4), dtype=np.uint8)
    dr[..., 0] = np.clip(np.round((engine.depth / 32.0) * 255.0), 0, 255).astype(np.uint8)
    dr[..., 1] = np.clip(np.round((engine.row / float(engine.pond_height)) * 255.0), 0, 255).astype(np.uint8)
    dr[..., 2] = np.clip(np.round((engine.lap_dist / 16.0) * 255.0), 0, 255).astype(np.uint8)
    dr[..., 3] = np.where(engine.water, 255, 0).astype(np.uint8)
    Image.fromarray(dr, mode="RGBA").save(out_dir / "depth_row_rg.png")

    # Pack edge_flags_rgba.png: R=shallow, G=contact, B=near_solid, A=damp
    ef = np.zeros((engine.H, engine.W, 4), dtype=np.uint8)
    ef[..., 0] = np.where(engine.shallow, 255, 0).astype(np.uint8)
    ef[..., 1] = np.where(engine.contact, 255, 0).astype(np.uint8)
    ef[..., 2] = np.where(engine.near_solid, 255, 0).astype(np.uint8)
    ef[..., 3] = np.where(engine.damp, 255, 0).astype(np.uint8)
    Image.fromarray(ef, mode="RGBA").save(out_dir / "edge_flags_rgba.png")

    # Pack along_r.png: R=(along + 200) / 400
    along_u8 = np.clip(np.round(((engine.along + 200.0) / 400.0) * 255.0), 0, 255).astype(np.uint8)
    Image.fromarray(along_u8, mode="L").save(out_dir / "along_r.png")

    meta = {
        "width": int(engine.W),
        "height": int(engine.H),
        "pond_top": int(engine.pond_top),
        "pond_bottom": int(engine.pond_bottom),
        "pond_height_px": int(engine.pond_height),
        "mid_y": float(engine.mid_y),
        "sky_row_1": int(engine.sky_row_1),
        "sky_row_2": int(engine.sky_row_2),
        "water_pixel_count": int(engine.water.sum()),
        "shallow_pixel_count": int(engine.shallow.sum()),
        "contact_pixel_count": int(engine.contact.sum()),
        "damp_pixel_count": int(engine.damp.sum()),
    }
    (out_dir / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="Bake static pond water maps for shaders and CPU engines.")
    parser.add_argument("--water-mask", type=Path, required=True, help="Path to binary water mask PNG.")
    parser.add_argument("--lily-mask", type=Path, default=None, help="Optional binary lily pad mask PNG.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Directory to write baked maps.")
    args = parser.parse_args()

    meta = bake_maps(args.water_mask, args.out_dir, args.lily_mask)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
