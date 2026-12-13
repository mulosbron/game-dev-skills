# `@xprite/pixelate` — Benchmarks, Workers & Ecosystem Reference

## AI Pixel Art Restoration Benchmark (1,746 cases, 12 categories)

| Method | Exact size | Within 1 cell | Pixel match | ΔE | Fringe (alpha 1–254) | Median time |
|---|---:|---:|---:|---:|---:|---:|
| **Xprite Auto** | **83.6%** | **90.0%** | **99.7%** | 0.84 | 0.1% | 1.07 s |
| `proper-pixel-art` | 72.2% | 80.4% | 99.7% | **0.64** | 0.0% | 0.49 s |
| Sprite Fusion Pixel Snapper | 56.8% | 77.9% | 98.5% | 1.93 | 91.0% | — |
| `perfectPixel` | 53.3% | 68.0% | 96.7% | 2.42 | — | 0.03 s |
| `pixel-art-fixer` | 49.7% | 80.9% | 98.3% | 1.74 | 0.0% | 0.18 s |

### Per-Category Exact Size Highlights (`Xprite Auto`)
- Sparse canvas (`gen_sparse`): **99.0%**
- Drop shadow (`gen_shadow`): **97.3%**
- Two sprites on one canvas (`gen_pair`): **97.1%**
- Soft outline (`gen_soft_edge`): **95.8%**
- Clean (`gen_clean`): **93.6%**
- Painterly shading (`gen_painterly`): **84.5%**
- Halos & JPEG (`gen_halo_jpeg`): **82.7%**
- Drift & WebP (`gen_webp`): **80.9%**
- Strong drift (`gen_wobble`): **72.7%**

### `pixel-bench` Suite v1 (7,651 upscaled / lossy cases)
- **Xprite Auto**: **87.2%** exact size, **90.2%** within 1 cell, **94.4%** pixel match, ΔE **2.74**, median **0.17 s**.

## Browser Web Worker Setup

Because `detectWithAlgorithm` and `pixelateImage` are synchronous, offload them to a Web Worker in browser apps:

```ts
import { setAcRlBrowserWorkerFactory, detectWithAlgorithmAsync } from "@xprite/pixelate";

setAcRlBrowserWorkerFactory(
  () =>
    new Worker(
      new URL("@xprite/pixelate/wasm/ac-rl-detect-browser-worker.js", import.meta.url),
      { type: "module" },
    ),
);

const grid = await detectWithAlgorithmAsync(image);
```

## Xprite Ecosystem (MIT)
- **Xprite** (`rhinoc/xprite`): Browser-based pixel art & animation editor (`https://xprite.cc`)
- **`@xprite/pixelate`** (`rhinoc/xprite-pixelate`): Grid recovery & image-to-pixel-art (this skill)
- **`@xprite/lighter`** (`rhinoc/xprite-lighter`): Normal maps, light masks, and relighted renders for pixel art
- **`@xprite/phase`** (`rhinoc/xprite-phase`): 2.5D layered geometry, phase-field weathering, and particles for pixel art
