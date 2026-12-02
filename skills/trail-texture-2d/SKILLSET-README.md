# 2D Trail Render Texture Skillset (Snow, Grass, Water)

A complete set of an **Agent Skill**, **Engine Scripts (Godot 4 & Unity)** and **Python Calculation/Simulation Tools** extracted from SpriteCook's *"Footprints, trampled grass and ripples from one trail texture in 2D"* guide.

## Package Contents

```text
2d-trail-texture-skillset/
├── README.md
├── skills/
│   └── 2d-trail-texture/
│       ├── SKILL.md                        # Main Agent Skill (Claude Code, Cursor, Codex compatible)
│       └── references/
│           └── parameters_and_math.md      # All 8-bit thresholds, formulas and engine notes
├── scripts/
│   ├── godot/
│   │   ├── trail.gdshader                  # Ping-pong canvas (scroll, fade, gaussian brush)
│   │   ├── snow_dents.gdshader             # Snow footprint reader shader (dent, deep, wall, lip)
│   │   ├── trail_canvas.gd                 # SubViewport ping-pong manager (Godot 4.6+)
│   │   ├── grass_tuft.gd                   # Tall-grass pressure, bend and spring reader
│   │   ├── water_ripples.gd                # Shallow-water wave simulation (new_paint >= 64/255)
│   │   └── boot_snow_clumps.gd             # Optional: snow clumps shed from boots
│   └── unity/
│       ├── TrailCanvas.cs                  # RenderTexture + Graphics.Blit ping-pong manager
│       └── TrailPass.shader                # Unity trail pass shader
└── tools/
    ├── trail_calc.py                       # Parameter scaler CLI by FPS and sprite size
    └── trail_sim.py                        # 8-bit canvas and snow/water lifetime verification simulator
```

## Usage

1. **AI Coding Agent (Cursor / Claude Code / Codex):** copy the `skills/2d-trail-texture/` folder into your project's `.cursor/skills/` or `.claude/skills/` directory.
2. **Godot 4:** add the `scripts/godot/` files to your project. Set up the canvas first with `trail_canvas.gd` + `trail.gdshader`, then wire up the reader for your dominant ground type (`snow_dents.gdshader`, `grass_tuft.gd` or `water_ripples.gd`).
3. **Unity:** include `TrailCanvas.cs` and `TrailPass.shader` from `scripts/unity/` in your project.
4. **Parameter scaling:** for your game's FPS (e.g. 60) and character height (e.g. 48 px), run `python tools/trail_calc.py --fps 60 --sprite-height 48`.
