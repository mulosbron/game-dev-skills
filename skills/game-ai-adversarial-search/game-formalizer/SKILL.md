---
name: game-formalizer
description: Formalizes turn-taking, fully observable, two-player zero-sum games (and optional chance/nature extensions) into executable state-based game models. Use when the user describes rules of a board, number, or strategy game and wants a formal game tree specification or Python Game class.
---

> **Nested sub-skill of [`game-ai-adversarial-search`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Game Formalizer Skill

## When to Use
- Converting natural-language game rules into a formal state-based model.
- Distinguishing between **Search** (single agent), **MDPs** (agent vs. stochastic nature), and **Games** (agent vs. intelligent adversary).
- Implementing a reusable `Game` subclass compatible with `tools/game_engine.py` and `tools/solvers.py`.

## Core Assumptions & Scope
This formulation targets:
1. **Two-player** (Agent `+1` vs. Opponent `-1`), optionally extended with a **Chance / Nature** player (`0`).
2. **Turn-taking** (not simultaneous games like Rock-Paper-Scissors).
3. **Full observability** (all players see the full state; not hidden-information games like Poker/POMDPs).
4. **Zero-sum** ($\text{Utility}_{\text{opp}}(s) = -\text{Utility}_{\text{agent}}(s)$).

## Mandatory 6-Component Specification
Every formalized game MUST define these six primitives:

1. **`startState() -> state`**: Initial state $s_{\text{start}}$. Must encode both the game configuration **and** whose turn it is.
2. **`player(state) -> {+1, -1, 0}`**: Extracts who is in control at `state` (`+1` = agent/maximizer, `-1` = opponent/minimizer, `0` = chance/nature).
3. **`actions(state) -> list[action]`**: Legal actions available to `player(state)` in `state`.
4. **`succ(state, action) -> next_state`**: Deterministic transition function returning the resulting state (with updated turn).
5. **`isEnd(state) -> bool`**: Checks whether `state` is a terminal (leaf) state.
6. **`utility(state) -> float`**: Defined **only** when `isEnd(state)` is `True`. Returns the agent's (`+1`) utility; opponent utility is implicitly `-utility(state)`.

> **Key Property**: Unlike MDPs, utilities are awarded **only at terminal states**, not at intermediate transitions.

## Reference Blueprints
- **Halving Game (`n`)**:
  - `state = (player, number)`, `startState = (+1, n)`
  - `actions = ['-', '/']` (decrement `n - 1`, integer halve `n // 2`)
  - `isEnd = (number == 0)`
  - `utility = player * float('inf')` (the player left with `0` wins)
- **Chess**:
  - `state = (board_pieces, current_turn)`
  - `actions = all legal chess moves for player(state)`
  - `isEnd = checkmate or draw`
  - `utility = +inf (white wins), 0 (draw), -inf (black wins)`
- **Chance-Augmented Games**:
  - Add player `0` (`CHANCE`) and define `chanceDistribution(state) -> list[(action, prob)]` where probabilities sum to `1.0`.

## Workflow
1. Identify players, state representation (must include turn!), terminal conditions, and zero-sum utility.
2. Verify whether randomness exists; if so, insert explicit `CHANCE` (`0`) nodes rather than mixing randomness into `succ`.
3. Subclass `Game` in `tools/game_engine.py` and run `tools/cli_tool.py solve` to validate the game tree.
