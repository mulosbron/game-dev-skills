"""Verification utility: Re-composite extracted RGBA sprites onto the clean plate."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


def composite_scene(
    plate_path: str | Path,
    manifest_path: str | Path,
    out_path: str | Path,
    scene_path: str | Path | None = None,
) -> dict[str, Any]:
    """Paste every sprite in scene_manifest.json back onto plate.png at exact (x, y) coords."""
    manifest_file = Path(manifest_path)
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    sprite_dir = manifest_file.parent

    with Image.open(plate_path) as p_img:
        canvas = p_img.convert("RGBA").copy()

    placed = 0
    for entry in manifest.get("sprites", []):
        sprite_file = sprite_dir / entry["file"]
        with Image.open(sprite_file) as s_img:
            sprite = s_img.convert("RGBA")
            canvas.paste(sprite, (int(entry["x"]), int(entry["y"])), sprite)
            placed += 1

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out)

    result: dict[str, Any] = {
        "composite_path": str(out),
        "sprites_placed": placed,
    }

    if scene_path is not None and Path(scene_path).exists():
        with Image.open(scene_path) as orig:
            orig_arr = np.asarray(orig.convert("RGB"), dtype=np.float64)
        comp_arr = np.asarray(canvas.convert("RGB"), dtype=np.float64)
        if orig_arr.shape == comp_arr.shape:
            mae = float(np.abs(orig_arr - comp_arr).mean())
            result["mean_abs_error_vs_scene"] = round(mae, 3)

    return result
