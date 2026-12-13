---
name: boids-pixel-sprite-animator
description: Design and generate tiny 2D pixel-art bird (~10 px) and fish (~11 px) sprite sheets with 3 pitch angles (-15, 0, +15 degrees via whole-pixel column shifts) and 4-frame wing-flap / tail-swish animations, plus foreground layering masks. Activates when creating or adapting small ambient wildlife sprites for 2D pixel-art games.
---

> **Nested sub-skill of [`boids-flocking`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Boids Pixel Sprite Animator & Layering

Create readable, crisp pixel-art sprites for small flocking birds (~10 px) and schools of fish (~11 px) without blurry sub-pixel rotation.

## Rules Before Creating Art

1. **Reuse project art first**: Always check if the project already has bird/fish sprites or an established color palette.
2. **Ask before adding new art**: Confirm with the user before creating or importing new sprite files.
3. **SpriteCook MCP note**: If SpriteCook MCP tools are available, use them to generate the background scene and larger assets; because Pixel Engine Image has a 16 px minimum canvas and fills its canvas, draw 10–11 px birds and fish procedurally in code using colors sampled from the generated scene palette. Keep sky and water regions open where the flock and school travel.

## Sprite Sheet Specification

- **Base orientation**: Side-view facing **right** (flip horizontally at runtime when `facing == -1`).
- **Dimensions**:
  - Bird (swallow): ~`10 px` long (e.g., `12 x 10` cell with 1 px padding for wing/pitch clearance).
  - Fish: ~`11 px` long (e.g., `12 x 8` cell with 1 px padding for tail/pitch clearance).
- **3 Pitch Angles (`-15°`, `0°`, `+15°`)**:
  - Do **not** use bilinear or nearest-neighbor rotation at runtime on 10 px art—it breaks silhouettes.
  - Pre-bake 3 rows by **shifting pixel columns by whole pixels** (`dy = round((x - cx) * tan(angle))`, which at ±15° shifts outer columns by ±1 px).
- **4 Animation Frames**:
  - Bird: 4-frame wing flap cycle (wings up, mid-down, wings down, mid-up).
  - Fish: 4-frame tail swish cycle (tail neutral, tail up, tail neutral, tail down).
- **Animation phase**: Offset each agent's starting frame by a random phase (and optionally modulate flap rate slightly by speed or climb) so birds do not flap in robotic unison.

## Foreground Layering (Behind Trees & Grass)

To make birds fly behind foreground scenery (e.g., a pine tree or reeds) without breaking a flat 2D background:
1. Draw the background layer (sky, distant hills, water).
2. Draw the bird flock and fish school.
3. Overdraw a cutout/mask of foreground elements (tree canopy, foreground grass blades) on top of the flock layer.

## Bundled Tool

Use `tools/generate_pixel_sprites.py` to procedurally generate ready-to-use PNG sprite sheets and JSON atlases with custom hex palettes sampled from your game. Read `references/sprite-specs-and-layering.md` for exact column-shift math and atlas layout.
