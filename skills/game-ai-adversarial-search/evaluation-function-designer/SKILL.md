---
name: evaluation-function-designer
description: Designs depth-limited search cutoffs and domain-specific linear evaluation functions Eval(s) = w · phi(s) when full game tree search O(b^{2d}) is intractable. Use when scaling Minimax/Alpha-Beta to large games like Chess or custom strategy games.
---

> **Nested sub-skill of [`game-ai-adversarial-search`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Evaluation Function Designer Skill

## When to Use
Full minimax requires $O(b^{2d})$ time ($d$ full moves = $2d$ plies) and $O(d)$ space. For Chess ($b \approx 35, d \approx 50$), full search is physically impossible. Use depth-limited search with `Eval(s)` whenever the full tree exceeds your compute budget.

## Depth-Limited Recurrence
Track remaining depth `d` (decremented at each ply or move):
- If `isEnd(s)`: return `utility(s)`
- If `d == 0`: return `Eval(s)` (weak estimate of $V_{\text{minimax}}(s)$)
- Otherwise: apply standard Max / Min / Chance recursion with `d - 1`.

## Feature-Based Linear Design
Model `Eval(s)` as a weighted dot product of domain-specific features:
$$\text{Eval}(s) = w \cdot \phi(s) = \sum_i w_i \, \phi_i(s)$$

### Feature Engineering Checklist (Domain-Specific)
1. **Material Balance**: Piece count differences between Agent and Opponent (e.g., $\text{Kings}_{\text{agent}} - \text{Kings}_{\text{opp}}$ with huge weight, plus Queens, Rooks, Bishops, Knights, Pawns).
2. **Mobility**: Difference in legal actions available (`len(actions_agent) - len(actions_opp)`).
3. **Positional / Structural Control**: King safety, center control, tempo, or territory metrics.
4. **Symmetry & Sign Convention**: Positive values MUST favor the Agent (`+1`), negative values MUST favor the Opponent (`-1`), and `0` indicates an even position.

## Important Caveat
Unlike A* heuristics (which preserve optimality under admissibility/consistency), `Eval(s)` provides **no mathematical error guarantee** on approximation accuracy. Weights $w$ can be hand-tuned initially and later learned from gameplay data (e.g., TD learning).

## Tool Execution
Use `tools/eval_framework.py` (`LinearFeatureEvaluator`, `chess_material_mobility_evaluator`) and `scripts/05_depth_limited_eval_demo.py`.
