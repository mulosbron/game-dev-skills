#!/usr/bin/env python3
"""CLI wrapper for @xprite/pixelate (rhinoc/xprite-pixelate).

Recovers the real 1x pixel grid of AI-generated or upscaled fake pixel art
and converts ordinary images into clean pixel art using Node.js + @xprite/pixelate.

Subcommands:
  check    Verify Node.js, Pillow, and @xprite/pixelate availability
  recover  Detect and recover true 1x pixel grid from an AI/upscaled sprite
  convert  Convert an ordinary image to pixel art at target dimensions
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
LIBRARY_DIR = REPO_ROOT / "libraries" / "com.github.rhinoc.xprite-pixelate"

NODE_BRIDGE_SCRIPT = r"""
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const cfg = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

async function loadXprite() {
  const candidates = [
    cfg.modulePath,
    path.join(cfg.repoRoot, "node_modules", "@xprite", "pixelate", "dist", "index.js"),
    path.join(cfg.libraryDir, "dist", "index.js"),
    "@xprite/pixelate",
  ].filter(Boolean);
  for (const c of candidates) {
    try {
      if (c.startsWith("@")) {
        return await import(c);
      }
      if (fs.existsSync(c)) {
        const url = new URL("file:///" + c.replace(/\\/g, "/"));
        return await import(url.href);
      }
    } catch (_) {}
  }
  throw new Error(
    "Could not load @xprite/pixelate. Install via `npm install @xprite/pixelate` in game-dev-skills or build libraries/com.github.rhinoc.xprite-pixelate."
  );
}

const xprite = await loadXprite();
if (typeof xprite.preloadWasm === "function") {
  await xprite.preloadWasm();
}

const raw = fs.readFileSync(cfg.rawInput);
let image = {
  width: cfg.width,
  height: cfg.height,
  data: new Uint8ClampedArray(raw.buffer, raw.byteOffset, raw.byteLength),
};

if (cfg.removeBg && typeof xprite.removeBackground === "function") {
  image = xprite.removeBackground(image);
}

let outArt;
let gridInfo = null;

if (cfg.mode === "recover") {
  const grid = xprite.detectWithAlgorithm(image, xprite.PixelationAlgorithm.Auto);
  gridInfo = {
    reliable: Boolean(grid.reliable),
    columns: grid.columns ?? null,
    rows: grid.rows ?? null,
    cellWidth: grid.cellWidth ?? null,
    cellHeight: grid.cellHeight ?? null,
  };
  if (!grid.reliable) {
    console.log(JSON.stringify({ ok: false, error: "No reliable fake-pixel grid detected (image may already be 1x native art or a photo). Use `convert` mode instead.", grid: gridInfo }));
    process.exit(2);
  }
  const opts = {
    mode: xprite.PixelationMode.RecoverGrid,
    grid,
    colorPicker: xprite.CellColorPicker[cfg.colorPicker] ?? xprite.CellColorPicker.TwoStage,
    preserveDimensions: Boolean(cfg.preserveDimensions),
  };
  if (cfg.colors) {
    opts.paletteSnap = { colors: cfg.colors };
  } else if (cfg.adaptivePalette) {
    opts.paletteSnap = { adaptive: true };
  }
  outArt = xprite.pixelateImage(image, opts);
} else {
  const opts = {
    mode: xprite.PixelationMode.Convert,
    targetSize: { width: cfg.targetWidth, height: cfg.targetHeight },
    preserveDimensions: Boolean(cfg.preserveDimensions),
  };
  if (cfg.colors) {
    opts.paletteSnap = { colors: cfg.colors };
  } else if (cfg.adaptivePalette) {
    opts.paletteSnap = { adaptive: true };
  }
  outArt = xprite.pixelateImage(image, opts);
}

