# 2D Invincibility Frames (i-Frames) Skillset

A complete, agent-ready skillset containing **AI Agent Skills**, **drop-in engine scripts (Godot 4 & Unity)**, **CLI tools**, **MCP tool schemas**, **prompt templates**, and **automated verification tests** for implementing 2D invincibility frames with 13 distinct visual looks.

> **Source**: Extracted and structured from [SpriteCook — 13 ways to show invincibility frames in a 2D game](https://www.spritecook.ai/blog/invincibility-frames-2d-blink-flash).

## Directory Structure

```text
invincibility-frames-2d-skillset/
├── README.md                              # This file
├── skill/                                 # Agent Skill package (Claude Code, Cursor, Codex, Gemini)
│   ├── SKILL.md                           # Main skill definition (YAML frontmatter + workflow)
│   ├── references/
│   │   ├── looks-catalog.md               # Exact math, RGB colors & rhythms for all 13 looks
│   │   ├── architecture-and-pitfalls.md   # Core timer rules, hurtbox safety & engine specifics
│   │   └── verification-checklist.md      # Tick-by-tick QA & automated test checklist
│   └── prompts/
│       ├── master-agent-prompt.md         # Full drop-in prompt for any coding agent
│       └── individual-look-prompts.md     # Focused prompts for each of the 13 looks
├── scripts/
│   ├── godot/                             # Tested in Godot 4.6.1 (Forward+ & Compatibility)
│   │   ├── iframes.gd
│   │   ├── iframes.gdshader
│   │   ├── iframes_extras.gd
│   │   └── README.md
│   ├── unity/                             # Tested in Unity 6000.3.18f1 (Built-in RP)
│   │   ├── IFrames.cs
│   │   ├── IFramesExtras.cs
│   │   ├── IFrames.shader
│   │   └── README.md
│   └── generic/
│       └── iframes_spec.py                # Engine-agnostic Python reference implementation
├── tools/
│   ├── iframe_simulator.py                # CLI tick simulator & JSON/CSV timeline exporter
│   ├── sprite_previewer.py                # CLI pixel-art GIF & contact-sheet renderer (Pillow/NumPy)
│   ├── scaffold_iframes.py                # CLI project installer for Godot & Unity projects
│   └── mcp_tool_schemas.json              # Tool schemas for MCP / function-calling agents
└── tests/
    └── test_iframes_rules.py              # Automated unit tests for timer & all 13 visual rules
```

## Quick Start

### 1. Use as an AI Agent Skill
Copy the `skill/` directory into your agent's skills folder (for example, `.claude/skills/invincibility-frames-2d/`, `.cursor/skills/invincibility-frames-2d/`, or import `skill/SKILL.md` into your agent).

### 2. Install Directly into Godot or Unity
```bash
# Install into a Godot 4 project with Flash Red as default
python3 tools/scaffold_iframes.py --engine godot --target /path/to/godot_project --look FLASH_RED

# Install into a Unity project with Blink as default
python3 tools/scaffold_iframes.py --engine unity --target /path/to/unity_project/Assets/Scripts/IFrames --look Blink
```

### 3. Simulate & Inspect Tick Schedules
```bash
# Print ASCII timeline for the first 40 ticks
python3 tools/iframe_simulator.py --look blink --ticks 40

# Export full 90-tick schedule for all 13 looks to JSON
python3 tools/iframe_simulator.py --look all --ticks 90 --format json --output schedule.json
```

### 4. Render Animated GIF Previews on Your Sprite
```bash
# Preview a specific look on your own pixel-art PNG
python3 tools/sprite_previewer.py --input player.png --look echo --output preview_echo.gif

# Generate a demo sprite and render a contact sheet of all 13 looks
python3 tools/sprite_previewer.py --demo --look all --output previews/
```

### 5. Run Automated Verification Tests
```bash
python3 tests/test_iframes_rules.py
```
