# 2D Hit Feedback Skillset

A complete, engine-agnostic **Skillset** (Agent Skills, CLI tools, game engine scripts, shaders, presets, and automated verifiers) for adding heavy, tactile hit feedback to 2D games.

Derived from the SpriteCook guide: [Hit stop, hit flash, knockback and 5 more ways to make hits feel heavy](https://www.spritecook.ai/blog/hit-stop-hit-flash-knockback-screen-shake).

## What Is Included

### 1. Agent Skills (`skills/`)
Standard `SKILL.md` packages compatible with Claude Code, Codex, Cursor, and Gemini Skills:

- **`skills/2d-hit-feedback-integrator/`** - Main workflow skill that audits a 2D game project, scales numbers to the project's art resolution and tick rate, wires all 8 hit reactions + killing-blow slow-mo behind a single `hit()` entry point, and avoids the 8 common pitfalls.
  - `references/hit-feedback-spec.md` - Complete formulas, frame counts, and baseline parameters (60 Hz, 320x180, 50-70 px sprites).
  - `references/engine-adapters.md` - Engine-specific freeze, flash shader, knockback collision, and additive camera patterns for Godot 4, Unity, and custom engines.
  - `references/pitfalls-checklist.md` - All 8 documented pitfalls and exact fixes.
- **`skills/2d-hit-feel-tuner/`** - Tunes hit feel across resolutions, sprite sizes, tick rates, and attack weights (light multi-hit combos vs. heavy strikes vs. killing blows).
- **`skills/2d-hit-feedback-tester/`** - Guides automated tick-counting verification tests or debug dummy scenes against exact frame-by-frame expectations.

### 2. Game Engine Scripts & Shaders (`scripts/`)
- **`scripts/godot4/hit_feel.gd`** - Tested Godot 4.6 single-call `HitFeel` script with `@export` settings for all 8 effects + killing blow.
- **`scripts/godot4/hit_feel_multi_hit.gd`** - Production-hardened Godot 4 variant adding per-fighter freeze counters (overlapping hits), additive camera shake offset, and freed-target guards.
- **`scripts/godot4/hit_flash.gdshader`** - Pure-white alpha-preserving Godot `canvas_item` shader.
- **`scripts/godot4/test_hit_feel.gd`** - Automated Godot 4 tick-counting verification script.
- **`scripts/unity/HitFeelManager.cs`** - Unity `FixedUpdate` C# manager implementing per-fighter script + `Animator.speed` freezing, cubic ease-out knockback, whole-pixel camera shake, and killing-blow slow-mo.
- **`scripts/unity/HitFlash.shader`** - Unity 2D sprite shader mixing RGB to pure white while preserving alpha.
- **`scripts/generic/hit_feel_reference.py`** - Engine-agnostic fixed-tick Python reference implementation (zero dependencies).

### 3. Deterministic CLI Tools & Presets (`tools/`)
Run with Python 3 (standard library only, no external dependencies):

- **`tools/hit_feel_scaler.py`** - Scales baseline pixel distances, speeds, and tick counts to your game's viewport resolution, sprite height, and physics tick rate, exporting JSON, Godot `@export`, or Unity `[SerializeField]` snippets.
- **`tools/hit_feel_simulator.py`** - Simulates a normal hit or killing blow tick-by-tick and outputs exact frame schedules (freeze state, flash, knockback deltas, camera shake x/y, spark rays, trail fade, damage number height/blink, time scale).
- **`tools/hit_feel_verifier.py`** - Automated test suite verifying all 8 SpriteCook acceptance criteria against the reference simulation or a custom JSON trace.
- **`tools/presets/`** - Ready-to-use JSON parameter presets (`baseline_pixel_art_320x180.json`, `light_combo_hit.json`, `heavy_greatsword_hit.json`, `disabled_all_zero.json`).

### 4. Standalone Agent Prompt (`prompts/`)
- **`prompts/agent-integration-prompt.md`** - Clean, ready-to-paste integration prompt for any coding agent.

## Quick Start

### Run the CLI Tools
```bash
# 1. Verify the reference math and all 8 acceptance criteria
python3 tools/hit_feel_verifier.py

# 2. Scale baseline numbers to a 640x360 game with 120 px sprites at 60 Hz
python3 tools/hit_feel_scaler.py --sprite-height 120 --tick-rate 60 --format godot

# 3. Inspect tick-by-tick simulation output for a normal hit or killing blow
python3 tools/hit_feel_simulator.py --preset tools/presets/baseline_pixel_art_320x180.json
python3 tools/hit_feel_simulator.py --kill --json
```

### Install the Skills
Copy any folder from `skills/` into your coding agent's skills directory (for example `.claude/skills/`, `.cursor/skills/`, or upload via your agent's Skills Manager UI).
