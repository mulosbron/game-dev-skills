# 2D Boids Flocking Birds & Schools of Fish — Complete Skillset

A complete, agent-ready **Skills, Tools, and Scripts** package extracted from the SpriteCook 2D Boids guide (`https://www.spritecook.ai/blog/boids-flocking-birds-fish-2d-game`).

## Package Structure

```text
boids-flocking-skillset/
├── README.md
├── skills/
│   ├── boids-2d-flocking/                  # Agent Skill (Claude Code / Cursor / Codex / Gemini)
│   │   ├── SKILL.md
│   │   ├── references/
│   │   │   ├── parameters-and-math.md
│   │   │   ├── pitfalls-and-debugging.md
│   │   │   └── engine-integration.md
│   │   └── scripts/quick_verify.py
│   └── boids-pixel-sprite-animator/        # Agent Skill for 10-11px sprites & foreground masking
│       ├── SKILL.md
│       └── references/sprite-specs-and-layering.md
├── scripts/
│   ├── godot4/                             # Ready-to-drop Godot 4.x scripts
│   │   ├── flock.gd
│   │   ├── facing.gd
│   │   ├── lake_presets.gd
│   │   ├── play.gd
│   │   └── test_boids.gd
│   ├── unity/                              # Zero-GC Unity C# (FixedUpdate 60 Hz) scripts
│   │   ├── BoidsConfig.cs
│   │   ├── BoidsFlock2D.cs
│   │   └── BoidFacing2D.cs
│   ├── python/                             # Reference Python solver & benchmark verifier
│   │   ├── boids_sim.py
│   │   └── verify_benchmarks.py
│   └── web/
│       └── boids-preview.html              # Standalone interactive HTML5 Canvas live debugger
└── tools/
    ├── scale_params.py                     # CLI parameter scaler (JSON / GDScript / C#)
    ├── generate_pixel_sprites.py           # Procedural 3-pitch x 4-frame PNG sprite sheet generator
    ├── mcp_tool_schemas.json               # MCP / Function-Calling schemas for coding agents
    └── sample_assets/                      # Pre-generated sample swallow & fish sprite sheets + atlases
```

## Quick Start

### 1. Run Live Interactive Preview (Browser)
Open `scripts/web/boids-preview.html` in any browser:
- Hold mouse in the water to scare the fish.
- Press **Space** to toggle Bird #0's neighbor circle and color-coded steering force arrows.
- Toggle **Boids Rules: ON/OFF** to observe the off-switch collapse.

### 2. Verify All Mathematical Benchmarks (Python)
```bash
python3 scripts/python/verify_benchmarks.py
```

### 3. Scale Parameters for Your Game's Sprite Size
```bash
# Example: 16 px birds in a 640x360 scene (Godot GDScript output)
python3 tools/scale_params.py --preset swallows --sprite-px 16 --scene-w 640 --scene-h 360 --water-y 240 --format gdscript

# Example: 24 px fish (Unity C# output)
python3 tools/scale_params.py --preset fish --sprite-px 24 --format csharp
```

### 4. Generate Custom Pixel-Art Sprite Sheets
```bash
python3 tools/generate_pixel_sprites.py --kind swallow --out-png my_swallow.png --dark "#1e2436" --light "#d9cfc1"
python3 tools/generate_pixel_sprites.py --kind fish --out-png my_fish.png --upscale 2
```

### 5. Install the Agent Skills
Copy `skills/boids-2d-flocking/` and `skills/boids-pixel-sprite-animator/` into your coding agent's skills directory (e.g., `.claude/skills/`, `.cursor/skills/`, or your Gemini Skills Manager).
