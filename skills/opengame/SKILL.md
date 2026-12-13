---
name: opengame
description: "OpenGame (leigest519/OpenGame, CUHK MMLab, Apache-2.0) end-to-end agentic web game creation framework located at libraries/com.github.leigest519.opengame (Node >=20). Combines Template Skill (modular Vite + React + Tailwind + TypeScript + Phaser skeletons for grid_logic, platformer, top_down, tower_defense, and ui_heavy genres), Debug Skill (headless browser execution, error diagnosis, repair, validation, and evolving fix protocols), structured GDD/asset/debug protocols, and the opengame headless CLI. Use when scaffolding end-to-end web games, reusing OpenGame's genre templates or debug loop protocols, or running the opengame CLI."
---

# OpenGame (`opengame`)

Open-source agentic framework for end-to-end web game creation (`libraries/com.github.leigest519.opengame`, v0.6.0, Apache-2.0, `leigest519/OpenGame`, arXiv:2604.18394).

---

## 1. Reusable Game Skill Assets (Zero-Install Reference & Scaffolds)

Even without running the standalone `opengame` CLI, you can directly reuse OpenGame's curated web-game skeletons, protocols, and debug loops inside any `projects/<game>/` web game:

| Component | Path under `libraries/com.github.leigest519.opengame/` | What It Gives You |
|---|---|---|
| **Core Web Template** | `agent-test/templates/core/` | Vite + React + Tailwind + TypeScript base web-game skeleton |
| **Genre Module Templates** | `agent-test/templates/modules/` | Plug-in skeletons for `grid_logic`, `platformer`, `top_down`, `tower_defense`, and `ui_heavy` |
| **Template Skill Engine** | `agent-test/template-skill/` | Meta-template extractor, classifier, abstractor, merger, and library evolution scripts |
| **Debug Skill Engine** | `agent-test/debug-skill/` | Automated headless debug loop (`runner`, `diagnoser`, `repairer`, `validator`, `recorder`, `protocol-manager`) + `seed-protocol/protocol.json` |
| **GDD, Asset & Debug Docs** | `agent-test/docs/` | `gdd/core.md`, `asset_protocol.md`, `debug_protocol.md`, and per-genre specs in `docs/modules/` |
| **Agent Prompts** | `agent-test/prompts/` | `default.md` and `custom.md` end-to-end game-generation prompts |

---

## 2. Running the `opengame` Headless CLI (Node.js ≥ 20)

Build from source inside `libraries/com.github.leigest519.opengame`:

```powershell
cd libraries/com.github.leigest519.opengame
npm install
npm run build
npm link
```

Configure API keys (copy `.env.example` or export env vars — OpenGame ships with no default keys):
- **Main LLM (OpenAI-compatible or local `GameCoder-27B`):** `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`
- **Optional Asset Modalities (configured independently):** `OPENGAME_IMAGE_PROVIDER` (`tongyi | doubao | openai-compat`) + `OPENGAME_IMAGE_API_KEY`, plus `OPENGAME_REASONING_*`, `OPENGAME_VIDEO_*`, `OPENGAME_AUDIO_*`
- **External workspace paths:** Set `GAME_TEMPLATES_DIR` to `.../agent-test/templates` and `GAME_DOCS_DIR` to `.../agent-test/docs` when generating games outside `agent-test/`.

Run a one-shot headless game generation inside an empty `projects/<game>/` folder:

```powershell
opengame -p "Build a top-down action RPG prototype with WASD movement, melee dash, and 3 enemy waves." --yolo
```

- Headless mode auto-elevates file edits (`auto-edit`); pass `--yolo` only when you want the CLI to execute shell commands (such as `npm install` / `npm run dev` / tests).

---

## 3. Pairing with `game-dev-skills`

- **Web Architecture:** Pair with `skills/web-2d-games/SKILL.md` (Phaser 3 + React + Zustand + Vite) and `skills/colyseus/SKILL.md` (multiplayer).
- **Art & Juice:** Replace placeholder visuals with `agents/pixel-2d-pipeline.md` (`generate2dsprite`, `claude-pxl`, `pixelfx`, `vfx-forge`, `game-health-bar`, `hit-feedback`).
- **Verification:** Combine OpenGame's `debug_protocol.md` / `debug-skill` with `skills/voxl/SKILL.md` or Playwright smoke tests for end-to-end playability checks.

---

## Reference Docs

- Root README & playable demo links: `libraries/com.github.leigest519.opengame/README.md`
- Quickstart & test harness: `libraries/com.github.leigest519.opengame/agent-test/QUICKSTART.md`
- Headless mode & API keys: `libraries/com.github.leigest519.opengame/docs/users/features/headless.md` · `docs/users/configuration/api-keys.md`
