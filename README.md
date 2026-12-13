# PlayForge & Agent Game Forge (`game-dev-skills`)

Unified game development workspace, asset/library forge, CLI toolkit, hierarchical agent tree, and skill collection (**113 top-level skills**, **94 `blender-skills` sub-skills**, **79 `awesome-gamedev` sub-skills**, **78 `claude-code-game-studios` studio sub-skills**, **44 Reverse-DNS libraries**, **6 asset collections**, **44 Python CLI tools**, and **18 agent specs** in `agents/`). Compatible with Antigravity, Claude Code, Codex, Gemini CLI, Cursor, and Windsurf.

## Directory Layout

```text
game-dev-skills/
├── AGENTS.md                  # Concise Master Summary, rules & agent tree router
├── CLAUDE.md                  # @AGENTS.md entrypoint
├── README.md                  # Human quick-start & architecture overview
├── agents/                    # Hierarchical agent tree & end-to-end pipelines (18 docs; see agents/README.md)
├── plugin.json                # Antigravity plugin manifest
├── .claude-plugin/plugin.json # Claude Code plugin manifest
├── .codex-plugin/plugin.json  # Codex plugin manifest
├── gemini-extension.json      # Gemini CLI extension config
├── package.json               # 67js & Node runtime deps (`node_modules/`)
├── .polyspoon/                # Polyspoon local procedural runtime
├── assets/                    # Commercial-cleared datasets (Reverse-DNS + LICENSES.txt)
│   ├── co.huggingface.angais.pixel-art-atlas-1.4m/  # 1,409,404 sprites (CC0)
│   ├── co.huggingface.sandflow.sand3d/              # 100k+ 3D objects (CC0 / CC-BY / Apache-2.0)
│   ├── com.amazon.berkeley.abo/                     # 7,953 .glb + convex hulls (CC-BY-4.0)
│   ├── com.threejsassets/                           # 1,041 web-ready low-poly .glb
│   └── org.opengameart.lpc/                         # Liberated Pixel Cup ledger
├── libraries/                 # 44 Reverse-DNS external repos/packages
├── catalogs/                  # 8 offline JSON indexes (`assets_index.json`, `lpc_catalog.json`, `abo_catalog.json`, `pixelfx_catalog.json`, `pixel_art_atlas_index.json`, `polyspoon_catalog.json`, `sand3d_index.json`, `threejsassets_catalog.json`)
├── tools/                     # 44 Python asset, 3D, VFX, level, RL & audio CLIs
├── exports/                   # Generated strips, normal maps, GLBs, levels & shaders
├── docs/                      # Reference guides (`godot-pixel-texture-guide.md`)
├── projects/                  # Local game projects (gitignored; never pushed)
└── skills/                    # 113 top-level skill directories (indexed in AGENTS.md & agents/README.md)
```

## Step-by-Step User & Plugin Guide

### 1. Load as a Plugin or Workspace Pack
All four major agent ecosystems are pre-configured at the root of `game-dev-skills/`:

| Client | Config File | How to Use |
|---|---|---|
| **Antigravity IDE / CLI** | `plugin.json` + `.agents/skills.json` | Installed under `~/.agents/game-dev-skills/` or opened as a workspace — `.agents/skills.json` auto-discovers all 113 skills in `skills/`; reference `@game-dev-skills`. |
| **Claude Code** | `.claude-plugin/plugin.json` + `CLAUDE.md` | Install/load plugin directory (`claude --plugin-dir ~/.agents/game-dev-skills` or copy into project). `CLAUDE.md` imports `@AGENTS.md` and `.claude-plugin/plugin.json` exposes `./skills/` and `./agents/`. |
| **Codex** | `.codex-plugin/plugin.json` (`"skills": "./skills/"`, `"agents": "./agents/"`) | Register plugin/workspace directory so Codex indexes all 113 skills in `./skills/`, 18 agents in `./agents/`, plus `./AGENTS.md`. |
| **Gemini CLI** | `gemini-extension.json` (`"contextFileName": "AGENTS.md"`) | Link or install as an extension (`gemini extensions link ~/.agents/game-dev-skills`). |
| **Cursor / Windsurf** | `AGENTS.md` | Add `@AGENTS.md` or copy `AGENTS.md` + needed `skills/` into your project root. |

