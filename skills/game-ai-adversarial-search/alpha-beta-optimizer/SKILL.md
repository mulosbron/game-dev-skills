---
name: alpha-beta-optimizer
description: Accelerates exact Minimax search using Alpha-Beta pruning and Eval(s)-guided move ordering without changing the optimal Minimax value. Use when optimizing game tree search speed, tracing pruning intervals, or benchmarking branching/depth complexity.
---

> **Nested sub-skill of [`game-ai-adversarial-search`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Alpha-Beta Optimizer Skill

## Core Intuition (Optimal Path & Interval Intersection)
- Every node along the **optimal path** from root to terminal leaf shares the **exact same value**.
- Maintain two running bounds along the current path:
  - **$\alpha$** (lower bound on Max ancestors): maximum value the Agent (`+1`) is already guaranteed to achieve.
  - **$\beta$** (upper bound on Min ancestors): minimum value the Opponent (`-1`) is already guaranteed to hold the Agent to.
- Valid optimal values must lie in the intersection $[\alpha, \beta]$.
- **Pruning Condition**: As soon as **$\alpha \ge \beta$** (no non-trivial interval overlap), immediately stop exploring remaining siblings in the current subtree.

## Complexity Impact of Move Ordering
Move ordering dramatically governs pruning efficiency:

| Ordering Strategy | Time Complexity | Practical Effect |
| :--- | :--- | :--- |
| **Worst ordering** | $O(b^{2d})$ | No pruning; explores entire tree |
| **Random ordering** | $O(b^{2 \cdot \frac{3}{4} d}) = O(b^{1.5d})$ | Significant automatic speedup |
| **Best ordering** | $O(b^{d})$ | **Doubles** searchable depth (e.g., depth 10 → depth 20) |

## Eval(s)-Guided Move Ordering Rule
Use your evaluation function `Eval(s)` to sort successor actions before recursing:
- At **Max nodes (`+1`)**: order successors by **decreasing** `Eval(succ)` (best moves for agent first → raises $\alpha$ fast).
- At **Min nodes (`-1`)**: order successors by **increasing** `Eval(succ)` (best moves for opponent first → lowers $\beta$ fast).

## Tool Execution
- Run `tools/solvers.py:alpha_beta_search` with `eval_fn` and `order_moves=True`.
- Trace exact pruning steps via `python3 scripts/04_alpha_beta_tracer.py` or `python3 tools/cli_tool.py prune-trace`.
- Estimate search budgets via `python3 tools/cli_tool.py complexity --branching B --depth D`.
