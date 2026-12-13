# Pixel-Perfect Game Rendering Skillset

A complete, portable skillset (Agent Skills, CLI tools, engine audit scripts, config templates, and automated tests) extracted from the SpriteCook pixel-perfect rendering guide:
https://www.spritecook.ai/blog/pixel-perfect-pixel-art-game-settings

## What Is Inside

```text
pixel-perfect-skillset/
├── README.md
├── skills/
│   ├── pixel-perfect-setup/          # Main setup workflow skill (Godot 4, Unity, Custom/Web)
│   │   ├── SKILL.md
│   │   ├── references/
│   │   │   ├── eight-rules-and-pitfalls.md
│   │   │   └── engine-settings-guide.md
│   │   └── assets/
│   │       ├── godot4-project-settings.cfg
│   │       └── canvas-pixel-perfect.css
│   ├── pixel-art-asset-audit/        # Pre-import sprite pixel-size & mixel checker skill
│   │   └── SKILL.md
│   └── pixel-perfect-scene-audit/    # Runtime scene auditing skill for Godot 4 & Unity
│       └── SKILL.md
├── tools/
│   ├── integer_scale.py              # Whole-number scale & black-bar calculator (CLI + module)
│   ├── pixel_size_checker.py         # Native vs 2x/Nx pixel-size & mixel scanner (CLI + module)
│   └── resolution_matrix.py          # Compare base resolutions against 720p/1080p/1440p/4K
├── scripts/
│   ├── godot4/
│   │   ├── pixel_audit.gd            # Tested Godot 4 runtime scene auditor (PixelAudit)
│   │   └── apply_pixel_perfect_settings.gd  # Godot 4 EditorScript to apply project settings
│   ├── unity/
│   │   ├── PixelPerfectAssetAudit.cs # Unity Editor menu audit for sprite import settings
│   │   └── PixelPerfectSceneAudit.cs # Unity Editor/Runtime scene auditor for the 8 rules
│   └── web/
│       └── pixel_perfect_canvas.js   # Off-screen base-res renderer with integer scaling
└── tests/
    └── test_pixel_tools.py           # Automated verification suite for all guide assertions
```

## Quick Start

### 1. Install the Skills
Copy any folder under `skills/` into your coding agent's skills directory (for example `.claude/skills/`, `.cursor/skills/`, or upload via your agent's Skills Manager):

- `skills/pixel-perfect-setup` - Full inspection-first setup workflow across Godot 4, Unity, and Custom/Web engines.
- `skills/pixel-art-asset-audit` - Check sprite pixel sizes before importing and detect mixels or AI-art grid issues.
- `skills/pixel-perfect-scene-audit` - Audit live scenes for per-node filters, inherited scale, bad rotations, fractional camera zoom, and antialiased fonts.

### 2. Run the Python CLI Tools
Requires Python 3.9+ (`Pillow` required for `pixel_size_checker.py`).

```bash
# Calculate integer scale and black bars for 1440p at 384x216 base
python3 tools/integer_scale.py --base 384x216 --window 2560x1440

# Compare 384x216 and 320x180 across standard desktop displays
python3 tools/resolution_matrix.py 384x216 320x180

# Audit a folder of sprites for mixed pixel sizes (mixels)
python3 tools/pixel_size_checker.py path/to/sprites/
```

### 3. Run the Verification Tests

```bash
python3 -m unittest discover -s tests -v
```
