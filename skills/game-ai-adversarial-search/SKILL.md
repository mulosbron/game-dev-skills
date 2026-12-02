---
name: game-ai-adversarial-search
description: Router for classic turn-based game AI (Stanford CS221 "Games"): formalize two-player zero-sum games (with optional chance nodes), solve them with Policy Evaluation / Expectimax / Minimax / Expectiminimax, speed search with Alpha-Beta pruning and move ordering, and design depth-limited linear Eval(s) = w . phi(s). Use when building AI opponents for board, card, puzzle or tactics games (chess-like, tic-tac-toe, Connect-4, Nim, turn-based duels) or analysing game-tree complexity. Pure-Python tools, zero dependencies.
---

# Game AI: Adversarial Search (Minimax, Expectimax, Alpha-Beta, Eval)

Turn-based opponents should come from an explicit game model plus a search algorithm, not from hand-written if/else chains. Pick the sub-skill for the stage you are in:

1. **Formalize** the game (`game-formalizer`): `s_start`, `Actions(s)`, `Succ(s,a)`, `IsEnd(s)`, `Utility(s)`, `Player(s)`; add a `nature` player for dice/coins.
2. **Solve** (`adversarial-search-solver`): fixed policies -> Policy Evaluation; random opponent -> Expectimax; adversarial -> Minimax; adversarial + chance -> Expectiminimax. Verify `V(pi_exptmax(7), pi_7) >= V(pi_max, pi_7)` style inequalities.
3. **Speed up** (`alpha-beta-optimizer`): Alpha-Beta keeps the exact Minimax value; good move ordering moves cost from `O(b^{2d})` toward `O(b^{d})`.
4. **Cut depth** (`evaluation-function-designer`): depth-limited search with `Eval(s) = w . phi(s)` when the full tree is intractable.

## Quick start

```powershell
python tools/cli_tool.py --help
python scripts/06_run_all_demos.py
python -m unittest discover -s tests -v
```

`tools/game_engine.py` (abstract `Game` + Buckets/CoinBuckets/Halving/Tree games), `tools/solvers.py`, `tools/eval_framework.py`, `tools/complexity_calculator.py`, `tools/tool_schemas.json` (LLM tool-calling schemas), `skillset_manifest.json` (catalog).

## Engine integration

- Godot / Unity / web: port `Game` to your state struct, keep search on a pure data copy of the board (never on live nodes), and run deep searches over several frames or on a thread.
- Real-time or emergent AI (steering, behavior trees, utility AI) belongs to `limboai`, `yuka`, `boids-flocking` or `awesome-gamedev/ai-behavior-trees-utility-ai` instead.

---

## Integrated Skillset (sub-skills, scripts & tools)


| Sub-skill | Use it for |
|---|---|
| [`adversarial-search-solver`](adversarial-search-solver/SKILL.md) | Selects and runs Policy Evaluation, Expectimax, Minimax, or Expectiminimax on formalized game trees, and analyzes agent-vs-opponent policy interactions using Minimax bound theorems. |
| [`alpha-beta-optimizer`](alpha-beta-optimizer/SKILL.md) | Accelerates exact Minimax search using Alpha-Beta pruning and Eval(s)-guided move ordering without changing the optimal Minimax value. |
| [`evaluation-function-designer`](evaluation-function-designer/SKILL.md) | Designs depth-limited search cutoffs and domain-specific linear evaluation functions Eval(s) = w · phi(s) when full game tree search O(b^{2d}) is intractable. |
| [`game-formalizer`](game-formalizer/SKILL.md) | Formalizes turn-taking, fully observable, two-player zero-sum games (and optional chance/nature extensions) into executable state-based game models. |

**Bundled resources:** `scripts/` · `tests/` · `tools/`

Original skillset overview: [`SKILLSET-README.md`](SKILLSET-README.md). Read the matching sub-skill before running its tools; tool CLIs are relative to this skill folder.
