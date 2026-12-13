# 2D See-Through Skillset

Complete agent skillset, engine scripts, shaders, CLI utilities, and automated verification suite for keeping a 2D game character visible behind trees, walls, roofs, and other occluders.

Based on the SpriteCook 2D see-through guide (`https://www.spritecook.ai/blog/2d-see-through-fade-dither-cutout-silhouette`), covering all 6 looks plus `None`:

- **Fade** - Opacity reduction (40% default, blends colors)
- **Dither** - 4x4 Bayer ordered dither window (0 new colors, 18 px clear + 16 px soft)
- **Dithered Fade** - 4x4 Bayer dither with `keep = 0.375` (6 of 16 pixels stay, 0 new colors)
- **Cutout** - Hard-edged circular window (22 px radius, 0 new colors)
- **Silhouette** - Flat-color clipped copy of the player (light blue or dark blue-grey)
- **Outline** - 1 px 4-neighbor edge outline clipped to the occluder

## Package Contents

```text
2d-see-through-skillset/
├── README.md
├── configs/
│   └── presets.json                      # Exact reference parameters for all looks
├── skills/
│   ├── 2d-see-through/                   # Primary implementation skill (SKILL.md + references + assets)
│   ├── 2d-see-through-auditor/           # Pre-implementation project audit skill
│   └── 2d-see-through-qa/                # Verification, parity testing & debug cycler skill
├── scripts/
│   ├── godot/                            # Godot 4 occluder script, 4 shaders, debug cycler & headless math test
│   ├── unity/                            # Unity C# controller + 3 HLSL/ShaderLab shaders
│   └── glsl/                             # Portable GLSL fragment shaders (dither/cutout, flat color, 1px outline)
└── tools/
    ├── bayer_dither_simulator.py         # Reference math engine + PNG preview simulator
    ├── radius_scaler.py                  # Scales radii & cover grid to any character height
    ├── spritesheet_border_checker.py     # Audits sprite sheets for 1px transparent border (outline safety)
    ├── alpha_bitmask_generator.py        # Bakes PNG alpha masks to JSON/C#/C++ bitmasks
    └── test_see_through_reference.py     # Automated unittest suite verifying all 13 spec assertions
```

## Quick Start

1. **Install Skills**: Copy the folders inside `skills/` into your coding agent's skills directory (e.g., `.claude/skills/`, `.cursor/skills/`, or Gemini Skills Manager).
2. **Audit Your Project**: Run `tools/spritesheet_border_checker.py` on character sheets before using Outline mode, and `tools/radius_scaler.py --height <px>` to scale radii from the 20x36 px baseline.
3. **Integrate Scripts**: Drop `scripts/godot/` into Godot 4, `scripts/unity/` into Unity, or `scripts/glsl/` into a custom engine.
4. **Verify**: Run `python3 tools/test_see_through_reference.py` to validate the reference math, or attach `scripts/godot/see_through_debug_cycler.gd` to cycle modes in-game.