### 2. How the 3 Interactive Workflows Operate (`Discover → Report/GDD → Approve → Build`)

1. **Mode 1 — New Game from Scratch (Markdown `GDD.md` Gate):**
   - **Step 1 (`GDD.md`):** The agent first requests a **Markdown GDD (`GDD.md`)**. If you already have one, it only asks about missing technical decisions; otherwise, in 1 brief Q&A round (covering genre, art style, 30s core loop, engine, asset pipeline, v1 exclusions — each with a `(Recommended)` option), it drafts **`GDD.md`** and waits for your approval.
   - **Step 2 (Prototype → Layers):** After approval, it builds a single-scene **60-second playable prototype** with the selected skills/tools, then layers in `game-feel`, VFX/SFX, and QA/level checks.
   - *(Optional Studio Pipeline: `skills/claude-code-game-studios/SKILL.md` with `/start`, `/brainstorm`, `/art-bible`, `/prototype`, `/qa-plan`, `/playtest-report` phases.)*

2. **Mode 2 — Improving an Existing Game (Genre/Art Discovery → Diagnostic & Action Report):**
   - **Step 1 (Understand the Game):** Without modifying code first, the agent reads the game's **genre, sub-type, art style, and engine** from project files and clarifies which area you want improved (**UI/UX, VFX, SFX/Audio, Game Feel, Gameplay/AI, Camera, Physics**).
   - **Step 2 (Problem Detection & Report):** It scans the project and presents a file/line-level **Diagnostic & Action Report** (*"Detected Issues → Proposed UI/VFX/SFX/feel changes"*).
   - **Step 3 (Approved Execution):** After your approval, it applies changes step by step without breaking existing architecture.

3. **Mode 3 — Asset-Only Production (Standalone Asset / VFX / 3D / Audio Generation):**
   - No GDD or full-project audit is required; it only confirms the target engine format (`_stripN.png`, `.glb`, `.tres`, palette/resolution) and directly runs `tools/*.py` or the matching asset skills (`pixelfx`, `vfx-forge`, `polyspoon`, `blender-kiln`, `triposr`, `material-maker`, `spritefusion-sprite-normals`, `generate2dsprite`).

## Skill Highlights by Domain

Grouped the same way as the quick index in [AGENTS.md](AGENTS.md). `blender-skills` holds 94 Blender MCP sub-skills, `awesome-gamedev` routes 79 engine and genre sub-skills, and `claude-code-game-studios` adds 78 studio subskills.

