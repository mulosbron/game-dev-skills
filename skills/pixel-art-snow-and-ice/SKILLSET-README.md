# 2D Pixel Art Snow & Ice Skillset

Complete portable skillset (Agent Skills, CLI Tools, QA Validator, Godot 4 & Unity Scripts/Shaders, Prompts, and JSON Config) extracted from the SpriteCook guide: [How to add snow and ice to a 2D pixel art scene](https://www.spritecook.ai/blog/2d-pixel-art-snow-and-ice).

Turn any summer 2D pixel art scene into winter **without drawing a second set of winter art**:
- **Bake once at load, switch per frame** (hard single-frame stages, zero alpha-fade filter look)
- **4-stage ground snow** with shelter/path/water masks, anisotropic clusters, rough rings, dark-pixel holes, and lone specks
- **3-stage prop snow caps** on top edges and internal lit leaf clumps (preserving top dark outlines)
- **Winter light & blue shadows** cooling non-snow pixels smoothly across stages
- **Shore-to-center pond freezing** from a still water snapshot (ice tones, moving rim, diagonal glare, 5 branching cracks, 3-stage snow drifts)
- **3-depth top-down landing snowfall** entering from above, resting 0.55 s on landing rows, and clearing after stop time

---

## Directory Structure

```text
pixel-snow-ice-skillset/
├── README.md
├── skills/                                  # Portable Agent Skills (Claude Code, Cursor, Codex, Gemini)
│   ├── pixel-art-snow-and-ice/              # Master orchestrator skill + 3 reference docs
│   │   ├── SKILL.md
│   │   └── references/
│   │       ├── math-and-palettes.md
│   │       ├── timing-and-pitfalls.md
│   │       └── verification-checklist.md
│   ├── pixel-snow-ground-baker/SKILL.md     # 4-stage ground snow & shelter mask specialist
│   ├── pixel-snow-prop-caps/SKILL.md        # 3-stage sprite & leaf-clump cap specialist
│   ├── pixel-ice-pond-freezer/SKILL.md      # Shoreline distance-field pond freezing specialist
│   └── pixel-snowfall-particles/SKILL.md    # 3-layer top-down landing snowfall specialist
├── tools/                                   # Tested Python CLI tools (NumPy + Pillow)
│   ├── snow_ice_baker.py                    # Offline/pipeline baker for ground, caps, and ice maps
│   ├── verify_winter_bake.py                # Automated QA suite verifying all quantitative targets
│   └── generate_demo_scene.py               # Generates a 320x180 synthetic pixel art test scene
├── scripts/
│   ├── godot4/                              # Drop-in Godot 4.x GDScript + .gdshader implementation
│   │   ├── snow_bake.gd
│   │   ├── snow.gdshader
│   │   ├── ice.gdshader
│   │   ├── shadows.gdshader
│   │   ├── snowfall.gd
│   │   └── winter_controller.gd
│   └── unity/                               # Drop-in Unity C# + point-sampled .shader implementation
│       ├── PixelSnowBaker.cs
│       ├── PixelSnow.shader
│       ├── PixelIce.shader
│       └── PixelSnowfall.cs
└── prompts/
    ├── agent-prompt.md                      # Ready-to-paste coding agent prompt
    └── palette-and-config.json              # Machine-readable palettes, seed counts, depths, timings
```

## Quick Start (Python CLI + Verification)

```bash
# 1. Generate synthetic 320x180 pixel art test assets (ground, mask, oak tree, still pond)
python3 tools/generate_demo_scene.py --out-dir demo_assets

# 2. Bake ground snow map, prop cap map, and pond ice map
python3 tools/snow_ice_baker.py ground --ground demo_assets/ground.png --mask demo_assets/mask.png --out demo_assets/ground_snow_map.png
python3 tools/snow_ice_baker.py caps   --sprite demo_assets/oak_tree.png --depth 4.5 --out demo_assets/oak_cap_map.png
python3 tools/snow_ice_baker.py ice    --water  demo_assets/water.png --out demo_assets/pond_ice_map.png

# 3. Run automated quantitative verification checks
python3 tools/verify_winter_bake.py \
  --ground demo_assets/ground.png --ground-map demo_assets/ground_snow_map.png --mask demo_assets/mask.png \
  --sprite demo_assets/oak_tree.png --cap-map demo_assets/oak_cap_map.png \
  --water  demo_assets/water.png --ice-map demo_assets/pond_ice_map.png
```

## Installing the Agent Skills

Copy the folders inside `skills/` into your coding agent's skills directory (for example `.claude/skills/`, `.cursor/skills/`, or upload via your agent's Skills UI). Use `pixel-art-snow-and-ice` as the entry-point skill, or invoke any of the four focused subsystem skills individually.
