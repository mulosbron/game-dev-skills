#!/usr/bin/env python3
"""
Pixel Composer Procedural Pixel VFX Generator & .pxc Inspector (tools/pixel_composer_tool.py).

Project-agnostic CLI & library tool inspired by Pixel Composer & its 153-project Gallery:
- `recipes`: Lists 8 gallery-inspired procedural node-graph VFX archetypes
  (black_hole, fire_tornado, spiral_fireball, spatial_arc, lava_rift,
   mach_ring, phoenix_feather, caustics).
- `render`: Generates crisp nearest-neighbor, palette-quantized procedural frames,
  exporting horizontal sprite strips (`<effect>_strip<frames>.png`), optional `.gif`,
  and `_meta.json`.
- `inspect-pxc`: Parses plain or compressed JSON `.pxc` project files.
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import zlib
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

GALLERY_URL = "https://pixel-composer.com/gallery.html"

RECIPES: dict[str, dict[str, Any]] = {
    "black_hole": {
        "name": "Black Hole Accretion Disk",
        "category": "cosmic",
        "gallery_url": GALLERY_URL,
        "palette": ["#090414", "#3b0a45", "#a32858", "#ff8e3c", "#fff5cc"],
        "node_chain": ["Polar UV", "Swirl Vortex", "Radial Ring Mask", "Accretion Warp", "Palette Quantize"],
        "desc": "Rotating relativistic accretion disk around a crisp event-horizon void.",
    },
    "fire_tornado": {
        "name": "Flame Vortex / Fire Tornado",
        "category": "fire",
        "gallery_url": GALLERY_URL,
        "palette": ["#1c0804", "#6e140e", "#c93b14", "#ff9f1c", "#fff3b0"],
        "node_chain": ["Vertical Taper", "Helical Twist", "FBM Turbulence", "Ember Scatter", "Palette Quantize"],
        "desc": "Upward-twisting helical fire column with rising pixel embers.",
    },
    "spiral_fireball": {
        "name": "Spiral Fireball",
        "category": "fire",
        "gallery_url": GALLERY_URL,
        "palette": ["#14050a", "#5c1224", "#c93b2b", "#ffaa33", "#ffffff"],
        "node_chain": ["Log Spiral Arms", "Core Sphere SDF", "Angular Noise", "Palette Quantize"],
        "desc": "Spinning twin-arm flame orb suitable for projectiles and magic casts.",
    },
    "spatial_arc": {
        "name": "Space Shatter Electric Arc",
        "category": "electric",
        "gallery_url": GALLERY_URL,
        "palette": ["#0b041c", "#261447", "#6b2cf5", "#48bfe3", "#ffffff"],
        "node_chain": ["Midpoint Displacement", "Fork Branches", "Shatter Core", "Hard Threshold"],
        "desc": "High-contrast jagged spatial lightning arc with branching discharges.",
    },
    "lava_rift": {
        "name": "Magma Rift Fissure",
        "category": "terrain",
        "gallery_url": GALLERY_URL,
        "palette": ["#1a0a07", "#4f150a", "#a8240c", "#ff6d1f", "#ffe169"],
        "node_chain": ["Jagged Fissure SDF", "Subsurface Pulse", "Magma Bubbles", "Palette Quantize"],
        "desc": "Glowing ground crack pulsing with molten magma and rising sparks.",
    },
    "mach_ring": {
        "name": "Rocket Mach Shock Rings",
        "category": "cosmic",
        "gallery_url": GALLERY_URL,
        "palette": ["#071324", "#183a66", "#2b82c9", "#7ce8ff", "#ffffff"],
        "node_chain": ["Elliptical Shock Rings", "Jet Cone SDF", "Phase Expansion", "Palette Quantize"],
        "desc": "Supersonic shock diamonds and expanding exhaust rings.",
    },
    "phoenix_feather": {
        "name": "Phoenix Feather Plume",
        "category": "fire",
        "gallery_url": GALLERY_URL,
        "palette": ["#1f0510", "#73122a", "#d9381e", "#ff9914", "#fff4b8"],
        "node_chain": ["Curved Spine SDF", "Barb Ripples", "Detached Embers", "Palette Quantize"],
        "desc": "Swaying fiery feather silhouette shedding ascending pixel embers.",
    },
    "caustics": {
        "name": "Underwater Caustics",
        "category": "terrain",
        "gallery_url": GALLERY_URL,
        "palette": ["#041b2d", "#073b5c", "#0f719e", "#48cae4", "#e0fbfc"],
        "node_chain": ["Dual Sine Interference", "Ridge Sharpen", "Tile Wrap", "Palette Quantize"],
        "desc": "Seamless tileable underwater caustic light lattice.",
    },
}


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.strip().lstrip("#")
    if len(h) != 6:
        raise ValueError(f"Invalid hex color '{hex_color}'. Expected #RRGGBB.")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _quantize_scalar_to_rgba(field: np.ndarray, palette_hex: list[str], alpha_threshold: float = 0.08) -> np.ndarray:
    """Map [0..1] intensity field to crisp nearest-neighbor quantized RGBA pixels."""
    h, w = field.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    stops = np.array([_hex_to_rgb(c) for c in palette_hex], dtype=np.uint8)
    n_stops = len(stops)

    clamped = np.clip(field, 0.0, 1.0)
    mask = clamped > alpha_threshold
    if not np.any(mask):
        return rgba

    norm = np.clip((clamped[mask] - alpha_threshold) / max(1e-6, 1.0 - alpha_threshold), 0.0, 0.9999)
    idx = np.floor(norm * n_stops).astype(np.int32)
    rgba[mask, :3] = stops[idx]
    rgba[mask, 3] = 255
    return rgba


def _value_noise(nx: np.ndarray, ny: np.ndarray, seed: int) -> np.ndarray:
    """Deterministic coarse grid value noise sampled with nearest/bilinear-free math."""
    gx = np.floor(nx).astype(np.int32)
    gy = np.floor(ny).astype(np.int32)
    fx = nx - gx
    fy = ny - gy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)

    def h2(ix: np.ndarray, iy: np.ndarray) -> np.ndarray:
        n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
        n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

    a = h2(gx, gy)
    b = h2(gx + 1, gy)
    c = h2(gx, gy + 1)
    d = h2(gx + 1, gy + 1)
    return a * (1 - ux) * (1 - uy) + b * ux * (1 - uy) + c * (1 - ux) * uy + d * ux * uy


def _draw_segment(field: np.ndarray, x0: float, y0: float, x1: float, y1: float, val: float, radius: float = 1.0) -> None:
    """Rasterize a crisp pixel line segment onto a 2D intensity field."""
    h, w = field.shape
    steps = max(2, int(max(abs(x1 - x0), abs(y1 - y0)) * 2.0))
    xs = np.linspace(x0, x1, steps)
    ys = np.linspace(y0, y1, steps)
    r_int = int(math.ceil(radius))
    for px, py in zip(xs, ys):
        ix, iy = int(round(px)), int(round(py))
        for dy in range(-r_int, r_int + 1):
            for dx in range(-r_int, r_int + 1):
                nx, ny = ix + dx, iy + dy
                if 0 <= nx < w and 0 <= ny < h and (dx * dx + dy * dy) <= radius * radius + 0.25:
                    field[ny, nx] = max(field[ny, nx], val)


def _render_frame(effect: str, size: int, frame_idx: int, total_frames: int, seed: int) -> np.ndarray:
    """Compute a single normalized [0..1] intensity frame for the given effect."""
    t = frame_idx / max(1, total_frames)
    phase = t * 2.0 * math.pi
    coords = np.linspace(-1.0, 1.0, size, dtype=np.float32)
    xx, yy = np.meshgrid(coords, coords)
    rr = np.sqrt(xx * xx + yy * yy) + 1e-6
    ang = np.arctan2(yy, xx)
    rng = np.random.default_rng(seed + frame_idx * 97)

    if effect == "black_hole":
        tilt_y = yy * 1.45
        r_ell = np.sqrt(xx * xx + tilt_y * tilt_y) + 1e-6
        swirl = ang + 3.2 / (r_ell + 0.22) - phase
        arms = 0.5 + 0.5 * np.sin(3.0 * swirl + 2.5 * _value_noise(xx * 5.0 + t * 2.0, yy * 5.0, seed))
        ring = np.exp(-((r_ell - 0.52) ** 2) / 0.045)
        halo = np.exp(-((rr - 0.34) ** 2) / 0.015) * 0.65
        field = ring * (0.45 + 0.55 * arms) + halo
        field[rr < 0.24] = 0.0
        return np.clip(field, 0.0, 1.0)

    if effect == "fire_tornado":
        y_norm = (1.0 - yy) * 0.5
        width = 0.14 + 0.42 * y_norm
        helix = 0.22 * np.sin(y_norm * 10.0 - phase) * (0.3 + 0.7 * y_norm)
        dx = xx - helix
        noise = _value_noise(xx * 6.0 + t * 3.0, yy * 6.0 + t * 5.0, seed)
        col = np.exp(-(dx * dx) / (width * width * 0.45)) * (0.55 + 0.45 * noise)
        col *= np.clip(1.0 - (yy * yy) ** 2, 0.0, 1.0)
        for _ in range(10):
            ex = int(rng.integers(int(size * 0.2), int(size * 0.8)))
            ey = int(rng.integers(int(size * 0.05), int(size * 0.85)))
            col[ey, ex] = max(col[ey, ex], 0.92)
        return np.clip(col, 0.0, 1.0)

    if effect == "spiral_fireball":
        swirl = ang * 3.0 - rr * 7.5 + phase
        arms = np.clip(0.5 + 0.5 * np.sin(swirl), 0.0, 1.0) ** 1.4
        core = np.exp(-(rr * rr) / 0.11)
        envelope = np.clip(1.0 - rr / 0.92, 0.0, 1.0)
        noise = _value_noise(xx * 5.0 - math.cos(phase), yy * 5.0 - math.sin(phase), seed)
        return np.clip(core + envelope * arms * (0.55 + 0.45 * noise), 0.0, 1.0)

    if effect == "spatial_arc":
        field = np.zeros((size, size), dtype=np.float32)
        cx, cy = size * 0.5, size * 0.5
        for arm in range(4):
            base_a = phase + arm * (math.pi * 0.5) + rng.uniform(-0.25, 0.25)
            px, py = cx, cy
            segs = 6
            for s in range(1, segs + 1):
                rad = (s / segs) * (size * 0.44)
                jitter_a = base_a + rng.uniform(-0.45, 0.45)
                nx = cx + math.cos(jitter_a) * rad
                ny = cy + math.sin(jitter_a) * rad
                _draw_segment(field, px, py, nx, ny, 1.0 - s * 0.1, radius=1.1 if s < 3 else 0.7)
                if s in (2, 4) and rng.random() > 0.3:
                    ba = jitter_a + rng.choice([-0.7, 0.7])
                    bx = nx + math.cos(ba) * (size * 0.16)
                    by = ny + math.sin(ba) * (size * 0.16)
                    _draw_segment(field, nx, ny, bx, by, 0.65, radius=0.6)
                px, py = nx, ny
        core = np.exp(-(rr * rr) / 0.03)
        return np.clip(np.maximum(field, core), 0.0, 1.0)

    if effect == "lava_rift":
        jag = 0.18 * np.sin(yy * 7.0 + seed) + 0.10 * (_value_noise(xx * 4.0, yy * 8.0, seed) - 0.5)
        dist = np.abs(xx - jag) + np.maximum(0.0, np.abs(yy) - 0.82) * 2.5
        pulse = 0.78 + 0.22 * math.sin(phase + yy * 4.0)
        field = np.exp(-(dist * dist) / 0.025) * pulse
        return np.clip(field, 0.0, 1.0)

    if effect == "mach_ring":
        field = np.zeros((size, size), dtype=np.float32)
        for ring_i in range(3):
            prog = (t + ring_i / 3.0) % 1.0
            ry = 0.75 - prog * 1.45
            rx_scale = 0.22 + prog * 0.52
            d_ring = np.sqrt((xx / rx_scale) ** 2 + ((yy - ry) / (rx_scale * 0.35)) ** 2)
            ring = np.exp(-((d_ring - 1.0) ** 2) / 0.06) * (1.0 - prog * 0.65)
            field = np.maximum(field, ring)
        plume = np.exp(-(xx * xx) / 0.04) * np.clip(1.0 - np.abs(yy - 0.1) * 1.1, 0.0, 1.0) * 0.7
        return np.clip(np.maximum(field, plume), 0.0, 1.0)

    if effect == "phoenix_feather":
        spine_x = 0.22 * np.sin(yy * 2.5 + phase)
        barb = 0.08 * np.sin(yy * 18.0 - phase * 2.0)
        width = 0.30 * np.clip(1.0 - yy * yy, 0.0, 1.0) + 0.04
        dist = np.abs(xx - spine_x) / np.maximum(0.05, width + barb * 0.3)
        feather = np.exp(-(dist * dist) * 2.2) * np.clip(1.0 - np.abs(yy) * 1.08, 0.0, 1.0)
        spine = np.exp(-((xx - spine_x) ** 2) / 0.004) * np.clip(1.0 - np.abs(yy), 0.0, 1.0)
        return np.clip(np.maximum(feather, spine), 0.0, 1.0)

    if effect == "caustics":
        u = xx * math.pi * 2.0
        v = yy * math.pi * 2.0
        w1 = np.sin(u * 2.0 + math.sin(v * 2.0 + phase) + phase)
        w2 = np.cos(v * 2.0 + math.cos(u * 2.0 - phase) - phase)
        ridge = 1.0 - np.abs(w1 + w2) * 0.55
        return np.clip(ridge ** 2.2, 0.0, 1.0)

    raise ValueError(f"Unknown effect '{effect}'.")


def list_recipes(category: str = "all") -> dict[str, Any]:
    """Return available Pixel Composer gallery-inspired recipes."""
    items = []
    for key, info in RECIPES.items():
        if category != "all" and info["category"] != category:
            continue
        items.append({"id": key, **info})
    return {
        "tool": "pixel_composer_recipes",
        "ok": True,
        "category": category,
        "count": len(items),
        "gallery_url": GALLERY_URL,
        "recipes": items,
    }


def render_vfx(
    effect: str,
    out_dir: str,
    frames: int = 12,
    size: int = 64,
    palette: str = "",
    seed: int = 42,
    export_gif: bool = False,
) -> dict[str, Any]:
    """Render a crisp nearest-neighbor horizontal _stripN.png (+ optional GIF & metadata)."""
    if effect not in RECIPES:
        return {
            "tool": "pixel_composer_render",
            "ok": False,
            "error": f"Unknown effect '{effect}'. Valid effects: {sorted(RECIPES.keys())}",
        }
    if frames < 1 or frames > 64:
        return {"tool": "pixel_composer_render", "ok": False, "error": "frames must be between 1 and 64."}
    if size < 16 or size > 256:
        return {"tool": "pixel_composer_render", "ok": False, "error": "size must be between 16 and 256."}

    recipe = RECIPES[effect]
    palette_list = [p.strip() for p in palette.split(",") if p.strip()] if palette else list(recipe["palette"])
    try:
        for hex_c in palette_list:
            _hex_to_rgb(hex_c)
    except ValueError as exc:
        return {"tool": "pixel_composer_render", "ok": False, "error": str(exc)}

    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    strip_img = Image.new("RGBA", (size * frames, size), (0, 0, 0, 0))
    gif_frames: list[Image.Image] = []

    for i in range(frames):
        field = _render_frame(effect=effect, size=size, frame_idx=i, total_frames=frames, seed=seed)
        rgba = _quantize_scalar_to_rgba(field, palette_list)
        frame_img = Image.fromarray(rgba, mode="RGBA")
        strip_img.paste(frame_img, (i * size, 0))
        if export_gif:
            gif_frames.append(frame_img)

    strip_file = out_path / f"{effect}_strip{frames}.png"
    strip_img.save(strip_file, format="PNG")

    gif_file_str: str | None = None
    if export_gif and gif_frames:
        gif_file = out_path / f"{effect}.gif"
        gif_frames[0].save(
            gif_file,
            save_all=True,
            append_images=gif_frames[1:],
            duration=80,
            loop=0,
            disposal=2,
        )
        gif_file_str = str(gif_file)

    meta = {
        "effect": effect,
        "recipe_name": recipe["name"],
        "category": recipe["category"],
        "frames": frames,
        "frame_size": [size, size],
        "strip_dimensions": [size * frames, size],
        "palette": palette_list,
        "seed": seed,
        "resampling": "NEAREST (crisp pixel grid)",
        "strip_path": str(strip_file),
        "gif_path": gif_file_str,
        "gallery_url": GALLERY_URL,
    }
    meta_file = out_path / f"{effect}_meta.json"
    meta_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    return {"tool": "pixel_composer_render", "ok": True, **meta, "meta_path": str(meta_file)}


def _load_pxc_json(file_path: str) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Decode a .pxc file from UTF-8 JSON, gzip+JSON, or zlib+JSON."""
    p = Path(file_path)
    if not p.exists():
        return None, {"ok": False, "error": f"File not found: {p}"}

    raw = p.read_bytes()
    decoded_text: str | None = None
    encoding_kind = "json"

    for kind, decoder in (
        ("json", lambda b: b.decode("utf-8-sig")),
        ("gzip+json", lambda b: gzip.decompress(b).decode("utf-8-sig")),
        ("zlib+json", lambda b: zlib.decompress(b).decode("utf-8-sig")),
    ):
        try:
            decoded_text = decoder(raw)
            encoding_kind = kind
            break
        except Exception:
            continue

    if decoded_text is None:
        return None, {
            "ok": False,
            "file": str(p),
            "file_size_bytes": len(raw),
            "error": "Could not decode .pxc as UTF-8 JSON, gzip-compressed JSON, or zlib-compressed JSON.",
        }

    try:
        data = json.loads(decoded_text)
    except json.JSONDecodeError as exc:
        return None, {"ok": False, "file": str(p), "error": f"Invalid JSON: {exc}"}

    return data, {"ok": True, "file": str(p), "encoding": encoding_kind}


