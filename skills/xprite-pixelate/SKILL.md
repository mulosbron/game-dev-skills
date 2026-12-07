---
name: xprite-pixelate
description: Recover the real 1x pixel grid from AI-generated or upscaled fake pixel art (eliminating subpixel blur, drifted/uneven cells, halos, and anti-aliasing) and convert ordinary images into clean pixel art using `@xprite/pixelate` (`rhinoc/xprite-pixelate`). Zero runtime dependencies, runs in Node.js and browsers (with WASM autocorrelation/run-length detector), achieving 83.6% exact-size grid recovery on AI pixel art benchmarks.
version: "1.0.0"
license: MIT
metadata:
  homepage: "https://xprite.cc"
  repository: "https://github.com/rhinoc/xprite-pixelate"
  library_path: "libraries/com.github.rhinoc.xprite-pixelate"
  tool_path: "tools/xprite_pixelate_tool.py"
---

# Xprite Pixelate (`@xprite/pixelate`)

Use this skill when you need **state-of-the-art fake pixel art grid recovery ("unfake")** on AI-generated or lossy/upscaled sprites, or when converting ordinary images into crisp pixel art in Node.js, browsers, or automated asset pipelines.

- **Local Library**: `libraries/com.github.rhinoc.xprite-pixelate`
- **Python/Node CLI Wrapper**: `tools/xprite_pixelate_tool.py`
- **Why Xprite Pixelate over naive downscalers?** On the 1,746-case AI pixel art benchmark (`gen_clean`, `gen_wobble`, `gen_soft_edge`, `gen_halo_jpeg`, `gen_painterly`, `gen_pair`, `gen_shadow`), `@xprite/pixelate` (`Auto`) achieves **83.6% exact native size** and **99.7% pixel match** with **0.1% alpha fringe** (vs Sprite Fusion Pixel Snapper 56.8%, `proper-pixel-art` 72.2%, `pixel-art-fixer` 49.7%).

## Quick Start

### 1. Install NPM Package (for Node / Browser / CLI Wrapper)
```bash
npm install @xprite/pixelate
```

### 2. CLI Wrapper (`tools/xprite_pixelate_tool.py`)
```powershell
# Check Node + @xprite/pixelate readiness
python tools/xprite_pixelate_tool.py check --json

# Recover real 1x pixel grid from an AI-generated fake pixel sprite
python tools/xprite_pixelate_tool.py recover "path/to/ai_sprite.png" -o "exports/clean_1x.png" --remove-bg --adaptive-palette --json

# Convert a normal photo/illustration into 64x64 pixel art with 16 colors
python tools/xprite_pixelate_tool.py convert "path/to/photo.png" -o "exports/pixel_64.png" --width 64 --height 64 --colors 16 --json
```

### 3. TypeScript / JavaScript API (Node.js & Browser)

Input images use straight-alpha RGBA `ImageData` shape: `{ width, height, data: Uint8ClampedArray }`.

```ts
import {
  CellColorPicker,
  PixelationAlgorithm,
  PixelationMode,
  detectWithAlgorithm,
  pixelateImage,
  preloadWasm,
  removeBackground,
} from "@xprite/pixelate";

await preloadWasm(); // optional: preloads WASM autocorrelation/run-length detector

// 1. Optional: key out flat/checkerboard AI background before grid detection
const cleaned = removeBackground(image);

// 2. Detect true underlying pixel grid (7 detectors + WASM + MDL selection)
const grid = detectWithAlgorithm(cleaned, PixelationAlgorithm.Auto);

if (grid.reliable) {
  // 3. Recover 1x native pixel art (one clean pixel per cell, binary alpha)
  const art = pixelateImage(cleaned, {
    mode: PixelationMode.RecoverGrid,
    grid,
    colorPicker: CellColorPicker.TwoStage,
    paletteSnap: { adaptive: true }, // merges near-duplicate AI shades
  });
  // art.width x art.height is the recovered 1x native sprite
} else {
  // Image is a photo, painting, or already 1x native art -> use Convert mode if downscaling
  const art = pixelateImage(cleaned, {
    mode: PixelationMode.Convert,
    targetSize: { width: 64, height: 64 },
    paletteSnap: { colors: 16 },
  });
}
```

## Key Options (`pixelateImage`)
- `mode`: `PixelationMode.RecoverGrid` (AI/upscaled restoration) or `PixelationMode.Convert` (ordinary image → pixel art)
- `algorithm`: `PixelationAlgorithm.Auto` (runs 7 grid detectors + WASM vote + MDL selector)
- `colorPicker`: `TwoStage` (best for AI sprites), `MostCommon` (default), `Median`, `Average`, `KMeans`, `Contrast`
- `method` (`Convert` mode): `Nearest`, `Box`, `Dominant`, `Structure`, `Lanczos`, `Crisp`
- `paletteSnap`: `{ adaptive: true }`, `{ colors: 16 }`, or `{ palette: [...] }` with optional `dither` and `saliency`
- `kuwahara`: Cel-shading simplification pre-pass before sampling
- `prepass`: PixelOE outline pre-pass (`Pixeloe`, `PixeloeLines`)
- `removeNoise`: Light smoothing of similar neighbor colors
- `preserveDimensions`: Nearest-neighbor upscales the recovered 1x art back to the original canvas size

## How Detection Works (7-Stage Pipeline)
1. **Straighten**: Estimates tilt and straightens before detection.
2. **Propose**: 7 detectors (uniform grid, edge grid, frame lattice, pitch lattice, color period, border runs, edge spacing) + WASM autocorrelation/run-length vote.
3. **Follow edges**: Dynamic programming walks each axis putting cuts on color edges (handles uneven/drifting AI cell widths within 0.75–1.25× pitch).
4. **Filter**: Drops candidates whose cuts miss color edges followed by a coarser grid.
5. **Choose (MDL)**: Minimum Description Length picks the phase-locked grid; handles sheared rows via strip shifts / phase fields.
6. **Sample**: `TwoStage` color packing + adaptive palette snapping merges near-duplicate shades.
7. **Settle alpha**: Eliminates semi-transparent halo fringe (binary opaque/transparent cells).

See [`references/api-and-benchmarks.md`](references/api-and-benchmarks.md) for full benchmark tables, Web Worker setup, and Xprite ecosystem links.

## Guardrails & Routing
- Always call `removeBackground(image)` **before** `detectWithAlgorithm` if the AI generator painted a solid white or fake checkerboard background.
- Check `grid.reliable` before calling `PixelationMode.RecoverGrid` — it throws if the input is already 1x native pixel art or has no grid.
- For **multi-frame animation sheets** where cross-frame grid consistency is critical, compare with `sprite-gen` (`pixel_unfake` Backbone Lattice) or `agent-sprite-forge` v0.7 (`pixel_look.py` / `hibit`).
- In Node.js, `@xprite/pixelate` automatically spawns a `worker_threads` worker for the WASM detector; set `XPRITE_AC_RL_WORKER=0` to force single-threaded execution if needed.
