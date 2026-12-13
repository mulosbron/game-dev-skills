#!/usr/bin/env python3
"""
Offline UV-mapped sprite baker, skin fitter, CPU renderer, and verifier.

Based on the SpriteCook UV-mapped sprite workflow:
- Frame 0 is the color texture.
- Each lookup frame is RGBA uint8:
    R = x address in frame 0 (0..255)
    G = y address in frame 0 (0..255)
    B = 255 on outline/line-art pixels, 0 otherwise
    A = 255 on body pixels, 128 in the 5 px margin around frame 0, 0 empty

Requires: numpy, scipy, Pillow
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, distance_transform_edt, label, uniform_filter

# Tuned default constants (in art pixels)
RADIUS = 10          # Max search radius (px) from frame 0
PATCH = 5            # Patch box size (5 x 5)
ALPHA_WEIGHT = 160.0 # Weight of solid mask in feature vector (RGB is 0..255)
MOVE_COST = 6.0      # Cost per px^2 of movement
SMOOTH_COST = 60.0   # Cost per px^2 of disagreeing with 5 x 5 neighbor median
ROUNDS = 2           # Smoothing rounds
LINE_TOLERANCE = 24  # Max per-channel diff from outline color to flag line art
LINE_SHARE = 0.03    # Min share of solid pixels for outline color candidate
MARGIN = 5           # Euclidean px margin outside frame 0 for small skin extras
MAX_SHIFT = 3        # Max whole-pixel shift (px) in fit_skin (never scales)
SMALL_GAP = 4        # Interior empty patches <= this many px (or 1 px thin) get filled


def solid_only(frame: np.ndarray) -> np.ndarray:
    """Alpha under 128 counts as empty; 128+ becomes fully opaque 255."""
    f = frame.astype(np.uint8, copy=True)
    empty = f[..., 3] < 128
    f[empty] = 0
    f[~empty, 3] = 255
    return f


def outline_color(frame: np.ndarray, share: float = LINE_SHARE) -> np.ndarray:
    """Return the darkest RGB color covering at least `share` of solid pixels."""
    solid = frame[..., 3] > 0
    if not solid.any():
        return np.array([0, 0, 0], dtype=np.uint8)
    cols, counts = np.unique(frame[solid][:, :3], axis=0, return_counts=True)
    common = counts >= max(4, solid.sum() * share)
    if not common.any():
        k = min(8, len(counts))
        common = counts >= np.sort(counts)[-k]
    candidates = cols[common]
    luma = candidates @ np.array([0.3, 0.59, 0.11])
    return candidates[int(np.argmin(luma))].astype(np.uint8)


def features(frame: np.ndarray) -> np.ndarray:
    """Build 4-channel matching features: RGB where solid, plus solid * ALPHA_WEIGHT."""
    solid = (frame[..., 3] > 0).astype(np.float32)
    rgb = frame[..., :3].astype(np.float32) * solid[..., None]
    alpha_feat = solid[..., None] * ALPHA_WEIGHT
    return np.concatenate([rgb, alpha_feat], axis=-1)


def shifted(arr: np.ndarray, dy: int, dx: int, fill_value=0) -> np.ndarray:
    """Shift array so result[y, x] = arr[y + dy, x + dx], with out-of-bounds filled."""
    h, w = arr.shape[:2]
    out = np.full_like(arr, fill_value)
    src_y0 = max(0, dy)
    src_y1 = min(h, h + dy)
    src_x0 = max(0, dx)
    src_x1 = min(w, w + dx)
    dst_y0 = max(0, -dy)
    dst_y1 = dst_y0 + (src_y1 - src_y0)
    dst_x0 = max(0, -dx)
    dst_x1 = dst_x0 + (src_x1 - src_x0)
    if dst_y1 > dst_y0 and dst_x1 > dst_x0:
        out[dst_y0:dst_y1, dst_x0:dst_x1] = arr[src_y0:src_y1, src_x0:src_x1]
    return out


def neighbor_median(field: np.ndarray, mask: np.ndarray, window: int = PATCH) -> np.ndarray:
    """Per-axis median of a (H, W, 2) vector field over `mask` pixels in a window x window box.
    Pixels with no masked neighbors get 0.
    """
    h, w = field.shape[:2]
    pad = window // 2
    padded_field = np.pad(field.astype(np.float32), ((pad, pad), (pad, pad), (0, 0)), mode="constant")
    padded_mask = np.pad(mask.astype(bool), ((pad, pad), (pad, pad)), mode="constant", constant_values=False)

    vals_y = []
    vals_x = []
    for oy in range(window):
        for ox in range(window):
            m = padded_mask[oy : oy + h, ox : ox + w]
            fy = np.where(m, padded_field[oy : oy + h, ox : ox + w, 0], np.nan)
            fx = np.where(m, padded_field[oy : oy + h, ox : ox + w, 1], np.nan)
            vals_y.append(fy)
            vals_x.append(fx)

    stack_y = np.stack(vals_y, axis=0)
    stack_x = np.stack(vals_x, axis=0)
    has_any = np.any(~np.isnan(stack_y), axis=0)

    med_y = np.zeros((h, w), dtype=np.float32)
    med_x = np.zeros((h, w), dtype=np.float32)
    if has_any.any():
        med_y[has_any] = np.nanmedian(stack_y[:, has_any], axis=0)
        med_x[has_any] = np.nanmedian(stack_x[:, has_any], axis=0)
    return np.stack([med_y, med_x], axis=-1)


def match_frame(fk: np.ndarray, f0: np.ndarray) -> np.ndarray:
    """For every pixel of frame k, return move (dy, dx) to the best-matching solid pixel of frame 0."""
    a = features(fk)
    b = features(f0)
    solid0 = f0[..., 3] > 0
    solidk = fk[..., 3] > 0

    r = range(-RADIUS, RADIUS + 1)
    moves = np.array(
        [(dy, dx) for dy in r for dx in r if dy * dy + dx * dx <= RADIUS * RADIUS],
        dtype=np.int32,
    )
    cost = np.empty((len(moves),) + fk.shape[:2], dtype=np.float32)
    for i, (dy, dx) in enumerate(moves):
        diff_sq = ((a - shifted(b, int(dy), int(dx), 0.0)) ** 2).sum(axis=-1)
        d = uniform_filter(diff_sq, size=PATCH, mode="constant", cval=0.0)
        d += MOVE_COST * float(dy * dy + dx * dx)
        valid0 = shifted(solid0, int(dy), int(dx), False)
        d[~valid0] = 1e9
        cost[i] = d

    best = cost.argmin(axis=0)
    for _ in range(ROUNDS):
        med = neighbor_median(moves[best], solidk, window=PATCH)
        smooth_pen = SMOOTH_COST * ((moves[:, None, None, :] - med[None, ...]) ** 2).sum(axis=-1)
        best = (cost + smooth_pen).argmin(axis=0)
    return moves[best]


def bake(frames: Sequence[np.ndarray]) -> List[np.ndarray]:
    """Bake RGBA lookup frames (uint8) from RGBA animation frames of identical size (<= 256 px)."""
    if not frames:
        raise ValueError("No frames provided to bake().")
    h, w = frames[0].shape[:2]
    if h > 256 or w > 256:
        raise ValueError(f"Frame size {w}x{h} exceeds 256x256 8-bit lookup limit.")

    clean_frames = [solid_only(f) for f in frames]
    f0 = clean_frames[0]
    body0 = f0[..., 3] > 0
    if not body0.any():
        raise ValueError("Frame 0 has no solid pixels (alpha >= 128).")

    line = outline_color(f0).astype(int)
    ys, xs = np.mgrid[0:h, 0:w]

    # Margin spots: empty frame-0 pixels within MARGIN px of body0, tied to nearest body0 pixel
    d0, (ay, ax) = distance_transform_edt(~body0, return_indices=True)
    order = np.argsort(-d0, axis=None)  # farthest first so nearer spots overwrite on collision
    margin_mask = (~body0 & (d0 <= MARGIN)).ravel()[order]
    ey, ex = np.unravel_index(order[margin_mask], (h, w))

    out: List[np.ndarray] = []
    for k, fk in enumerate(clean_frames):
        move = np.zeros((h, w, 2), dtype=np.int32) if k == 0 else match_frame(fk, f0)
        solid = fk[..., 3] > 0
        lk = np.zeros((h, w, 4), dtype=np.uint8)

        lk[solid, 0] = (xs + move[..., 1])[solid]
        lk[solid, 1] = (ys + move[..., 0])[solid]
        is_line = solid & (np.abs(fk[..., :3].astype(int) - line).max(axis=-1) <= LINE_TOLERANCE)
        lk[is_line, 2] = 255
        lk[solid, 3] = 255

        # Track where each frame-0 body pixel moved in frame k
        went = np.zeros((h, w, 2), dtype=np.float64)
        n = np.zeros((h, w), dtype=np.float64)
        np.add.at(went, (lk[solid, 1], lk[solid, 0]), -move[solid])
        np.add.at(n, (lk[solid, 1], lk[solid, 0]), 1.0)
        seen = n > 0
        went[seen] /= n[seen, None]

        if seen.any():
            _, (iy, ix) = distance_transform_edt(~seen, return_indices=True)
            went_filled = went[iy, ix]
        else:
            went_filled = np.zeros((h, w, 2), dtype=np.float64)

        went_smooth = np.rint(neighbor_median(went_filled, body0, window=PATCH)).astype(np.int32)
        py = ey + went_smooth[ay[ey, ex], ax[ey, ex], 0]
        px = ex + went_smooth[ay[ey, ex], ax[ey, ex], 1]
        ok = (py >= 0) & (py < h) & (px >= 0) & (px < w)
        ok[ok] &= ~solid[py[ok], px[ok]]  # body pixels always win

        lk[py[ok], px[ok], 0] = ex[ok].astype(np.uint8)
        lk[py[ok], px[ok], 1] = ey[ok].astype(np.uint8)
        lk[py[ok], px[ok], 3] = 128
        out.append(lk)
    return out


def fit_skin(f0: np.ndarray, skin: np.ndarray) -> Tuple[np.ndarray, dict]:
    """Align a repainted frame-0 skin to f0 (up to +-MAX_SHIFT px, never scaling)
    and fill small (<= SMALL_GAP px) or 1-px-thin empty patches inside f0's outline.
    """
    if f0.shape[:2] != skin.shape[:2]:
        raise ValueError(f"Skin size {skin.shape[1]}x{skin.shape[0]} != frame 0 size {f0.shape[1]}x{f0.shape[0]}.")

    f0_clean = solid_only(f0)
    skin_clean = solid_only(skin)
    body0 = f0_clean[..., 3] > 0

    best_shift = (0, 0)
    best_iou = -1.0
    best_dist_sq = 1e9

    for dy in range(-MAX_SHIFT, MAX_SHIFT + 1):
        for dx in range(-MAX_SHIFT, MAX_SHIFT + 1):
            # Shift skin by (dy, dx): new[y, x] = skin[y - dy, x - dx]
            cand_mask = shifted(skin_clean[..., 3] > 0, -dy, -dx, False)
            inter = int((body0 & cand_mask).sum())
            union = int((body0 | cand_mask).sum())
            iou = inter / union if union > 0 else 0.0
            dist_sq = dy * dy + dx * dx
            if iou > best_iou + 1e-12 or (abs(iou - best_iou) <= 1e-12 and dist_sq < best_dist_sq):
                best_iou = iou
                best_dist_sq = dist_sq
                best_shift = (dy, dx)

    aligned = shifted(skin_clean, -best_shift[0], -best_shift[1], 0)
    skin_solid = aligned[..., 3] > 0

    # Fill 8-connected empty patches inside body0 that are <= SMALL_GAP px or 1 px thin
    gaps = body0 & ~skin_solid
    structure = np.ones((3, 3), dtype=int)
    labeled, num = label(gaps, structure=structure)
    fill_mask = np.zeros_like(gaps)
    cutout_pixels = 0

    for comp_id in range(1, num + 1):
        comp = labeled == comp_id
        size = int(comp.sum())
        # A patch is "only 1 px thick" if 4-connected erosion removes all of it
        is_thin = not binary_erosion(comp).any()
        if size <= SMALL_GAP or is_thin:
            fill_mask |= comp
        else:
            cutout_pixels += size

    fitted = aligned.copy()
    if fill_mask.any() and skin_solid.any():
        _, (ny, nx) = distance_transform_edt(~skin_solid, return_indices=True)
        fitted[fill_mask] = aligned[ny[fill_mask], nx[fill_mask]]

    fitted_solid = fitted[..., 3] > 0
    d0 = distance_transform_edt(~body0)
    extras_mask = fitted_solid & ~body0
    extras_in_margin = int((extras_mask & (d0 <= MARGIN)).sum())
    extras_outside_margin = int((extras_mask & (d0 > MARGIN)).sum())

    line_rgb = outline_color(fitted)
    stats = {
        "shift_dx": int(best_shift[1]),
        "shift_dy": int(best_shift[0]),
        "overlap_iou": round(float(best_iou), 4),
        "filled_gap_pixels": int(fill_mask.sum()),
        "cutout_pixels": int(cutout_pixels),
        "extras_in_margin": extras_in_margin,
        "extras_outside_margin": extras_outside_margin,
        "line_color_rgb": [int(c) for c in line_rgb],
        "line_color_hex": "#{:02x}{:02x}{:02x}".format(*line_rgb),
        "line_color_vec4": [round(float(c) / 255.0, 4) for c in line_rgb] + [1.0],
    }
    return fitted, stats


def apply_lookup(
    lookup: np.ndarray,
    skin: np.ndarray,
    line_rgb: Optional[Sequence[int]] = None,
    use_outline: bool = True,
) -> np.ndarray:
    """CPU equivalent of the UV lookup shader."""
    h, w = lookup.shape[:2]
    out = np.zeros((h, w, 4), dtype=np.uint8)
    active = lookup[..., 3] >= 64  # equivalent to lookup.a >= 0.25
    if not active.any():
        return out

    tx = lookup[..., 0].astype(np.int32)
    ty = lookup[..., 1].astype(np.int32)
    sh, sw = skin.shape[:2]
    in_bounds = active & (tx >= 0) & (tx < sw) & (ty >= 0) & (ty < sh)
    if not in_bounds.any():
        return out

    sampled = np.zeros((h, w, 4), dtype=np.uint8)
    sampled[in_bounds] = skin[ty[in_bounds], tx[in_bounds]]

    visible = in_bounds & (sampled[..., 3] >= 128)  # equivalent to color.a >= 0.5
    out[visible] = sampled[visible]

    if use_outline:
        if line_rgb is None:
            line_rgb = outline_color(skin)
        flagged = visible & (lookup[..., 2] > 127)  # equivalent to lookup.b > 0.5
        out[flagged, :3] = np.array(line_rgb, dtype=np.uint8)
        out[flagged, 3] = 255
    return out


def make_checker_skin(f0: np.ndarray, cell_size: int = 4) -> np.ndarray:
    """Generate a high-contrast checker texture in frame 0's silhouette for QA."""
    f0_clean = solid_only(f0)
    h, w = f0_clean.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w]
    checker = ((ys // cell_size) + (xs // cell_size)) % 2 == 0
    skin = np.zeros((h, w, 4), dtype=np.uint8)
    body = f0_clean[..., 3] > 0
    skin[body & checker] = [240, 75, 75, 255]
    skin[body & ~checker] = [245, 235, 110, 255]
    return skin


def neighbor_score(lookups: Sequence[np.ndarray], max_diff: int = 2) -> Tuple[float, List[float]]:
    """Compute the neighbors-stay-neighbors score across frames 1..N."""
    per_frame: List[float] = []
    for lk in lookups[1:]:
        body = lk[..., 3] == 255
        rx = lk[..., 0].astype(np.int32)
        gy = lk[..., 1].astype(np.int32)

        # Horizontal adjacent solid pairs
        h_pair = body[:, :-1] & body[:, 1:]
        h_ok = h_pair & (np.abs(rx[:, :-1] - rx[:, 1:]) <= max_diff) & (np.abs(gy[:, :-1] - gy[:, 1:]) <= max_diff)

        # Vertical adjacent solid pairs
        v_pair = body[:-1, :] & body[1:, :]
        v_ok = v_pair & (np.abs(rx[:-1, :] - rx[1:, :]) <= max_diff) & (np.abs(gy[:-1, :] - gy[1:, :]) <= max_diff)

        total = int(h_pair.sum() + v_pair.sum())
        good = int(h_ok.sum() + v_ok.sum())
        per_frame.append(good / total if total > 0 else 1.0)
    mean_score = float(np.mean(per_frame)) if per_frame else 1.0
    return mean_score, per_frame


def verify_bake(
    source_frames: Sequence[np.ndarray],
    lookup_frames: Sequence[np.ndarray],
    skin: Optional[np.ndarray] = None,
) -> dict:
    """Run all automated QA checks on baked lookup frames."""
    clean_src = [solid_only(f) for f in source_frames]
    f0 = clean_src[0]
    body0 = f0[..., 3] > 0
    h, w = f0.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w]
    d0 = distance_transform_edt(~body0)

    # 1. Frame 0 identity check
    lk0 = lookup_frames[0]
    lk0_body = lk0[..., 3] == 255
    f0_identity_ok = bool(
        np.array_equal(lk0_body, body0)
        and np.all(lk0[body0, 0] == xs[body0])
        and np.all(lk0[body0, 1] == ys[body0])
    )

    # 2. Body and margin invariants across all frames
    body_exact_ok = True
    body_points_solid0_ok = True
    margin_points_empty0_ok = True
    margin_within_5px_ok = True
    line_art_ratios: List[float] = []

    for src, lk in zip(clean_src, lookup_frames):
        src_body = src[..., 3] > 0
        lk_body = lk[..., 3] == 255
        lk_margin = lk[..., 3] == 128

        if not np.array_equal(lk_body, src_body):
            body_exact_ok = False

        if lk_body.any():
            bx, by = lk[lk_body, 0], lk[lk_body, 1]
            if not np.all(body0[by, bx]):
                body_points_solid0_ok = False
            line_art_ratios.append(float((lk[lk_body, 2] == 255).mean()))

        if lk_margin.any():
            mx, my = lk[lk_margin, 0], lk[lk_margin, 1]
            if np.any(body0[my, mx]):
                margin_points_empty0_ok = False
            if np.any(d0[my, mx] > MARGIN + 1e-6):
                margin_within_5px_ok = False

    # 3. Neighbors-stay-neighbors score
    mean_nb, per_frame_nb = neighbor_score(lookup_frames)

    report = {
        "frame_count": len(lookup_frames),
        "frame_size": [w, h],
        "frame0_identity_ok": f0_identity_ok,
        "body_matches_drawn_frames_ok": body_exact_ok,
        "body_points_to_solid_frame0_ok": body_points_solid0_ok,
        "margin_points_to_empty_frame0_ok": margin_points_empty0_ok,
        "margin_within_radius_ok": margin_within_5px_ok,
        "line_art_body_share_mean": round(float(np.mean(line_art_ratios)), 4) if line_art_ratios else 0.0,
        "neighbors_stay_neighbors_mean": round(mean_nb, 4),
        "neighbors_stay_neighbors_per_frame": [round(s, 4) for s in per_frame_nb],
    }

    if skin is not None:
        skin_clean = solid_only(skin)
        rendered0 = apply_lookup(lk0, skin_clean)
        skin_solid = skin_clean[..., 3] > 0
        extras = skin_solid & ~body0
        within_margin_skin = skin_solid & (body0 | (d0 <= MARGIN))
        report["skin_frame0_alpha_matches_in_margin_ok"] = bool(
            np.array_equal(rendered0[..., 3] > 0, within_margin_skin)
        )
        extras_per_frame = []
        for lk in lookup_frames:
            r = apply_lookup(lk, skin_clean)
            extras_per_frame.append(int(((r[..., 3] > 0) & (lk[..., 3] == 128)).sum()))
        report["skin_total_extras_in_margin"] = int((extras & (d0 <= MARGIN)).sum())
        report["skin_extras_shown_per_frame"] = extras_per_frame

    report["all_core_checks_passed"] = bool(
        f0_identity_ok
        and body_exact_ok
        and body_points_solid0_ok
        and margin_points_empty0_ok
        and margin_within_5px_ok
    )
    return report


# --- Image I/O helpers ---

def load_frames_from_sheet(path: Path, frame_w: int, frame_h: int) -> List[np.ndarray]:
    img = np.array(Image.open(path).convert("RGBA"))
    h, w = img.shape[:2]
    if w % frame_w != 0 or h % frame_h != 0:
        raise ValueError(f"Sheet size {w}x{h} is not divisible by frame size {frame_w}x{frame_h}.")
    frames = []
    for y in range(0, h, frame_h):
        for x in range(0, w, frame_w):
            frames.append(img[y : y + frame_h, x : x + frame_w].copy())
    return frames


def load_frames_from_paths(paths: Sequence[Path]) -> List[np.ndarray]:
    return [np.array(Image.open(p).convert("RGBA")) for p in paths]


def save_sheet(frames: Sequence[np.ndarray], out_path: Path, cols: Optional[int] = None) -> None:
    n = len(frames)
    h, w = frames[0].shape[:2]
    c = cols if cols and cols > 0 else n
    r = (n + c - 1) // c
    sheet = np.zeros((r * h, c * w, 4), dtype=np.uint8)
    for idx, frame in enumerate(frames):
        rr, cc = divmod(idx, c)
        sheet[rr * h : (rr + 1) * h, cc * w : (cc + 1) * w] = frame
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(sheet, mode="RGBA").save(out_path, compress_level=1)


def _load_input_frames(inputs: Sequence[str], frame_w: Optional[int], frame_h: Optional[int]) -> List[np.ndarray]:
    if len(inputs) == 1 and Path(inputs[0]).is_file():
        if not frame_w or not frame_h:
            raise ValueError("--frame-width and --frame-height are required for a sprite sheet input.")
        return load_frames_from_sheet(Path(inputs[0]), frame_w, frame_h)
    paths = [Path(p) for p in inputs]
    if len(paths) == 1 and paths[0].is_dir():
        paths = sorted(p for p in paths[0].iterdir() if p.suffix.lower() == ".png")
    return load_frames_from_paths(paths)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="UV-mapped 2D pixel-art sprite baker and QA tool.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    # bake
    p_bake = sub.add_parser("bake", help="Bake UV lookup frames from a sprite sheet or frame PNGs.")
    p_bake.add_argument("inputs", nargs="+", help="Sprite sheet PNG, directory of PNGs, or list of frame PNGs.")
    p_bake.add_argument("--frame-width", type=int, help="Frame width (required for sprite sheet input).")
    p_bake.add_argument("--frame-height", type=int, help="Frame height (required for sprite sheet input).")
    p_bake.add_argument("--out-sheet", type=Path, required=True, help="Output lookup sprite sheet PNG.")
    p_bake.add_argument("--cols", type=int, default=0, help="Columns in output sheet (default: horizontal strip).")
    p_bake.add_argument("--checker-out", type=Path, help="Optional checker-texture debug sheet PNG.")
    p_bake.add_argument("--meta-out", type=Path, help="Optional JSON metadata/QA summary output.")

    # fit-skin
    p_fit = sub.add_parser("fit-skin", help="Align a repainted frame-0 skin and fill small interior gaps.")
    p_fit.add_argument("frame0", type=Path, help="Original frame 0 PNG (or sprite sheet with --frame-width/--frame-height).")
    p_fit.add_argument("skin", type=Path, help="Repainted skin PNG.")
    p_fit.add_argument("--frame-width", type=int, help="Frame width if frame0 is a sprite sheet.")
    p_fit.add_argument("--frame-height", type=int, help="Frame height if frame0 is a sprite sheet.")
    p_fit.add_argument("--out", type=Path, required=True, help="Output fitted skin PNG.")

    # apply
    p_apply = sub.add_parser("apply", help="CPU shader: render a reskinned sprite sheet from lookup frames + skin.")
    p_apply.add_argument("lookup_sheet", type=Path, help="Baked lookup sprite sheet PNG.")
    p_apply.add_argument("skin", type=Path, help="Fitted skin PNG.")
    p_apply.add_argument("--frame-width", type=int, required=True, help="Frame width.")
    p_apply.add_argument("--frame-height", type=int, required=True, help="Frame height.")
    p_apply.add_argument("--out", type=Path, required=True, help="Output reskinned sprite sheet PNG.")
    p_apply.add_argument("--no-outline", action="store_true", help="Disable outline color override.")

    # verify
    p_ver = sub.add_parser("verify", help="Run automated QA checks on baked lookup frames.")
    p_ver.add_argument("source_sheet", type=Path, help="Original animation sprite sheet PNG.")
    p_ver.add_argument("lookup_sheet", type=Path, help="Baked lookup sprite sheet PNG.")
    p_ver.add_argument("--frame-width", type=int, required=True, help="Frame width.")
    p_ver.add_argument("--frame-height", type=int, required=True, help="Frame height.")
    p_ver.add_argument("--skin", type=Path, help="Optional fitted skin PNG to verify extras and frame-0 alpha.")

    args = parser.parse_args(argv)

    if args.cmd == "bake":
        frames = _load_input_frames(args.inputs, args.frame_width, args.frame_height)
        lookups = bake(frames)
        save_sheet(lookups, args.out_sheet, cols=args.cols or None)
        report = verify_bake(frames, lookups)
        line_rgb = outline_color(solid_only(frames[0]))
        report["source_outline_rgb"] = [int(c) for c in line_rgb]
        if args.checker_out:
            checker_skin = make_checker_skin(frames[0])
            checker_frames = [apply_lookup(lk, checker_skin, use_outline=False) for lk in lookups]
            save_sheet(checker_frames, args.checker_out, cols=args.cols or None)
        if args.meta_out:
            args.meta_out.parent.mkdir(parents=True, exist_ok=True)
            args.meta_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return 0 if report["all_core_checks_passed"] else 1

    if args.cmd == "fit-skin":
        if args.frame_width and args.frame_height:
            f0 = load_frames_from_sheet(args.frame0, args.frame_width, args.frame_height)[0]
        else:
            f0 = np.array(Image.open(args.frame0).convert("RGBA"))
        skin_img = np.array(Image.open(args.skin).convert("RGBA"))
        fitted, stats = fit_skin(f0, skin_img)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(fitted, mode="RGBA").save(args.out, compress_level=1)
        print(json.dumps(stats, indent=2))
        return 0

    if args.cmd == "apply":
        lookups = load_frames_from_sheet(args.lookup_sheet, args.frame_width, args.frame_height)
        skin_img = np.array(Image.open(args.skin).convert("RGBA"))
        rendered = [apply_lookup(lk, skin_img, use_outline=not args.no_outline) for lk in lookups]
        save_sheet(rendered, args.out)
        print(f"Rendered {len(rendered)} frames to {args.out}")
        return 0

    if args.cmd == "verify":
        src = load_frames_from_sheet(args.source_sheet, args.frame_width, args.frame_height)
        lk = load_frames_from_sheet(args.lookup_sheet, args.frame_width, args.frame_height)
        skin_img = np.array(Image.open(args.skin).convert("RGBA")) if args.skin else None
        report = verify_bake(src, lk, skin=skin_img)
        print(json.dumps(report, indent=2))
        return 0 if report["all_core_checks_passed"] else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
