# Interactive Tall Grass Skillset

A complete, engine-ready skillset (**Skills**, **CLI Tools**, **Engine Scripts**, **Prompts**, and **Automated Verification Tests**) for adding interactive tall grass to top-down 2D pixel art games—where tufts y-sort with the player, lean away on a damped spring, flatten when stepped on, rustle with leaf specks, and cleanly wade-cut the player's lower body without gaps or pixel blur.

Derived from the [SpriteCook Interactive Tall Grass Guide](https://www.spritecook.ai/blog/interactive-tall-grass-top-down-pixel-art) (tested in Godot 4.6).

## Directory Layout

```text
interactive-tall-grass-skillset/
├── README.md
├── prompts/
│   └── agent-prompt.md                     # Ready-to-paste prompt for coding agents
├── skills/
│   ├── interactive-tall-grass/
│   │   ├── SKILL.md                        # Core master skill (workflow, math, QA)
│   │   └── references/
│   │       ├── physics-and-wading-spec.md  # Exact equations, constants & scaling
│   │       └── pitfalls-and-qa.md          # Common pitfalls & tick-by-tick checks
│   ├── tall-grass-art-prep/
│   │   └── SKILL.md                        # Art cutting, 10-row solid fill & darkening
│   └── tall-grass-engine-adapter/
│       └── SKILL.md                        # Godot 4.6, Unity & custom engine porting
├── tools/
│   ├── tuft_palette_tool.py                # Slice/validate tufts & generate dark1/dark2
│   ├── patch_layout_generator.py           # Generate y-sorted tuft patch JSON + edge flags
│   ├── param_scaler.py                     # Scale pixel params for any sprite size/tick rate
│   └── tall_grass_simulator.py             # Pixel-exact Python reference sim & renderer
├── scripts/
│   ├── godot4/
│   │   ├── tall_grass.gd                   # Tested Godot 4.6 TallGrass Node2D
│   │   ├── wading.gd                       # Tested Godot 4.6 Wading cut RefCounted
│   │   ├── tall_grass_patch_setup.gd       # Scene setup + CPUParticles2D rustle hook
│   │   └── test_tall_grass.gd              # Godot 4.6 automated acceptance tests
│   ├── unity/
│   │   ├── TallGrassController.cs          # Unity C# port + WadingUtility
│   │   └── TallGrassShear.shader           # Optional integer-snapped GPU row-shift shader
│   └── generic/
│       └── tall_grass_core.ts              # Engine-agnostic TypeScript core
└── tests/
    └── test_tall_grass_spec.py             # Automated Python test suite (all spec checks)
```

## Quickstart

### 1. Use with an AI Coding Agent
Copy the `skills/` folders into your agent's skills directory (e.g., `.claude/skills/`, `.cursor/skills/`, or your custom skills path), or paste `prompts/agent-prompt.md` directly into Claude Code, Codex, Cursor, or Gemini.

### 2. Scale Parameters to Your Game
```bash
python3 tools/param_scaler.py --player-height 48 --tick-rate 60 --format godot
```

### 3. Prepare Tuft Sprites (`dark1`, `dark2` + Solid Base Check)
```bash
python3 tools/tuft_palette_tool.py --input tuft_0.png --output-dir ./out --solid-rows 10
```

### 4. Generate a Patch Layout with Automatic Edge Detection
```bash
python3 tools/patch_layout_generator.py --width 160 --height 96 --output layout.json --preview patch_preview.png
```

### 5. Run the Automated Verification Suite
```bash
python3 -m unittest discover -s tests -v
```

All reference numbers (spring peak 6.9 px on tick 11, settle within 0.5 px of 4.67 from tick 35, release swing -2.3 px, trample press=1 / 6 px on tick 8, 18 px on tick 37, press=0 on tick 42, wading max 13 rows / min 12 px piece, and `enabled=false` bypass) are automatically verified by `tests/test_tall_grass_spec.py`.
