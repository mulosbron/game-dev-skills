# 2D Platformer Jump Forgiveness Skillset

A complete, agent-ready skillset for adding **coyote time**, **jump buffering**, and **corner correction** to 2D platformer controllers. Derived from the SpriteCook guide ([coyote-time-jump-buffering-corner-correction](https://www.spritecook.ai/blog/coyote-time-jump-buffering-corner-correction)).

## Package Structure

```text
platformer-jump-forgiveness-skillset/
├── README.md
├── skills/
│   ├── platformer-jump-forgiveness/
│   │   ├── SKILL.md                  # Primary implementation skill (inspect -> integrate -> verify)
│   │   └── references/
│   │       └── engine_mapping.md     # Godot, Unity, and custom tile-engine query mapping
│   └── platformer-jump-qa-audit/
│       └── SKILL.md                  # QA audit & tick-by-tick boundary test skill
├── tools/
│   ├── tuning_calculator.py          # CLI parameter calculator & preset exporter (GDScript/C#/JSON)
│   ├── tick_simulator.py             # Headless 2D AABB physics simulator + 10 automated tests
│   └── controller_auditor.py         # Static pitfall scanner for Godot (.gd) and Unity (.cs) scripts
├── scripts/
│   ├── godot4/
│   │   ├── player.gd                 # Tested Godot 4 CharacterBody2D controller
│   │   └── test_jump_forgiveness.gd  # Godot 4 scripted-input automated test runner
│   ├── unity/
│   │   └── PlatformerJumpForgiveness2D.cs  # Unity Rigidbody2D controller with Update->FixedUpdate latch
│   └── custom_engine/
│       └── jump_forgiveness_reference.py   # Engine-agnostic AABB vs tile reference module
├── references/
│   └── algorithm_and_pitfalls.md     # Full technical spec, formulas, edge cases, and pitfall checklist
└── prompts/
    └── agent_implementation_prompt.md # Ready-to-paste coding-agent prompt
```

## Quick Start

### 1. Run the Python CLI Tools (No External Dependencies)

```bash
# Calculate tick windows, overhang ratio, and export Godot/Unity presets
python3 tools/tuning_calculator.py --run-speed 150 --tile-size 32 --char-width 28 --tps 60 --format all

# Run the headless 2D physics simulator and verify all 10 boundary & pitfall tests
python3 tools/tick_simulator.py

# Audit an existing Godot or Unity player controller for common forgiveness bugs
python3 tools/controller_auditor.py scripts/godot4/player.gd
python3 tools/controller_auditor.py scripts/unity/PlatformerJumpForgiveness2D.cs
```

### 2. Use the Skills with Coding Agents

- **Claude Code / Cursor / Codex**: Copy `skills/platformer-jump-forgiveness/` and `skills/platformer-jump-qa-audit/` into your project's `.claude/skills/` or `.cursor/skills/` directory.
- **Gemini Skills**: Upload the skill folder(s) from `skills/` via the Skills Manager UI.
- **One-off Prompt**: Paste `prompts/agent_implementation_prompt.md` directly into any coding agent.

## Default Benchmark Numbers (60 Physics Ticks/s)

| Setting | Default | Rule of Thumb | Off Value |
| --- | --- | --- | --- |
| `coyote_time` | `0.1 s` (6 ticks) | `coyote_time * run_speed < character_width` | `0` |
| `jump_buffer` | `0.1 s` (6 ticks) | Long enough for early landing presses, short enough not to fire stale presses | `0` |
| `corner_px` | `4 px` (integer) | Between `tile_size / 8` and `tile_size / 2` (exact overlap is not corrected, only `< corner_px`) | `0` |

## Source Attribution

Based on SpriteCook's guide: [Coyote time, jump buffering and corner correction for 2D platformers](https://www.spritecook.ai/blog/coyote-time-jump-buffering-corner-correction).
