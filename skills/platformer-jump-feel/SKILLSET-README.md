# Platformer Jump Feel Skillset

A complete, engine-agnostic **skillset** (Agent Skills, CLI tools, engine scripts, and modular prompts) extracted from the SpriteCook guide *"9 ways to make a platformer jump feel good, from variable height to wall jumps"* (based on Celeste's player physics at 8 px tiles / 60 ticks per second).

## What Is Inside

```text
platformer-jump-feel-skillset/
├── SKILL.md                           # Master skill: end-to-end 9-trick integration
├── SKILLSET-README.md
├── references/                        # celeste-numbers, pseudocode-and-engines, pitfalls-checklist, verification-spec
├── jump-arc-tuning/                   # Variable jump height, fast fall, apex hang
├── jump-forgiveness-windows/          # Coyote time, jump buffering
├── jump-geometry-corrections/         # Corner correction, ledge correction, wall jump reach
├── jump-juice-squash-dust/            # Sprite-only squash & stretch, feet dust bursts
├── tools/
│   ├── jump_param_scaler.py           # Scale Celeste 8px constants to any tile size & tick rate
│   ├── jump_arc_simulator.py          # Fixed-tick 2D physics simulator for all 9 tricks
│   ├── verify_jump_feel.py            # Automated test suite validating all 10+ article specs
│   └── project_inspector.py           # Scans a game repo to detect engine, tile size & jump tricks
├── scripts/
│   ├── scale_params.py
│   ├── godot4/
│   │   ├── platformer_jump_controller.gd
│   │   ├── jump_feel_debug_hud.gd
│   │   └── test_jump_feel.gd
│   ├── unity/
│   │   ├── PlatformerJumpController2D.cs
│   │   └── JumpFeelDebugOverlay.cs
│   └── generic/
│       └── platformer_jump_engine.py
└── prompts/
    ├── all-nine-tricks.md
    └── per-trick-prompts.md
```

## Quick Start

### 1. Use the Agent Skills

This bundle is integrated as `skills/platformer-jump-feel/`; run the commands below from that folder.


### 2. Run the CLI Tools (Python 3, Zero Dependencies)

```bash
# Inspect an existing 2D platformer repository before editing
python3 tools/project_inspector.py /path/to/your/game

# Scale Celeste's 8px constants to 16px tiles (export as JSON, GDScript, C#, or Markdown)
python3 tools/jump_param_scaler.py --tile-size 16 --tps 60 --format gdscript
python3 tools/jump_param_scaler.py --tile-size 32 --tps 60 --format csharp

# Run the fixed-tick physics simulator
python3 tools/jump_arc_simulator.py --mode compare

# Verify all 10+ numerical and edge-case specs from the article
python3 tools/verify_jump_feel.py
```

### 3. Drop In Engine Scripts

- **Godot 4**: Attach `scripts/godot4/platformer_jump_controller.gd` to a `CharacterBody2D` with an 8 x 11 px `CollisionShape2D` (or scaled to your tile size). Attach `jump_feel_debug_hud.gd` to a `CanvasLayer` for live `1`-`9` trick toggles.
- **Unity (2D)**: Attach `scripts/unity/PlatformerJumpController2D.cs` to a player GameObject with `Rigidbody2D` and `BoxCollider2D`.
- **Custom / Tile Engine**: Port directly from `scripts/generic/platformer_jump_engine.py`.

## Source Attribution

Based on SpriteCook's guide:
https://www.spritecook.ai/blog/platformer-jump-feel-variable-height-coyote-time-wall-jump
