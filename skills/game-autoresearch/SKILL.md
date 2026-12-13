---
name: game-autoresearch
description: Autonomous reinforcement-learning (RL) game-playing policy research benchmark & harness (`gameautoresearch/gameautoresearch.github.io`) across 7 strategy/card/board games (Clash Royale, Dou Dizhu, Generals.io, Pokémon, Polytopia, Hearthstone Battlegrounds, Hex 13x13) using Harbor's Terminus-2 harness under fixed compute budgets (`recipe` and `network` task variants). Use when setting up, validating, inspecting, or running autonomous RL game-AI experiments and benchmark contracts.
version: "1.0.0"
license: MIT
metadata:
  homepage: "https://gameautoresearch.github.io/"
  repository: "https://github.com/gameautoresearch/gameautoresearch.github.io"
  library_path: "libraries/com.github.gameautoresearch.gameautoresearch"
  tool_path: "tools/game_autoresearch_tool.py"
---

# Game Autoresearch Bench (`gameautoresearch`)

Use this skill when designing, auditing, or running **autonomous reinforcement-learning (RL) agent research** that trains game-playing policies under explicit compute budgets across complex multi-agent / strategy games.

- **Local Library**: `libraries/com.github.gameautoresearch.gameautoresearch`
- **Python CLI Wrapper**: `tools/game_autoresearch_tool.py`
- **Core Harness**: `harness/` — uniform workspace using Harbor's **Terminus-2** researcher across all 7 games with two standardized task variants:
  - `recipe`: Improve training recipe, hyperparameters, self-play/curriculum, reward shaping, or search/evaluation pipeline.
  - `network`: Improve policy/value neural network architecture and representation.

## Supported Game Simulators (7 Games)

| Game | Simulator Directory | Autoresearch Contract Dir |
|---|---|---|
| **Clash Royale** | `simulators/clash/` | `simulators/clash/autoresearch/` |
| **Dou Dizhu** | `simulators/doudizhu/` | `simulators/doudizhu/autoresearch/` |
| **Generals.io** | `simulators/generals/` | `simulators/generals/autoresearch/` |
| **Pokémon** | `simulators/pokemon/` | `simulators/pokemon/autoresearch/` |
| **Polytopia** | `simulators/polytopia/` | `simulators/polytopia/autoresearch/` |
| **Hearthstone Battlegrounds** | `simulators/tavern/` | `simulators/tavern/autoresearch/` |
| **Hex 13×13** | `simulators/hex/` | `simulators/hex/autoresearch/` |

Each game owns a machine-readable contract, game brief, rulebook, and deliberately minimal RL starter under `simulators/<game>/autoresearch/`, plus its own isolated virtual environment (`.venv-*`).

## Quick Start

### 1. Inspect Catalog & Local Repo Readiness (`tools/game_autoresearch_tool.py`)
```powershell
# List all 7 simulators, paths, and available contract files
python tools/game_autoresearch_tool.py catalog --json

# Inspect a specific game's autoresearch brief/contract/README
python tools/game_autoresearch_tool.py inspect generals --json

# Run upstream layout, benchmark-contract, or harness unit checks
python tools/game_autoresearch_tool.py check --mode layout --json
python tools/game_autoresearch_tool.py check --mode contracts --json
python tools/game_autoresearch_tool.py check --mode harness --json
```

### 2. Upstream Local Setup & Verification (inside `libraries/com.github.gameautoresearch.gameautoresearch`)
```bash
# 1. Restore pinned Git metadata and dependency assets for vendored engines
python3 tools/restore_upstream_metadata.py

# 2. Verify repository layout and benchmark contracts
python3 tools/check_layout.py
python3 tools/check_benchmark_contracts.py

# 3. Run local serial check for a single game (no cloud compute provisioned)
python3 tools/check_local.py --game generals

# 4. Run core harness unit tests
python3 -m unittest harness.tests.test_core
```

## Compute & Scoring Guardrails
- **Default GPU Target**: New GPU-backed work defaults to **NVIDIA L40S** unless explicitly overridden (see `docs/compute-defaults.md` for H100/L40S matched smoke tests; existing frozen hardware contracts stay unchanged).
- **Working Directory Rule**: Run the newer games from the `gameautoresearch` repo root; run **Polytopia** relative commands from `simulators/polytopia/`.
- **Provenance & Evidence Integrity**:
  - Never mutate frozen manifests, seed schedules, receipts, or budget ledgers.
  - `check_local.py` writes to a fresh `evidence/` directory each run and provisions zero cloud compute.
  - Source-bound checkpoints require their exact source tree; relocating a checkpoint does not grant compatibility.
  - Official held-out evaluation inputs and proprietary game files are separate; use fresh evaluation inputs for new runs.
  - Short offline smokes verify plumbing only — a live Terminus-2 session is required before scored benchmark claims.

See [`references/simulators-and-contracts.md`](references/simulators-and-contracts.md) for directory layout, upstream license notes, and integration patterns with `game-ai-adversarial-search`.
