# Pixel Art Screen Transitions — Complete Skillset

A portable **Skill + Tools + Scripts** package for implementing palette-safe, pixel-grid-aligned screen transitions in 2D pixel art games (Godot 4, Unity, and custom engines).

Extracted and engineered from the SpriteCook guide:
[8 screen transitions for pixel art games](https://www.spritecook.ai/blog/pixel-art-screen-transitions)

---

## Package Contents

```text
pixel-art-screen-transitions-skillset/
├── README.md
├── skill/                              # Drop-in AI Coding Agent Skill
│   ├── SKILL.md                        # Main skill definition (YAML frontmatter + workflow)
│   ├── references/
│   │   ├── timing-and-math-spec.md     # 84-tick state machine, formulas, 8x8 Bayer matrix
│   │   ├── godot-integration.md        # Godot 4 CanvasLayer, Autoload, pixel_size guide
│   │   ├── unity-and-engines-porting.md# Unity HLSL + C# & generic engine porting guide
│   │   └── pitfalls-and-qa-checklist.md# 6 common pitfalls + automated/manual QA tests
│   └── prompts/
│       ├── agent-master-prompt.md      # Full ready-to-paste coding agent prompt
│       └── single-style-prompts.md     # Focused prompts for each individual transition
├── scripts/
│   ├── godot/                          # Ready-to-use Godot 4.x files
│   │   ├── transition.gd               # Reference autoload controller (single shader)
│   │   ├── transition_manager.gd       # Extended autoload with runtime 8-style switcher
│   │   ├── transition.tscn             # CanvasLayer (layer 100) + full-screen ColorRect
│   │   └── shaders/                    # All 8 tested Godot 4 canvas_item shaders
│   │       ├── 01_fade.gdshader
│   │       ├── 02_stepped_fade.gdshader
│   │       ├── 03_bayer_dither.gdshader
│   │       ├── 04_pixelate.gdshader
│   │       ├── 05_iris.gdshader
│   │       ├── 06_diagonal_wipe.gdshader
│   │       ├── 07_diamonds.gdshader
│   │       └── 08_shutters.gdshader
│   └── unity/                          # Unity HLSL shaders & C# controller
│       ├── PixelArtTransitionController.cs
│       └── shaders/                    # All 8 HLSL shader ports
└── tools/                              # Executable CLI utilities & interactive previewer
    ├── transition_engine.py            # Pure-Python/NumPy exact math reference engine
    ├── verify_palette_safety.py        # Automated palette-safety & 84-tick QA test suite
    ├── generate_previews.py            # CLI GIF & comparison sheet generator
    ├── project_auditor.py              # Godot/Unity pre-integration codebase scanner
    └── preview_playground.html         # Interactive 60 FPS browser previewer (zero deps)
```

---

## Quick Start

### 1. Use as an AI Agent Skill
Copy the `skill/` folder into your coding agent's skills directory (e.g. `.claude/skills/pixel-art-screen-transitions/`, `.cursor/skills/`, or Gemini Skills) or paste `skill/prompts/agent-master-prompt.md` directly into a chat.

### 2. Audit Your Game Project First
```bash
python3 tools/project_auditor.py /path/to/your/game-project
```
Detects engine (Godot/Unity), stretch mode & recommended `pixel_size`, existing scene-change calls, and player group/tag references.

### 3. Run the Verification Suite
```bash
python3 tools/verify_palette_safety.py
```
Validates the 84-tick state machine and confirms that **Bayer dither, Pixelate, Iris, Diagonal wipe, Diamonds, and Shutters** introduce **0 off-palette colors** at both `pixel_size=1` and `pixel_size=2`.

### 4. Preview All 8 Styles Live
- **In browser:** Open `tools/preview_playground.html` directly in any modern browser.
- **As GIFs / contact sheet:**
  ```bash
  python3 tools/generate_previews.py --out ./previews
  ```

### 5. Drop Into Godot 4
1. Copy `scripts/godot/` into your Godot project (e.g. `res://transitions/`).
2. Add `transition.tscn` as an **Autoload** named `Transition` in **Project -> Project Settings -> Autoload**.
3. Put your player node in the `player` group (used by **Iris**).
4. Replace `get_tree().change_scene_to_file(path)` with `Transition.change_scene(path)`.
5. Default style is **Bayer dither** (`03_bayer_dither.gdshader`). Swap styles via `Transition.set_style(...)` when using `transition_manager.gd`.

---

## The 8 Transition Styles

| # | Style | Palette-Safe? | Extra Colors (25-color room) | Best Use Case |
|---|-------|---------------|------------------------------|---------------|
| 1 | **Fade** | No | 751 | Classic smooth blend |
| 2 | **Stepped Fade** | Partial (4 steps) | 72 | Retro 8-bit/16-bit console fade |
| 3 | **Bayer Dither** (Default) | Yes | **0** | General room/door transitions |
| 4 | **Pixelate** | Yes (center-pixel copy) | **0** | Dream/warp/teleport transitions |
| 5 | **Iris** | Yes | **0** | Focus on player entering doorway |
| 6 | **Diagonal Wipe** | Yes (6px stairs) | **0** | Fast directional area changes |
| 7 | **Diamonds** | Yes (12px tiles) | **0** | Stylized RPG / dungeon transitions |
| 8 | **Shutters** | Yes (8px bands) | **0** | Crisp, readable on small screens |