def _iter_pxc_nodes(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize Pixel Composer node list or dict collections into node dicts."""
    nodes_raw = data.get("nodes") or data.get("Nodes") or []
    result: list[dict[str, Any]] = []
    if isinstance(nodes_raw, list):
        for n in nodes_raw:
            if isinstance(n, dict):
                result.append(n)
    elif isinstance(nodes_raw, dict):
        for k, v in nodes_raw.items():
            if isinstance(v, dict):
                merged = {"id": k, **v}
                result.append(merged)
    return result


def inspect_pxc_file(file_path: str) -> dict[str, Any]:
    """Inspect a Pixel Composer (.pxc) file stored as plain JSON or gzip/zlib-compressed JSON."""
    data, meta = _load_pxc_json(file_path)
    if data is None:
        return {"tool": "pixel_composer_inspect_pxc", **meta}

    nodes = _iter_pxc_nodes(data)
    node_summaries = [
        {
            "name": n.get("name") or n.get("iname") or n.get("id"),
            "type": n.get("type") or n.get("nodeType"),
        }
        for n in nodes[:50]
    ]

    return {
        "tool": "pixel_composer_inspect_pxc",
        "ok": True,
        "file": meta["file"],
        "encoding": meta["encoding"],
        "version": data.get("version") or data.get("save_version"),
        "canvas": data.get("surface_size") or data.get("dimension") or data.get("canvas"),
        "frames": data.get("animator", {}).get("frames_total") if isinstance(data.get("animator"), dict) else data.get("frames"),
        "node_count": len(nodes),
        "nodes_preview": node_summaries,
    }


NOISE_KEYWORDS = (
    "noise", "perlin", "simplex", "fbm", "cellular", "voronoi",
    "turbulence", "displace", "warp", "swirl", "curl", "ridged",
)
COLOR_KEYWORDS = (
    "palette", "gradient", "ramp", "posterize", "quantize",
    "threshold", "level", "color", "remap", "dither",
)


def _extract_scalar_params(node: dict[str, Any]) -> dict[str, Any]:
    """Extract compact scalar parameters from a node's inputs or properties."""
    params: dict[str, Any] = {}
    raw_inputs = node.get("inputs") or node.get("params") or node.get("properties") or {}
    items = raw_inputs.items() if isinstance(raw_inputs, dict) else []
    for key, val in items:
        if isinstance(val, (int, float, str, bool)):
            params[str(key)] = val
        elif isinstance(val, dict):
            for sub_k in ("value", "raw_value", "val", "def"):
                if sub_k in val and isinstance(val[sub_k], (int, float, str, bool)):
                    params[str(key)] = val[sub_k]
                    break
    return params


def _extract_colors_or_stops(obj: Any) -> list[Any]:
    """Recursively collect hex colors or gradient stop lists from a color-mapping node."""
    found: list[Any] = []
    if isinstance(obj, str):
        if obj.startswith("#") and len(obj) in (4, 7, 9):
            found.append(obj)
    elif isinstance(obj, list):
        for item in obj[:24]:
            found.extend(_extract_colors_or_stops(item))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("colors", "palette", "stops", "keys") and isinstance(v, list):
                found.extend(v[:16])
            else:
                found.extend(_extract_colors_or_stops(v))
    return found[:16]


def dissect_pxc_file(file_path: str) -> dict[str, Any]:
    """Dissect a .pxc project's noise stack, color-ramp mapping, and animation curves for shader replication."""
    data, meta = _load_pxc_json(file_path)
    if data is None:
        return {"tool": "pixel_composer_dissect_pxc", **meta}

    nodes = _iter_pxc_nodes(data)
    noise_stack: list[dict[str, Any]] = []
    color_mapping: list[dict[str, Any]] = []
    animated_nodes: list[dict[str, Any]] = []

    for node in nodes:
        n_name = str(node.get("name") or node.get("iname") or node.get("id") or "")
        n_type = str(node.get("type") or node.get("nodeType") or "")
        haystack = f"{n_name} {n_type}".lower()

        if any(kw in haystack for kw in NOISE_KEYWORDS):
            noise_stack.append({
                "name": n_name,
                "type": n_type,
                "params": _extract_scalar_params(node),
            })

        if any(kw in haystack for kw in COLOR_KEYWORDS):
            color_mapping.append({
                "name": n_name,
                "type": n_type,
                "params": _extract_scalar_params(node),
                "stops_or_colors": _extract_colors_or_stops(node),
            })

        # Detect keyframed/animated inputs or curve definitions
        raw_inputs = node.get("inputs") or node.get("params") or {}
        anim_fields: list[str] = []
        if isinstance(raw_inputs, dict):
            for k, v in raw_inputs.items():
                if isinstance(v, dict) and (
                    v.get("anim") or v.get("animated") or v.get("keyframes") or v.get("curve") or v.get("timeline")
                ):
                    anim_fields.append(str(k))
        elif isinstance(raw_inputs, list):
            for idx, v in enumerate(raw_inputs):
                if isinstance(v, dict) and (v.get("anim") or v.get("animated") or v.get("keyframes") or v.get("curve")):
                    anim_fields.append(str(v.get("name") or idx))

        if node.get("keyframes") or node.get("curves") or anim_fields:
            animated_nodes.append({
                "name": n_name,
                "type": n_type,
                "animated_inputs": anim_fields,
                "has_node_curves": bool(node.get("keyframes") or node.get("curves")),
            })

    animator = data.get("animator") if isinstance(data.get("animator"), dict) else {}
    frames_total = animator.get("frames_total") or data.get("frames")
    fps = animator.get("framerate") or animator.get("fps") or data.get("fps")
    connections = data.get("connections") or data.get("links") or data.get("wires") or []
    connections_count = len(connections) if isinstance(connections, (list, dict)) else 0

    animation_curves = {
        "frames_total": frames_total,
        "fps": fps,
        "animated_nodes": animated_nodes,
    }

    noise_summary = ", ".join(f"{n['type'] or n['name']}({n['params']})" for n in noise_stack) or "none detected"
    color_summary = ", ".join(f"{c['type'] or c['name']}(stops={c['stops_or_colors']})" for c in color_mapping) or "none detected"
    anim_summary = f"frames={frames_total}, fps={fps}, animated_nodes={len(animated_nodes)}"

    shader_replication_brief = (
        "Replicate as a crisp nearest-neighbor pixel shader (NO smoothstep/bilinear blur on final palette): "
        f"[1] Noise Stack: {noise_summary}. "
        f"[2] Color/Level Mapping: {color_summary}. "
        f"[3] Animation Curves: {anim_summary}. "
        "Snap UVs to integer virtual texels before noise evaluation and step-quantize scalar intensity through the discrete palette stops."
    )

    return {
        "tool": "pixel_composer_dissect_pxc",
        "ok": True,
        "file": meta["file"],
        "encoding": meta["encoding"],
        "node_count": len(nodes),
        "connections_count": connections_count,
        "noise_stack": noise_stack,
        "color_mapping": color_mapping,
        "animation_curves": animation_curves,
        "shader_replication_brief": shader_replication_brief,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Pixel Composer Procedural Pixel VFX Generator & .pxc Inspector")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_rec = sub.add_parser("recipes", help="List Pixel Composer gallery-inspired VFX recipes")
    p_rec.add_argument("--category", default="all", choices=["all", "cosmic", "fire", "electric", "terrain"])
    p_rec.add_argument("--json", action="store_true")

    p_ren = sub.add_parser("render", help="Render nearest-neighbor procedural pixel VFX _stripN.png")
    p_ren.add_argument("--effect", required=True, choices=sorted(RECIPES.keys()))
    p_ren.add_argument("--out-dir", required=True)
    p_ren.add_argument("--frames", type=int, default=12)
    p_ren.add_argument("--size", type=int, default=64)
    p_ren.add_argument("--palette", default="", help="Comma-separated #RRGGBB hex stops")
    p_ren.add_argument("--seed", type=int, default=42)
    p_ren.add_argument("--gif", action="store_true", help="Also write animated .gif preview")
    p_ren.add_argument("--json", action="store_true")

    p_insp = sub.add_parser("inspect-pxc", help="Inspect a .pxc node project file")
    p_insp.add_argument("file", help="Path to .pxc file")
    p_insp.add_argument("--json", action="store_true")

    p_dis = sub.add_parser("dissect-pxc", help="Extract noise stack, color mapping & animation curves from .pxc for shader replication")
    p_dis.add_argument("file", help="Path to .pxc file")
    p_dis.add_argument("--json", action="store_true")
    return parser


def main() -> int:
    args = _build_parser().parse_args()
    if args.cmd == "recipes":
        res = list_recipes(category=args.category)
    elif args.cmd == "render":
        res = render_vfx(
            effect=args.effect,
            out_dir=args.out_dir,
            frames=args.frames,
            size=args.size,
            palette=args.palette,
            seed=args.seed,
            export_gif=args.gif,
        )
    elif args.cmd == "dissect-pxc":
        res = dissect_pxc_file(args.file)
    else:
        res = inspect_pxc_file(args.file)

    print(json.dumps(res, indent=2))
    return 0 if res.get("ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
