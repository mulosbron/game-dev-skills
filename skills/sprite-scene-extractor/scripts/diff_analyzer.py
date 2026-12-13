"""Step 3: Pixel-for-pixel diff heatmap and candidate rough bounding-box discovery."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage


def load_rgb_float(path: str | Path) -> np.ndarray:
    """Load an image as a float64 RGB array with shape (H, W, 3)."""
    with Image.open(path) as img:
        return np.asarray(img.convert("RGB"), dtype=np.float64)


def compute_diff_map(scene: np.ndarray, plate: np.ndarray) -> np.ndarray:
    """Compute per-pixel L1 RGB difference between scene and clean plate."""
    if scene.shape != plate.shape:
        raise ValueError(
            f"Image dimensions must match pixel-for-pixel: "
            f"scene={scene.shape[:2]} vs plate={plate.shape[:2]}"
        )
    return np.abs(scene - plate).sum(axis=-1)


def propose_boxes(
    diff: np.ndarray,
    *,
    filter_size: int = 3,
    threshold: float = 70.0,
    min_area: int = 40,
    pad: int = 6,
    merge_distance: int = 4,
) -> list[dict[str, Any]]:
    """Find candidate rough bounding boxes around changed regions while ignoring 1px roof/wall shifts.

    Returns a list of dicts with keys: name, box [x, y, w, h], area, peak_diff.
    """
    h, w = diff.shape
    smooth = ndimage.uniform_filter(diff, size=filter_size)
    changed = smooth > threshold

    if merge_distance > 0:
        dilated = ndimage.binary_dilation(changed, iterations=merge_distance)
        labels, count = ndimage.label(dilated)
    else:
        labels, count = ndimage.label(changed)

    candidates: list[dict[str, Any]] = []
    for idx in range(1, count + 1):
        region_mask = (labels == idx) & changed
        area = int(region_mask.sum())
        if area < min_area:
            continue
        ys, xs = np.nonzero(region_mask)
        x0 = max(0, int(xs.min()) - pad)
        y0 = max(0, int(ys.min()) - pad)
        x1 = min(w, int(xs.max()) + 1 + pad)
        y1 = min(h, int(ys.max()) + 1 + pad)
        candidates.append(
            {
                "box": [x0, y0, x1 - x0, y1 - y0],
                "area": area,
                "peak_diff": round(float(diff[region_mask].max()), 1),
            }
        )

    # Sort left-to-right, top-to-bottom for readable numbering
    candidates.sort(key=lambda item: (item["box"][0], item["box"][1]))
    for i, item in enumerate(candidates, start=1):
        item["name"] = f"prop_{i:02d}"
        item["cleanup"] = {
            "trim_top": 0,
            "trim_bottom": 0,
            "trim_left": 0,
            "trim_right": 0,
            "drop_colors": [],
            "color_tolerance": 36.0,
            "border_only": True,
            "remove_shadow": False,
            "remove_glow": False,
            "border_depth": 2,
        }
    return candidates


def render_heatmap(diff: np.ndarray) -> Image.Image:
    """Render an L1 RGB diff map (0..765) as a high-contrast inferno-like RGB heatmap."""
    norm = np.clip(diff / 255.0, 0.0, 1.0)
    r = np.clip(norm * 3.0, 0.0, 1.0)
    g = np.clip(norm * 3.0 - 1.0, 0.0, 1.0)
    b = np.clip(norm * 3.0 - 2.0, 0.0, 1.0)
    rgb = np.stack([r, g, b], axis=-1)
    return Image.fromarray((rgb * 255).astype(np.uint8), mode="RGB")


def render_box_overlay(scene_path: str | Path, props: list[dict[str, Any]]) -> Image.Image:
    """Draw labeled candidate rough boxes over the original scene for visual inspection."""
    with Image.open(scene_path) as img:
        canvas = img.convert("RGB").copy()
    draw = ImageDraw.Draw(canvas)
    for idx, prop in enumerate(props):
        x, y, w, h = prop["box"]
        color = (255, 64, 64) if idx % 2 == 0 else (64, 224, 255)
        draw.rectangle([x, y, x + w - 1, y + h - 1], outline=color, width=1)
        label = prop["name"]
        ty = max(0, y - 10)
        draw.rectangle([x, ty, x + len(label) * 6 + 4, ty + 10], fill=(0, 0, 0))
        draw.text((x + 2, ty), label, fill=color)
    return canvas


def analyze_diff(
    scene_path: str | Path,
    plate_path: str | Path,
    out_dir: str | Path,
    *,
    filter_size: int = 3,
    threshold: float = 70.0,
    min_area: int = 40,
    pad: int = 6,
) -> dict[str, Any]:
    """Run full Step 3 diff analysis and save heatmap, overlay, and draft boxes.json."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    scene = load_rgb_float(scene_path)
    plate = load_rgb_float(plate_path)
    diff = compute_diff_map(scene, plate)

    heatmap_path = out / "diff_heatmap.png"
    render_heatmap(diff).save(heatmap_path)

    props = propose_boxes(
        diff,
        filter_size=filter_size,
        threshold=threshold,
        min_area=min_area,
        pad=pad,
    )

    overlay_path = out / "diff_overlay.png"
    render_box_overlay(scene_path, props).save(overlay_path)

    boxes_payload = {
        "scene": str(scene_path),
        "plate": str(plate_path),
        "image_size": [int(scene.shape[1]), int(scene.shape[0])],
        "defaults": {
            "filter_size": filter_size,
            "threshold": threshold,
            "closing_iterations": 2,
            "fill_holes": True,
        },
        "props": props,
    }
    boxes_path = out / "boxes.json"
    boxes_path.write_text(json.dumps(boxes_payload, indent=2), encoding="utf-8")

    return {
        "heatmap": str(heatmap_path),
        "overlay": str(overlay_path),
        "boxes_json": str(boxes_path),
        "candidate_count": len(props),
        "changed_pixel_ratio": round(float((diff > threshold).mean()), 4),
    }
