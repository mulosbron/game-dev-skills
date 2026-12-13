"""Step 6: Slice MxN animated sprite sheets, remove flat bg, flip mismatched cells, and verify pixel scale."""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


def _flood_remove_background(rgb: np.ndarray, tolerance: float = 24.0) -> np.ndarray:
    """Remove outer uniform background by flood-filling from cell corners."""
    h, w = rgb.shape[:2]
    corners = [rgb[0, 0], rgb[0, w - 1], rgb[h - 1, 0], rgb[h - 1, w - 1]]
    bg_color = np.median(np.stack(corners, axis=0), axis=0).astype(np.float64)

    dist = np.linalg.norm(rgb.astype(np.float64) - bg_color, axis=-1)
    is_bg_candidate = dist <= tolerance

    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    for sx, sy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if is_bg_candidate[sy, sx] and not visited[sy, sx]:
            visited[sy, sx] = True
            q.append((sy, sx))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg_candidate[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., :3] = rgb
    rgba[..., 3] = (~visited).astype(np.uint8) * 255
    return rgba


def slice_sprite_sheet(
    sheet_path: str | Path,
    out_dir: str | Path,
    *,
    rows: int = 2,
    cols: int = 2,
    bg_tolerance: float = 24.0,
    flip_cells: list[int] | None = None,
    target_height: int | None = None,
    rescale_to_target: bool = False,
    frame_duration_ms: int = 160,
    prefix: str = "frame",
) -> dict[str, Any]:
    """Slice an MxN AI-generated sprite sheet into clean RGBA frames, a strip, and an animated GIF.

    `flip_cells` uses 0-based row-major indices (e.g., [0, 1, 2] flips the first three poses).
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    flip_set = set(flip_cells or [])

    with Image.open(sheet_path) as img:
        has_alpha = img.mode in ("RGBA", "LA") or "transparency" in img.info
        rgba_full = np.asarray(img.convert("RGBA"), dtype=np.uint8)

    full_h, full_w = rgba_full.shape[:2]
    cell_h = full_h // rows
    cell_w = full_w // cols

    cropped_frames: list[Image.Image] = []
    frame_meta: list[dict[str, Any]] = []

    idx = 0
    for r in range(rows):
        for c in range(cols):
            cell = rgba_full[r * cell_h : (r + 1) * cell_h, c * cell_w : (c + 1) * cell_w]
            if has_alpha and (cell[..., 3] == 0).any():
                rgba = cell.copy()
            else:
                rgba = _flood_remove_background(cell[..., :3], tolerance=bg_tolerance)

            ys, xs = np.nonzero(rgba[..., 3] > 0)
            if len(ys) > 0:
                crop = rgba[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
            else:
                crop = rgba

            pil_frame = Image.fromarray(crop, mode="RGBA")
            flipped = idx in flip_set
            if flipped:
                pil_frame = pil_frame.transpose(Image.FLIP_LEFT_RIGHT)

            orig_h = pil_frame.height
            if rescale_to_target and target_height and orig_h > 0 and orig_h != target_height:
                new_w = max(1, round(pil_frame.width * (target_height / orig_h)))
                pil_frame = pil_frame.resize((new_w, target_height), resample=Image.NEAREST)

            frame_file = out / f"{prefix}_{idx:02d}.png"
            pil_frame.save(frame_file)
            cropped_frames.append(pil_frame)

            scale_ratio = (
                round(orig_h / float(target_height), 2) if target_height and target_height > 0 else None
            )
            frame_meta.append(
                {
                    "index": idx,
                    "row": r,
                    "col": c,
                    "file": frame_file.name,
                    "original_height": orig_h,
                    "width": pil_frame.width,
                    "height": pil_frame.height,
                    "flipped_horizontal": flipped,
                    "scale_ratio_vs_target": scale_ratio,
                }
            )
            idx += 1

    # Pack into a uniform-cell horizontal sprite strip (bottom-centered for grounded walk cycles)
    max_w = max(f.width for f in cropped_frames)
    max_h = max(f.height for f in cropped_frames)
    strip = Image.new("RGBA", (max_w * len(cropped_frames), max_h), (0, 0, 0, 0))
    uniform_frames: list[Image.Image] = []

    for i, frame in enumerate(cropped_frames):
        cell_img = Image.new("RGBA", (max_w, max_h), (0, 0, 0, 0))
        ox = (max_w - frame.width) // 2
        oy = max_h - frame.height
        cell_img.paste(frame, (ox, oy), frame)
        strip.paste(cell_img, (i * max_w, 0), cell_img)
        uniform_frames.append(cell_img)

    strip_path = out / f"{prefix}_strip.png"
    strip.save(strip_path)

    gif_path = out / f"{prefix}_preview.gif"
    uniform_frames[0].save(
        gif_path,
        save_all=True,
        append_images=uniform_frames[1:],
        duration=frame_duration_ms,
        loop=0,
        disposal=2,
    )

    scale_warning = None
    if target_height:
        avg_h = sum(m["original_height"] for m in frame_meta) / max(1, len(frame_meta))
        drift = abs(avg_h - target_height) / float(target_height)
        if drift > 0.15 and not rescale_to_target:
            scale_warning = (
                f"Average sliced sprite height ({avg_h:.1f}px) differs from target "
                f"({target_height}px) by {drift * 100:.0f}%. Consider regenerating or passing --rescale."
            )

    summary = {
        "source_sheet": str(sheet_path),
        "grid": [rows, cols],
        "strip": str(strip_path),
        "preview_gif": str(gif_path),
        "uniform_cell_size": [max_w, max_h],
        "target_height": target_height,
        "scale_warning": scale_warning,
        "frames": frame_meta,
    }
    (out / "sheet_manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
