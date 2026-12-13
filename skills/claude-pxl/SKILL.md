---
name: claude-pxl
description: "Creates pixel art (game sprites, characters, animations, items, icons, tilesets, HD-2D scenes, SDF 3D-to-pixel rigs, and sprite sheets) using pxl, a compact zero-install JavaScript DSL (.px.js) located at libraries/com.github.augusto-scarvalho.claude-pxl (Node >=22.18). Renders PNGs, GIFs, Tiled .tmj, Aseprite exports, engine-ready sheets, and a live browser painting viewer. Use when asked to draw, design, animate, or iterate on pixel art or 2D/HD-2D game assets as code."
---

# Claude PXL (`claude-pxl` / `pxl-pixelart`)

Zero-install JavaScript pixel-art DSL (`.px.js`) for AI agents and humans, located at `libraries/com.github.augusto-scarvalho.claude-pxl` (MIT, `augusto-scarvalho/claude-pxl`).

In all commands below, `PXL` means:

```powershell
node libraries/com.github.augusto-scarvalho.claude-pxl/bin/pxl.js
```

Requires **Node.js ≥ 22.18** (no `npm install` needed).

---

## Core Workflow

1. **Reuse before drawing:** Browse the bundled library first (`PXL lib`, `PXL lib props`, `PXL lib --genre topdown16`, `PXL lib <entry>`). Map large files with `PXL list <file> --own --find <words>` instead of dumping them whole.
2. **Study references (2D or 3D):** Use `PXL shot` or `PXL study` on PNGs, GIFs, video, or 3D models (`.stl`/`.glb`/`.obj`/`.blend`; `PXL blender` converts `.blend` ↔ `.glb` headlessly).
3. **Inspect in one call:**
   - `PXL shot art.px.js <name>` (or `a+b+c --cols 3 --quiet` for packed contact sheets, `--gif`, `--boxes`, `--sockets`, `--out FILE.png`).
   - `PXL ascii art.px.js <name>` for exact pixel inspection.
   - `PXL describe art.px.js <scene>` for layout/coverage/contrast/motion summaries in text.
   - `PXL steps art.px.js <name> --at x,y` to trace which DSL line or 3D part painted a pixel.
4. **Surgical scene edits:** `PXL inspect art.px.js <scene> --find <word>`, preview with `PXL edit art.px.js <scene> '<json-op>' --dry`, then apply without `--dry`.
5. **Block roughs before detail:** For animated characters or new moves, start with flat color-coded body blocks (`bk_<move>_<dir>` pattern in `lib/characters/traveler.px.js`) to lock frame count, timing, and silhouettes before painting shading or detail.
6. **Build & export:**
   - `PXL build art.px.js` writes PNGs, sprite sheets (+ JSON tags), GIFs, Tiled `.tmj`, and previews (`--only a,b`, `--no-preview`, `--aseprite`, `--share 4`).
   - When building from bundled examples, always pass `--out <scratch dir>` so `libraries/` stays clean.
7. **Quality gate:** Run `PXL check art.px.js` across every scene, rig, and frame before handoff; fix L-corners, jaggies, close tones, and lighting warnings.
8. **Live browser viewer (optional):** `PXL serve art.px.js` streams live painting updates to a browser; stop it when done.

---

## On-Demand Reference Lookup (Zero Context Bloat)

Never read the multi-thousand-line guides (`reference.md`, `characters.md`, `scenes.md`) whole. Use the built-in section query CLI:

```powershell
# Index & specific op help
node libraries/com.github.augusto-scarvalho.claude-pxl/bin/pxl.js help
node libraries/com.github.augusto-scarvalho.claude-pxl/bin/pxl.js help sheet

# Targeted guide sections
node libraries/com.github.augusto-scarvalho.claude-pxl/bin/pxl.js help "scenes 18 19"
node libraries/com.github.augusto-scarvalho.claude-pxl/bin/pxl.js help "characters 1 4 7 basics"
node libraries/com.github.augusto-scarvalho.claude-pxl/bin/pxl.js help "a body that turns"
node libraries/com.github.augusto-scarvalho.claude-pxl/bin/pxl.js help "scenes 17"
```

---

## Upstream Docs & Examples

- Full upstream skill guide: `libraries/com.github.augusto-scarvalho.claude-pxl/SKILL.md`
- Lighting guide: `libraries/com.github.augusto-scarvalho.claude-pxl/lighting.md`
- Rotation guide: `libraries/com.github.augusto-scarvalho.claude-pxl/rotation.md`
- Example index: `libraries/com.github.augusto-scarvalho.claude-pxl/examples/README.md` (`basics.px.js`, `platformer.px.js`, `topdown.px.js`, `isometric.px.js`, `hd2d/`, `rig/`, `sdf/`, `spells.px.js`)
