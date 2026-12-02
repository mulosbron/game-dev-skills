# Pixel Art Day-Night Cycle LUT Skillset

A complete **Skills + Tools + Engine Scripts + Tests + Examples** bundle for 2D pixel-art games that uses a **Color Lookup Table (LUT)** and an **index texture shader** instead of a dark screen overlay.

Source technique and tested Godot 4.6 reference: https://www.spritecook.ai/blog/pixel-art-day-night-cycle-color-lookup-table

## Package Layout

```text
pixel-art-day-night-lut-skillset/
├── README.md
├── skills/                                # Agent skills (Claude Code, Cursor, Codex, Gemini)
│   ├── pixel-art-day-night-lut/
│   │   ├── SKILL.md                       # Main implementation & project audit skill
│   │   └── references/
│   │       ├── oklab-color-math.md        # sRGB <-> OKLab equations & row formulas
│   │       ├── pitfalls-and-verification.md
│   │       └── engine-integration-notes.md
│   └── pixel-art-lut-palette-designer/
│       └── SKILL.md                       # Palette extraction, 1-4 step star/moon separation & color tuning
├── tools/                                 # Runnable Python 3 CLI tools (Pillow + NumPy)
│   ├── lut_core.py                        # OKLab math, LUT/index generator & reference shader
│   ├── audit_art.py                       # Color count (<=256), AA & near-duplicate color checker
│   ├── build_lut.py                       # 5-row palette_lut.png generator + visual preview
│   ├── build_index.py                     # Offline index texture generator for large atlases
│   ├── preview_cycle.py                   # Cycle strip, dark-overlay comparison & GIF generator
│   └── verify_lut.py                      # 6-point automated verification suite
├── scripts/                               # Scripts & shaders you can drop straight into the engine
│   ├── godot4/
│   │   ├── palette_time.gd                # Tested Godot 4.6 Sprite2D script
│   │   ├── palette_time.gdshader          # Tested Godot 4.6 shader
│   │   ├── palette_time_global.gdshader   # Global uniform (`time_of_day`) version
│   │   └── palette_time_manager.gd        # Shared index cache + clock + night hold
│   ├── unity/
│   │   ├── PaletteTimeLUT.shader          # Point-sampled Unity shader using HLSL `Load`
│   │   └── PaletteTimeController.cs       # Cached index generator & global `_TimeOfDay` clock
│   └── webgl2/
│       ├── palette_time.vert              # WebGL2 GLSL ES 3.00 vertex shader
│       ├── palette_time.frag              # `texelFetch`-based WebGL2 fragment shader
│       └── palette_time.js                # Dependency-free index buffer & raw texture loader
├── examples/                              # Ready-to-test example scene & generated outputs
│   ├── demo_cottage.png                   # Hard-edged example pixel scene (hidden stars/moon/windows)
│   ├── overrides.example.json             # Sky, star, moon, window and water color overrides
│   ├── demo_palette_lut.png               # Generated 5-row LUT
│   ├── demo_palette_lut_preview.png       # LUT preview upscaled 16x
│   ├── demo_cycle_sheet.png               # 61% dark-overlay vs 5 time-of-day comparison strip
│   └── demo_cycle.gif                     # Looping animation preview
└── tests/
    └── test_lut_pipeline.py               # Automated unit tests
```

## Quick Start (CLI Tools)

Requirements: Python 3.9+, `pillow`, `numpy`.

```bash
# 1. Audit the image palette and the 256-color limit
python3 tools/audit_art.py examples/demo_cottage.png

# 2. Generate the 5-row LUT (Day, Dusk, Blue Hour, Night, Dawn)
python3 tools/build_lut.py examples/demo_cottage.png \
  --overrides examples/overrides.example.json \
  -o examples/demo_palette_lut.png \
  --preview examples/demo_palette_lut_preview.png

# 3. Run the 6-point verification test
python3 tools/verify_lut.py examples/demo_cottage.png examples/demo_palette_lut.png

# 4. Create the comparison strip and GIF preview
python3 tools/preview_cycle.py examples/demo_cottage.png examples/demo_palette_lut.png \
  --compare-overlay --sheet examples/demo_cycle_sheet.png --gif examples/demo_cycle.gif

# 5. Run the unit tests
python3 -m unittest discover -s tests -v
```

## Using the Agent Skills

Copy the `skills/pixel-art-day-night-lut/` and `skills/pixel-art-lut-palette-designer/` folders into your coding agent's (Claude Code, Cursor, Codex, Gemini, etc.) skills directory. Before writing code, the agent audits your project, checks the 256-color limit, asks for approval before changing art files, and applies the 6 verification criteria.
