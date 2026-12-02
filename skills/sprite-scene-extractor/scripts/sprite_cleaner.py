"""Step 5: Trim arms/brackets, drop ground-color rims, remove shadows/glows, and build eye-check sheets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage


def _border_band(mask: np.ndarray, depth: int) -> np.ndarray:
    """Return pixels within `depth` steps of the mask boundary."""
    if depth <= 0:
        return mask.copy()
    eroded = ndimage.binary_erosion(mask, iterations=depth)
    return mask & ~eroded


def clean_sprite(
    rgba: np.ndarray,
    plate_patch: np.ndarray | None = None,
    *,
    trim_top: int = 0,
    trim_bottom: int = 0,
    trim_left: int = 0,
    trim_right: int = 0,
    drop_colors: list[list[int]] | list[tuple[int, int, int]] | None = None,
    color_tolerance: float = 36.0,
    border_only: bool = True,
    remove_shadow: bool = False,
    remove_glow: bool = False,
    border_depth: int = 2,
    shadow_ratio_range: tuple[float, float] = (0.35, 0.88),
    glow_ratio_range: tuple[float, float] = (1.12, 1.85),
    chroma_tolerance: float = 0.08,
) -> tuple[np.ndarray, int, int, dict[str, int]]:
    """Clean an extracted RGBA sprite and return (cleaned_rgba, dx, dy, stats).

    `dx` and `dy` report how much the top-left origin shifted due to trimming or
    tight re-cropping so scene placement stays pixel-exact.
    """
    h, w = rgba.shape[:2]
    y0 = min(trim_top, max(0, h - 1))
    y1 = max(y0 + 1, h - trim_bottom)
    x0 = min(trim_left, max(0, w - 1))
    x1 = max(x0 + 1, w - trim_right)

    out = rgba[y0:y1, x0:x1].copy()
    plate_crop = plate_patch[y0:y1, x0:x1] if plate_patch is not None else None
    mask = out[..., 3] > 0

    dropped_color_px = 0
    dropped_shadow_px = 0
    dropped_glow_px = 0

    # 1. Drop ground-color rim pixels (e.g., green grass on chests or lanterns)
    if drop_colors:
        region = _border_band(mask, border_depth) if border_only else mask
        rgb = out[..., :3].astype(np.float64)
        to_drop = np.zeros_like(mask)
        for target in drop_colors:
            target_arr = np.asarray(target, dtype=np.float64)
            dist = np.linalg.norm(rgb - target_arr, axis=-1)
            to_drop |= region & (dist <= color_tolerance)
        dropped_color_px = int(to_drop.sum())
        mask &= ~to_drop

    # 2. Drop background-tinted shadow / glow pixels (opt-in; keep disabled on dark bushes!)
    if (remove_shadow or remove_glow) and plate_crop is not None:
        region = _border_band(mask, border_depth)
        s_rgb = out[..., :3].astype(np.float64)
        p_rgb = plate_crop[..., :3].astype(np.float64)

        s_lum = 0.299 * s_rgb[..., 0] + 0.587 * s_rgb[..., 1] + 0.114 * s_rgb[..., 2]
        p_lum = 0.299 * p_rgb[..., 0] + 0.587 * p_rgb[..., 1] + 0.114 * p_rgb[..., 2]
        ratio = s_lum / np.maximum(p_lum, 1.0)

        s_norm = s_rgb / np.maximum(np.linalg.norm(s_rgb, axis=-1, keepdims=True), 1e-6)
        p_norm = p_rgb / np.maximum(np.linalg.norm(p_rgb, axis=-1, keepdims=True), 1e-6)
        chroma_dist = np.linalg.norm(s_norm - p_norm, axis=-1)
        same_chroma = (chroma_dist <= chroma_tolerance) & (p_lum > 10.0)

        if remove_shadow:
            shadow_mask = (
                region
                & same_chroma
                & (ratio >= shadow_ratio_range[0])
                & (ratio <= shadow_ratio_range[1])
            )
            dropped_shadow_px = int(shadow_mask.sum())
            mask &= ~shadow_mask

        if remove_glow:
            glow_mask = (
                region
                & same_chroma
                & (ratio >= glow_ratio_range[0])
                & (ratio <= glow_ratio_range[1])
            )
            dropped_glow_px = int(glow_mask.sum())
            mask &= ~glow_mask

    out[..., 3] = mask.astype(np.uint8) * 255

    # Tight re-crop after cleanup
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        return out, x0, y0, {
            "dropped_color_px": dropped_color_px,
            "dropped_shadow_px": dropped_shadow_px,
            "dropped_glow_px": dropped_glow_px,
        }

    ry0, ry1 = int(ys.min()), int(ys.max()) + 1
    rx0, rx1 = int(xs.min()), int(xs.max()) + 1
    cropped = out[ry0:ry1, rx0:rx1]
    return cropped, x0 + rx0, y0 + ry0, {
        "dropped_color_px": dropped_color_px,
        "dropped_shadow_px": dropped_shadow_px,
        "dropped_glow_px": dropped_glow_px,
    }


def _checkerboard(w: int, h: int, cell: int = 4) -> Image.Image:
    yy, xx = np.indices((h, w))
    grid = ((xx // cell) + (yy // cell)) % 2
    img = np.where(grid[..., None] == 0, 210, 165).astype(np.uint8)
    return Image.fromarray(np.repeat(img, 3, axis=-1), mode="RGB")


def build_inspection_sheet(
    pairs: list[tuple[str, Image.Image, Image.Image]],
    out_path: str | Path,
    scale: int = 3,
) -> Path:
    """Create a zoomed side-by-side (raw vs cleaned on checkerboard) QA sheet for eye checks."""
    out = Path(out_path)
    if not pairs:
        return out

    max_w = max(max(a.width, b.width) for _, a, b in pairs) * scale
    max_h = max(max(a.height, b.height) for _, a, b in pairs) * scale
    pad = 12
    label_h = 16
    row_h = max_h + label_h + pad
    sheet_w = pad * 3 + max_w * 2
    sheet_h = pad + row_h * len(pairs)

    sheet = Image.new("RGB", (sheet_w, sheet_h), (28, 30, 36))
    draw = ImageDraw.Draw(sheet)

    for idx, (name, raw_img, clean_img) in enumerate(pairs):
        y_top = pad + idx * row_h
        draw.text((pad, y_top), f"{name} | RAW (left) vs CLEANED (right)", fill=(235, 240, 248))
        y_img = y_top + label_h

        for col, sprite in enumerate([raw_img, clean_img]):
            x_img = pad + col * (max_w + pad)
            bg = _checkerboard(max_w, max_h, cell=6)
            zoomed = sprite.resize(
                (sprite.width * scale, sprite.height * scale), resample=Image.NEAREST
            )
            bg.paste(zoomed, (0, 0), zoomed)
            sheet.paste(bg, (x_img, y_img))

    sheet.save(out)
    return out


def clean_manifest_batch(
    manifest_path: str | Path,
    plate_path: str | Path,
    rules_path: str | Path | None,
    out_dir: str | Path,
) -> dict[str, Any]:
    """Apply per-prop cleanup rules to an extracted manifest and generate inspection_sheet.png."""
    manifest_file = Path(manifest_path)
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    src_dir = manifest_file.parent
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    with Image.open(plate_path) as p_img:
        plate_arr = np.asarray(p_img.convert("RGB"), dtype=np.uint8)

    rules_by_name: dict[str, dict[str, Any]] = {}
    if rules_path is not None and Path(rules_path).exists():
        raw_rules = json.loads(Path(rules_path).read_text(encoding="utf-8"))
        for prop in raw_rules.get("props", []):
            rules_by_name[prop["name"]] = prop.get("cleanup", {})

    cleaned_entries: list[dict[str, Any]] = []
    qa_pairs: list[tuple[str, Image.Image, Image.Image]] = []

    for entry in manifest.get("sprites", []):
        name = entry["name"]
        raw_img = Image.open(src_dir / entry["file"]).convert("RGBA")
        raw_arr = np.asarray(raw_img, dtype=np.uint8)
        x, y = int(entry["x"]), int(entry["y"])
        h, w = raw_arr.shape[:2]
        plate_patch = plate_arr[y : y + h, x : x + w]

        rule = rules_by_name.get(name, {})
        cleaned_arr, dx, dy, stats = clean_sprite(
            raw_arr,
            plate_patch,
            trim_top=int(rule.get("trim_top", 0)),
            trim_bottom=int(rule.get("trim_bottom", 0)),
            trim_left=int(rule.get("trim_left", 0)),
            trim_right=int(rule.get("trim_right", 0)),
            drop_colors=rule.get("drop_colors") or [],
            color_tolerance=float(rule.get("color_tolerance", 36.0)),
            border_only=bool(rule.get("border_only", True)),
            remove_shadow=bool(rule.get("remove_shadow", False)),
            remove_glow=bool(rule.get("remove_glow", False)),
            border_depth=int(rule.get("border_depth", 2)),
        )

        cleaned_img = Image.fromarray(cleaned_arr, mode="RGBA")
        out_file = out / f"{name}.png"
        cleaned_img.save(out_file)
        qa_pairs.append((name, raw_img, cleaned_img))

        cleaned_entries.append(
            {
                "name": name,
                "file": out_file.name,
                "x": x + dx,
                "y": y + dy,
                "width": int(cleaned_arr.shape[1]),
                "height": int(cleaned_arr.shape[0]),
                "opaque_pixels": int((cleaned_arr[..., 3] > 0).sum()),
                "cleanup_stats": stats,
            }
        )

    qa_sheet = build_inspection_sheet(qa_pairs, out / "inspection_sheet.png")
    out_manifest = {
        "scene": manifest.get("scene"),
        "plate": str(plate_path),
        "canvas_size": manifest.get("canvas_size"),
        "inspection_sheet": str(qa_sheet),
        "sprites": cleaned_entries,
    }
    (out / "scene_manifest.json").write_text(json.dumps(out_manifest, indent=2), encoding="utf-8")
    return out_manifest