fs.writeFileSync(cfg.rawOutput, Buffer.from(outArt.data.buffer, outArt.data.byteOffset, outArt.data.byteLength));
console.log(JSON.stringify({
  ok: true,
  inputWidth: cfg.width,
  inputHeight: cfg.height,
  outputWidth: outArt.width,
  outputHeight: outArt.height,
  grid: gridInfo,
}));
"""


def _check_env() -> dict[str, Any]:
    node_bin = shutil.which("node")
    npm_pkg = REPO_ROOT / "node_modules" / "@xprite" / "pixelate" / "dist" / "index.js"
    lib_dist = LIBRARY_DIR / "dist" / "index.js"
    has_pil = False
    try:
        import PIL  # noqa: F401
        has_pil = True
    except ImportError:
        has_pil = False

    module_found = str(npm_pkg) if npm_pkg.exists() else (str(lib_dist) if lib_dist.exists() else None)
    return {
        "node_available": bool(node_bin),
        "node_path": node_bin,
        "pillow_available": has_pil,
        "library_cloned": LIBRARY_DIR.exists(),
        "library_path": str(LIBRARY_DIR),
        "xprite_module_ready": bool(module_found),
        "xprite_module_path": module_found,
        "install_hint": "npm install @xprite/pixelate  # run inside the game-dev-skills repository root",
    }


def _run_xprite(
    mode: str,
    input_path: Path,
    output_path: Path,
    remove_bg: bool = False,
    adaptive_palette: bool = True,
    colors: int | None = None,
    color_picker: str = "TwoStage",
    target_width: int = 64,
    target_height: int = 64,
    preserve_dimensions: bool = False,
) -> dict[str, Any]:
    env_info = _check_env()
    if not env_info["node_available"]:
        return {"ok": False, "error": "Node.js is required.", "env": env_info}
    if not env_info["pillow_available"]:
        return {"ok": False, "error": "Pillow (PIL) is required (`pip install pillow`).", "env": env_info}
    if not env_info["xprite_module_ready"]:
        return {"ok": False, "error": "@xprite/pixelate is not installed or built yet.", "install_hint": env_info["install_hint"]}
    if not input_path.exists():
        return {"ok": False, "error": f"Input image not found: {input_path}"}

    from PIL import Image  # type: ignore

    img = Image.open(input_path).convert("RGBA")
    w, h = img.size

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        raw_in = tmp_dir / "in.rgba"
        raw_out = tmp_dir / "out.rgba"
        cfg_file = tmp_dir / "cfg.json"
        bridge_file = tmp_dir / "bridge.mjs"

        raw_in.write_bytes(img.tobytes())
        bridge_file.write_text(NODE_BRIDGE_SCRIPT, encoding="utf-8")
        cfg_file.write_text(
            json.dumps(
                {
                    "mode": mode,
                    "repoRoot": str(REPO_ROOT),
                    "libraryDir": str(LIBRARY_DIR),
                    "modulePath": env_info["xprite_module_path"],
                    "rawInput": str(raw_in),
                    "rawOutput": str(raw_out),
                    "width": w,
                    "height": h,
                    "removeBg": remove_bg,
                    "adaptivePalette": adaptive_palette,
                    "colors": colors,
                    "colorPicker": color_picker,
                    "targetWidth": target_width,
                    "targetHeight": target_height,
                    "preserveDimensions": preserve_dimensions,
                }
            ),
            encoding="utf-8",
        )

        proc = subprocess.run(
            ["node", str(bridge_file), str(cfg_file)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            env={**os.environ},
        )
        stdout = proc.stdout.strip()
        try:
            payload = json.loads(stdout.splitlines()[-1]) if stdout else {}
        except ValueError:
            payload = {}

        if proc.returncode != 0 or not payload.get("ok"):
            return {
                "ok": False,
                "error": payload.get("error") or proc.stderr.strip() or f"Node exited with code {proc.returncode}",
                "grid": payload.get("grid"),
            }

        out_w = int(payload["outputWidth"])
        out_h = int(payload["outputHeight"])
        out_img = Image.frombytes("RGBA", (out_w, out_h), raw_out.read_bytes())
        output_path.parent.mkdir(parents=True, exist_ok=True)
        out_img.save(output_path)
        payload["input"] = str(input_path)
        payload["output"] = str(output_path)
        return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Xprite Pixelate CLI wrapper (grid recovery & image-to-pixel-art).")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_chk = sub.add_parser("check", help="Check Node.js, Pillow, and @xprite/pixelate readiness.")
    p_chk.add_argument("--json", action="store_true")

    p_rec = sub.add_parser("recover", help="Recover real 1x pixel grid from AI-generated or upscaled pixel art.")
    p_rec.add_argument("input", help="Input PNG/JPEG/WebP path")
    p_rec.add_argument("-o", "--output", required=True, help="Output PNG path")
    p_rec.add_argument("--remove-bg", action="store_true", help="Remove flat/checkerboard background before detection")
    p_rec.add_argument("--adaptive-palette", action="store_true", default=True, help="Merge near-duplicate AI shades")
    p_rec.add_argument("--colors", type=int, default=None, help="Explicit max palette color count")
    p_rec.add_argument("--color-picker", default="TwoStage", choices=("TwoStage", "MostCommon", "Median", "Average", "KMeans", "Contrast"))
    p_rec.add_argument("--preserve-dimensions", action="store_true", help="Nearest-neighbor upscale back to input size")
    p_rec.add_argument("--json", action="store_true")

    p_conv = sub.add_parser("convert", help="Convert an ordinary image into pixel art.")
    p_conv.add_argument("input", help="Input image path")
    p_conv.add_argument("-o", "--output", required=True, help="Output PNG path")
    p_conv.add_argument("--width", type=int, default=64)
    p_conv.add_argument("--height", type=int, default=64)
    p_conv.add_argument("--colors", type=int, default=16)
    p_conv.add_argument("--remove-bg", action="store_true")
    p_conv.add_argument("--preserve-dimensions", action="store_true")
    p_conv.add_argument("--json", action="store_true")

    args = parser.parse_args()

    if args.cmd == "check":
        res = _check_env()
        print(json.dumps(res, indent=2))
        return 0

    if args.cmd == "recover":
        res = _run_xprite(
            mode="recover",
            input_path=Path(args.input),
            output_path=Path(args.output),
            remove_bg=args.remove_bg,
            adaptive_palette=args.adaptive_palette,
            colors=args.colors,
            color_picker=args.color_picker,
            preserve_dimensions=args.preserve_dimensions,
        )
        print(json.dumps(res, indent=2))
        return 0 if res.get("ok") else 1

    if args.cmd == "convert":
        res = _run_xprite(
            mode="convert",
            input_path=Path(args.input),
            output_path=Path(args.output),
            remove_bg=args.remove_bg,
            adaptive_palette=False,
            colors=args.colors,
            target_width=args.width,
            target_height=args.height,
            preserve_dimensions=args.preserve_dimensions,
        )
        print(json.dumps(res, indent=2))
        return 0 if res.get("ok") else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
