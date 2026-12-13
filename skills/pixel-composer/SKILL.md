---
name: pixel-composer
description: Node-based non-destructive procedural pixel-art VFX workflow inspired by Pixel Composer & its 153-project Gallery (.pxc). Use when authoring or inspecting procedural pixel VFX (black hole accretion disk, fire tornado, spiral fireball, spatial arc, lava rift, mach ring, phoenix feather, caustics), maintaining strict nearest-neighbor integer pixel grids, or exporting horizontal _stripN.png sheets.
---

# Pixel Composer Procedural Pixel VFX

Node-based, non-destructive procedural pixel-art VFX paradigm (`https://pixel-composer.com/gallery.html`), featuring **153 downloadable `.pxc` node-graph projects** (including **58 dynamic VFX systems**) and an MIT-licensed open-source engine.

Instead of hand-drawing 16–48 animation frames for fire, fluid, arcs, and explosions, node graphs combine **particle simulation, 2D rigid-body/fluid fields, normal lighting, polar warps, and 3D-to-pixel projection** so tweaking a color ramp, wind vector, or seed produces dozens of variations non-destructively.

## Core Node-Graph VFX Archetypes

| Archetype ID | Gallery Reference | Typical Node Chain |
|---|---|---|
| `black_hole` | Black Hole Accretion Disk | Polar UV → Swirl/Vortex → Radial Falloff → Quantized Ramp → Singularity Mask |
| `fire_tornado` | Flame Vortex / Tornado | Helical Sine Column → FBM Turbulence → Taper Envelope → Ember Spawner → Quantize |
| `spiral_fireball` | Spiral Fireball Projectile | Rotating Arm SDF → Core Glow → Trailing Sparks → Palette Clamp |
| `spatial_arc` | Space Shatter Electric Arc | Midpoint-Displaced Segments → Branch Forks → Voronoi Crack Mask → Flicker |
| `lava_rift` | Magma Rift / Ground Fissure | Jagged Fissure SDF → Subsurface Heat Gradient → Rising Bubble Motes |
| `mach_ring` | Rocket Mach Shock Rings | Expanding Perspective Ellipses → Shockwave Wake → Core Plume |
| `phoenix_feather` | Phoenix Feather Plume | Curved Spine SDF → Barb Noise → Detached Ascending Ember Particles |
| `caustics` | Underwater Caustics | Dual-Phase Sine/Voronoi Interference → Specular Threshold → Deep-to-Cyan Ramp |

## Nearest-Neighbor & Palette Rules

1. **Zero Anti-Aliasing / Bilinear Blur:** All resampling, rotation, and final sprite output MUST preserve crisp nearest-neighbor pixel edges (`Image.Resampling.NEAREST` or integer pixel snapping).
2. **Quantized Color Ramps:** Map continuous SDF/noise scalar fields through discrete 4–6 stop hex ramps (`[shadow, dark, mid, bright, core]`) rather than unconstrained alpha gradients.
3. **Engine-Ready Export Convention:** Export horizontal sprite strips named `<effect>_strip<frames>.png` (matching `AGENTS.md` GameMaker/Godot strip rules) plus optional `.gif` preview and JSON metadata.

## Dissect-Then-Replicate Workflow (Anti-Plastic Shader Rule)

Prompting an LLM cold to write a WebGL/GLSL pixel fire or electric-arc shader almost always produces **soft, "plastic" gradients** because the model guesses noise frequencies, smoothing curves, and ramp stops. Instead, **dissect a `.pxc` reference project first**:

1. Download or locate the target `.pxc` project from `https://pixel-composer.com/gallery.html`.
2. Run `dissect-pxc` (or MCP tool `pixel_composer_dissect_pxc`) to extract the three load-bearing layers:
   - **`noise_stack`:** Exact noise/warp nodes (`FBM`, `Voronoi`, `Swirl`, `Displace`) and frequencies/seeds.
   - **`color_mapping`:** Discrete palette/gradient/threshold nodes and hex stops.
   - **`animation_curves`:** Timeline frame count/FPS and keyframed/animated inputs.
3. Feed the returned `shader_replication_brief` into WebGL/GLSL/Godot shader generation while snapping UVs to integer virtual texels before sampling noise.

## CLI Tool Usage (`tools/pixel_composer_tool.py`)

```powershell
# List all 8 gallery-inspired procedural recipes
python tools/pixel_composer_tool.py recipes --json

# Render a crisp 12-frame 64x64 horizontal strip + GIF preview
python tools/pixel_composer_tool.py render --effect black_hole --frames 12 --size 64 --out-dir exports/vfx/pxc --gif --json

# Render with a custom 5-stop palette and seed
python tools/pixel_composer_tool.py render --effect spatial_arc --frames 8 --size 48 --palette "#0d0221,#261447,#7b2cbf,#c77dff,#ffffff" --seed 7 --out-dir exports/vfx/pxc --gif --json

# Inspect an exported or downloaded .pxc project file (JSON or compressed JSON)
python tools/pixel_composer_tool.py inspect-pxc path/to/effect.pxc --json

# Dissect noise stacking, color-ramp stops & animation curves before writing a WebGL shader
python tools/pixel_composer_tool.py dissect-pxc path/to/effect.pxc --json
```

## Integration with Workspace Pipeline

- **2D Top-Down SDF & Selective Bloom:** Pair with `tools/vfx_forge.py` when you need `.gdshader` exports or Menpai Y-compressed (`0.65`) top-down arcs.
- **Pre-Baked Combat Strips:** Complement with `tools/pixelfx_tool.py` (244+ CC0 PixelFX strips) and `tools/sprite_slicer.py` for slicing/repacking.
- **Pixel Validation:** Verify integer grid alignment and palette counts using `tools/pixel_perfect.py` and `tools/pixel_snapper.py`.
