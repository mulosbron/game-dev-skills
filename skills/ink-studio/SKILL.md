---
name: ink-studio
description: "Sculpt scenes in JavaScript with signed distance fields and render them as pixel-art Gaussian splats with Shapeshift Ink Studio (headless CPU, WebGL 2, WebGPU). Use for asset-free pixel-art 3D games, puppets, particles, procedural worlds, or PLY/SPZ splat previews. Not for photorealistic 3DGS training from photos."
---

# Ink Studio

No models, sprites or textures are needed: shapes are written as code, baked into splats and drawn with a limited palette at low resolution.

Toolkit root (from this file): `../../libraries/com.github.siliconjungle.shapeshift-labs-ink-studio/`. Requires Node 18+, no runtime dependencies. License: MIT, keep `LICENSE` with copies.

## Start

Run from the toolkit root. Write scenes and outputs inside the game project (`projects/<name>/`), not in the toolkit.

```powershell
node cli/ink-studio.js help
node cli/ink-studio.js render "<scene.js>" --colored --out "<shot.png>"
node cli/ink-studio.js stats "<scene.js>"
node cli/ink-studio.js turn "<scene.js>" --n 8
node cli/ink-studio.js sheet "<scene.js>" --from 0 --to 2 --n 8
```

To use it from another project: `npm install <absolute toolkit path>`, then `npx ink-studio ...`.

## Scene file

```js
module.exports = ({ makeBuilder, makeSculpt, KIT: K }) => ({
  id: 'stone',
  name: 'Carved stone',
  seed: 7,
  build(seed) {
    const palette = [0x080b10, 0x26313d, 0x566778, 0x9baeb8, 0xe5e9dc, 0x387548, 0x8fc75e];
    const B = makeBuilder(seed, palette);
    const S = K.sculpt(makeSculpt(B));
    const stone = { r: [1, 2, 3, 4] };   // palette ramp: dark to light
    S.ground({ r: [1, 1, 2] }, { rad: 4, res: 0.18 });
    S.box([0, 1.2, 0], [1, 1.2, 1], stone, { res: 0.12 });
    S.ball([0, 1.4, 0.9], 0.65, stone, { neg: true });   // carve
    S.bake();
    return B.finish({ cam: { target: [0, 1.4, 0], dist: 12, pitch: 0.2, yaw: 0.45 }, detail: 14, radius: 5 });
  }
});
```

## Workflow

1. Lock the palette and camera first, then sculpt one hero object.
2. After each change, `render` and look at the image; use `stats` for splat count, palette share and warnings.
3. Add motion, particles or physics only after the still frame reads well (`sheet` for animation, `turn` for silhouettes).
4. For the browser, use `createRenderer` (WebGL 2) from `webgl.mjs`; see "Browser renderer" in the README.
5. When the toolkit misbehaves, run `node cli/ink-studio.js selftest`.

## Where to read more

All paths are under the toolkit root. Open only what the task needs.

- `README.md` — contents list, scene lifecycle, materials, JSON scenes, animation, particles, physics, mesh/depth import, GLB export, command and module reference.
- `docs/<topic>.md` — one guide per feature; `docs/reference/` — generated API reference.
- `examples/` — runnable scene files. Tests and audio/image media are not vendored; [VENDORED.md](../../VENDORED.md) records how to restore them.