- **Design, Balance, Routers & Production (21):** `awesome-gamedev`, `claude-code-game-studios`, `fantasy-first-design`, `game-engineering`, `game-feel`, `game-health-bar`, `hit-feedback`, `iterative-balance-tuning`, `new-game-developer`, `platformer-forgiveness`, `platformer-jump-feel`, `camera-follow-2d`, `crafting-systems`, `playtest`, `skill-to-script`, `sustainable-indie-dev`, `web-2d-games`, `level-pipeline`, `gamedev-vfx-rig-mcp`, `reference-to-game`, `opengame-studio`.
- **Godot 4 Ecosystem (10):** `godot`, `godot-fake-3d-character`, `godot-jolt`, `godot-voxel`, `terrain3d`, `limboai`, `phantom-camera`, `dialogic`, `godot-mcp`, `godot-pixel-pipeline`.
- **C++ Rendering, Physics, Anim, Nav & VFX (5):** `the-forge`, `jolt-physics`, `ozz-animation`, `recastnavigation`, `effekseer`.
- **Web 3D, Multiplayer & JS AI (7):** `opengame`, `colyseus`, `three-quarks`, `yuka`, `build-67js-scene`, `render-67js-media`, `forgeax-engine`.
- **2D Art, Isometric, Cleanup, Maps, VFX & QA (39):** `claude-pxl`, `rigby2d`, `tdsm`, `generate2dmedia`, `generate2dsprite`, `generate2dmap`, `wang-tiles`, `water-shorelines`, `see-through`, `atmospheric-perspective`, `shadowcasting`, `sprite-stacking`, `pixel-perfect`, `loot-window`, `video2dsprite`, `sprite-gen`, `codeart2d`, `backgroundremover`, `xprite-pixelate`, `pixel-snapper`, `spritefusion-pixel-snapper`, `spritefusion-sprite-normals`, `image-to-pixel`, `flat2iso`, `pixelorama`, `ldtk`, `lpc-character-generator`, `creature-gen`, `pixelfx`, `vfx-forge`, `game-enemy-death-effects`, `game-uv-mapped-sprites`, `pixel-composer`, `pixel-art-atlas`, `pixel-asset-manager`, `voxl`, `ink-studio`, `markovjunior`, `pixel-postfx`.
- **3D Models, Blender, PBR & Harmonization (12):** `blender-skills`, `blender-kiln`, `mcp-for-blender`, `glb-forge`, `asset-harmonizer`, `polyspoon`, `material-maker`, `mesh-splatting`, `triposr`, `sand3d-to-roblox`, `unirig`, `pro-3d-animator`.
- **Environment FX, Feel, Transitions, Capture & Game AI (16):** `trail-texture-2d`, `interactive-tall-grass`, `pixel-art-wind-trees`, `pixel-art-pond-water`, `pixel-art-snow-and-ice`, `pixel-art-day-night-lut`, `boids-flocking`, `invincibility-frames-2d`, `pixel-art-screen-transitions`, `pixel-potion-liquid-slosh`, `crt-shader`, `sprite-scene-extractor`, `freemocap`, `game-ai-adversarial-search`, `game-autoresearch`, `ohmygame-studio`.
- **Minigames & Design Review (3):** `minigame-workflow`, `minigame-qa`, `sakurai-design-review`.

## Hierarchical Agent Tree (`agents/`)

See [`agents/README.md`](agents/README.md) for the full visual orchestration tree, 113-skill coverage ledger, and 44-tool routing matrix:
- **Root Pipeline Entrypoints (`agents/`):** `asset-scout.md`, `pixel-2d-pipeline.md`, `3d-forge-pipeline.md`, `game-feel-qa.md`, `asset-harmonizer-agent.md`
- **Orchestrator & Specialist Branches:** `00-orchestrator/` → `01-2d-games/` · `02-25d-isometric/` · `03-2d-asset-vfx-forge/` · `04-3d-worlds-pipeline/` · `05-web-multiplayer-qa/`

## CLI Quick Reference (`tools/`)

```powershell
# Unified search across all 8 asset catalogs (or filter with --source 2d / 3d / libraries,atlas) with JSON output
python tools/asset_search.py search "sword" --source all --limit 20 --json
python tools/asset_search.py sources --json
python tools/asset_search.py inspect cottage --source polyspoon --json

# Search & build procedural low-poly 3D models (Polyspoon)
python tools/polyspoon_tool.py search "tree" --json

# Search 1.4M CC0 sprites & export GameMaker _stripN.png
python tools/pixel_atlas_manager.py search "dragon" --subjects-only --json
python tools/pixel_atlas_manager.py strip --subject "baby dragon" --count 6 --scale 2

# Snap AI pixel art to integer grid & generate 2D normal maps
python tools/pixel_snapper.py "path/to/sprite.png" --palette pico8 --json
python tools/normal_map_gen.py "path/to/sprite.png" --preview

# Search Sand3D / ABO / ThreeJS 3D asset catalogs & optimize GLBs
python tools/sand3d_manager.py search "chest" --json
python tools/abo_manager.py search "chair" --category chair --json
python tools/threejsassets_manager.py search "chair" --limit 5 --json
```

