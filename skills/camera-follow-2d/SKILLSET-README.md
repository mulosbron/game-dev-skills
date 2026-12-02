# 2D Camera Follow Skillset

A complete **Agent Skill + CLI Tools + Engine Scripts + Automated Test** bundle extracted from SpriteCook's **"Eight 2D camera follow techniques, from dead zone to look-ahead"** guide.

Source: https://www.spritecook.ai/blog/2d-camera-follow-dead-zone-look-ahead

## Package Layout

```text
2d-camera-follow-skillset/
├── README.md
├── skills/
│   └── 2d-camera-follow/
│       ├── SKILL.md                          # Main skill (Claude Code / Cursor / Codex / Gemini compatible)
│       ├── references/
│       │   ├── math-and-tuning.md            # Exponential smoothing, smoothstep, Cinemachine damping & scaling
│       │   ├── pitfalls-and-edge-cases.md    # 9 critical pitfalls and their fixes
│       │   ├── godot-guide.md                # Godot 4.6 setup and test criteria
│       │   ├── unity-cinemachine-guide.md    # Unity 6 + Cinemachine 3.1.7 setup table
│       │   └── custom-engine-pseudocode.md   # Engine-agnostic reference pseudocode
│       ├── scripts/
│       │   ├── scale_camera_params.py        # Resolution & PPU scaling CLI
│       │   ├── audit_project_camera.py       # Game project camera/physics/shake scanner
│       │   └── verify_camera_sim.py          # Automated test suite verifying all 8 modes
│       └── assets/
│           ├── godot/                        # Godot 4.6 .tscn scenes + 6 GDScripts (single & unified)
│           ├── unity/                        # Unity 6 + Cinemachine 3 C# Focus & POI scripts
│           └── custom/                       # Engine-agnostic Python and TypeScript camera modules
└── tools/
    ├── mcp_tool_definitions.json             # MCP / tool-calling JSON schemas
    └── prompts/
        ├── agent-prompt-all-modes.md         # Ready-made coding agent prompt for all 8 modes
        └── single-mode-prompts.md            # Ready-made single prompt per mode
```

## Quick Use

1. **Load as a skill**: copy the `skills/2d-camera-follow/` folder straight into your Claude Code, Cursor, Codex or Gemini skills directory.
2. **Parameter scaling**:
   ```bash
   python3 skills/2d-camera-follow/scripts/scale_camera_params.py --view-width 320 --view-height 180 --ppu 16
   ```
3. **Project analysis**:
   ```bash
   python3 skills/2d-camera-follow/scripts/audit_project_camera.py /path/to/your/2d-game
   ```
4. **Math and mode verification tests**:
   ```bash
   python3 skills/2d-camera-follow/scripts/verify_camera_sim.py
   ```
