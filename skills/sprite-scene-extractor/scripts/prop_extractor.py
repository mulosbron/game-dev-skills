"""Step 4: Cut each prop out of the scene at its exact pixel coordinate."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image
from scipy import ndimage


def load_rgb_float(path: str | Path) -> np.ndarray:
    """Load an image as a float64 RGB array."""
    with Image.open(path) as img:
        return np.asarray(img.convert("RGB"), dtype=np.float64)


def cut_prop(
    scene: np.ndarray,
    plate: np.ndarray,
    box: tuple[int, int, int, int] | list[int],
    *,
    filter_size: int = 3,
    threshold: float = 70.0,
    closing_iterations: int = 2,
    fill_holes: bool = True,
) -> tuple[int, int, np.ndarray]:
    """Extract a single prop RGBA sprite and its exact (x, y) placement in the scene.

    Implements the SpriteCook clean-plate differencing algorithm:
      1. Compute per-pixel L1 RGB diff inside the rough box (x, y, w, h).
      2. Smooth single noisy pixels with a uniform filter and threshold.
      3. Keep the largest connected component (the prop itself).
      4. Apply binary closing to bridge pixels where the prop matches the ground.
      5. Fill interior holes and tight-crop into an RGBA uint8 sprite array.
    """
    if scene.shape != plate.shape:
        raise ValueError(
            f"Scene and plate shapes must match: {scene.shape[:2]} vs {plate.shape[:2]}"
        )

    img_h, img_w = scene.shape[:2]
    x, y, w, h = [int(v) for v in box]
    x = max(0, min(x, img_w - 1))
    y = max(0, min(y, img_h - 1))
    w = max(1, min(w, img_w - x))
    h = max(1, min(h, img_h - y))

    diff = np.abs(scene[y : y + h, x : x + w] - plate[y : y + h, x : x + w]).sum(axis=-1)
    changed = ndimage.uniform_filter(diff, size=filter_size) > threshold
    pieces, n = ndimage.label(changed)
    if n == 0:
        raise ValueError(
            f"No changed pixels found inside box {(x, y, w, h)} at threshold={threshold}. "
            "Check box coordinates or lower threshold."
        )

    sizes = ndimage.sum(changed, pieces, range(1, n + 1))
    mask = pieces == (1 + int(np.argmax(sizes)))
    if closing_iterations > 0:
        mask = ndimage.binary_closing(mask, iterations=closing_iterations)
    if fill_holes:
        mask = ndimage.binary_fill_holes(mask)

    ys, xs = np.nonzero(mask)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1

    rgba = np.zeros((y1 - y0, x1 - x0, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(scene[y + y0 : y + y1, x + x0 : x + x1], 0, 255).astype(np.uint8)
    rgba[..., 3] = (mask[y0:y1, x0:x1].astype(np.uint8)) * 255
    return x + x0, y + y0, rgba


def extract_props_batch(
    scene_path: str | Path,
    plate_path: str | Path,
    boxes_config: str | Path | dict[str, Any],
    out_dir: str | Path,
) -> dict[str, Any]:
    """Extract all props defined in boxes.json and write PNGs plus scene_manifest.json."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    if isinstance(boxes_config, (str, Path)):
        cfg = json.loads(Path(boxes_config).read_text(encoding="utf-8"))
    else:
        cfg = boxes_config

    defaults = cfg.get("defaults", {})
    scene = load_rgb_float(scene_path)
    plate = load_rgb_float(plate_path)

    entries: list[dict[str, Any]] = []
    for prop in cfg.get("props", []):
        name = prop["name"]
        box = prop["box"]
        px, py, rgba = cut_prop(
            scene,
            plate,
            box,
            filter_size=int(prop.get("filter_size", defaults.get("filter_size", 3))),
            threshold=float(prop.get("threshold", defaults.get("threshold", 70.0))),
            closing_iterations=int(
                prop.get("closing_iterations", defaults.get("closing_iterations", 2))
            ),
            fill_holes=bool(prop.get("fill_holes", defaults.get("fill_holes", True))),
        )
        sprite_file = out / f"{name}.png"
        Image.fromarray(rgba, mode="RGBA").save(sprite_file)
        entries.append(
            {
                "name": name,
                "file": sprite_file.name,
                "x": int(px),
                "y": int(py),
                "width": int(rgba.shape[1]),
                "height": int(rgba.shape[0]),
                "source_box": [int(v) for v in box],
                "opaque_pixels": int((rgba[..., 3] > 0).sum()),
            }
        )

    manifest = {
        "scene": str(scene_path),
        "plate": str(plate_path),
        "canvas_size": [int(scene.shape[1]), int(scene.shape[0])],
        "sprites": entries,
    }
    manifest_path = out / "scene_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