## Commercial Clearance & Provenance

All bundled `assets/` collections track licenses in `LICENSES.txt` (`CC0 1.0`, `CC-BY-4.0`, `Apache-2.0`, Free Commercial License v1 — zero NC restrictions on asset packs), and `libraries/` follows Reverse-DNS naming (`com.github.*`, `org.opengameart.*`, etc.). Not every library is MIT: several are Apache-2.0, GPL-3.0 or CC-BY-SA, and each keeps its own license file. TDSM, the RPG Maker MZ LPC kit, lpctools and restricted threejsassets exports are kept local only. The affected SpriteCook examples were reimplemented and the skills link to the original design articles. See [VENDORED.md](VENDORED.md#kept-local-only) for distribution exclusions.

## Related Packs
- `~/.agents/gamification-skills/` — Education-oriented classroom, card, board, and escape-room gamification.
- `~/.agents/worldgen-skills/` — Procedural world, terrain, biome, dungeon, and engine-agnostic PCG algorithm skills (`pcg-algorithms`).


## Minigames

- [Minigame Workflow](skills/minigame-workflow/SKILL.md) guides an original game from a playable core loop to release review.
- [Minigame QA](skills/minigame-qa/SKILL.md) verifies a playable build with observations and reproduction steps.
- [Sakurai-Inspired Design Review](skills/sakurai-design-review/SKILL.md) examines player choices, tradeoffs, and feedback.

## Local projects and references

See [vendored projects](VENDORED.md) for upstream sources, revisions, and import details.

- [ai-3d-animator-skill](libraries/com.github.matinsizen.ai-3d-animator-skill/) — 3D character animation, scene templates, and rendering
- [Pro 3D Animator skill](skills/pro-3d-animator/SKILL.md) — Entry point for the upstream workflow, templates, and examples.
- [ark-pixel-font](libraries/com.github.takwolf.ark-pixel-font/) — Multilingual bitmap pixel font and build tools
- [chatgpt-pixel-effects](libraries/com.github.kasperzackgames.chatgpt-pixel-effects/) — GIF-to-spritesheet pipeline and Godot VFX example
- [framemill](libraries/com.github.ghreprimand.framemill/) — Blender-backed directional sprite sheets from animated 3D models
- [game-enemy-death-effects](skills/game-enemy-death-effects/) — 2D enemy death effects and timing
- [game-uv-mapped-sprites](skills/game-uv-mapped-sprites/) — Bake and reuse UV-mapped 2D sprite animations
- [godot-aseprite-wizard](libraries/com.github.viniciusgerevini.godot-aseprite-wizard/) — Import Aseprite animations into Godot
- [Image-to-Pixel](libraries/com.github.tezumie.image-to-pixel/) — Vendored revision `aaaa033` with the newer editor playback controls.
- [kanaworks-sakuga-vfx](libraries/com.github.kanaworksai-hue.kanaworks-sakuga-vfx/) — Anime-style flipbooks with Godot, Unity, and web integrations. See the project license for asset terms.
- [motionbricks](libraries/com.github.nvlabs.motionbricks/) — Character motion synthesis with modular primitives
- [ohmygame](libraries/com.github.whitetowerai.ohmygame/) — Desktop game studio with the [OhMyGame Studio skill](skills/ohmygame-studio/SKILL.md)
- [parametric-topdown-pixel-architecture](libraries/com.github.zengkailin.parametric-topdown-pixel-architecture/) — Parametric buildings rendered as top-down pixel sprites
- [pixel-art-fixer](libraries/com.github.retro-diffusion.pixel-art-fixer/) — Repair pixel alignment and colors in raster art
- [superpowers-asset-packs](assets/com.github.sparklinlabs.superpowers-asset-packs/) — CC0 2D and 3D game asset packs

## Local files

Use `.env.example` or a skill's documented configuration as a template. Local credentials, generated output, and downloaded assets belong in ignored paths. Read the relevant skill or upstream reference for setup and download instructions.
