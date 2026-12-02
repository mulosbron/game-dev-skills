---
name: adversarial-search-solver
description: Selects and runs Policy Evaluation, Expectimax, Minimax, or Expectiminimax on formalized game trees, and analyzes agent-vs-opponent policy interactions using Minimax bound theorems. Use when computing optimal moves, evaluating policies, or modeling stochastic vs. adversarial opponents.
---

> **Nested sub-skill of [`game-ai-adversarial-search`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# Adversarial Search Solver Skill

## Algorithm Routing Guide
Choose the exact recurrence based on what is known about the opponent and environment:

| Scenario | Algorithm | Agent Node (`+1`) | Opponent Node (`-1`) | Chance Node (`0`) |
| :--- | :--- | :--- | :--- | :--- |
| Both policies $\pi_{\text{agent}}, \pi_{\text{opp}}$ given | **Policy Evaluation** | $\sum_a \pi_{\text{agent}}(s,a) V(\text{succ}(s,a))$ | $\sum_a \pi_{\text{opp}}(s,a) V(\text{succ}(s,a))$ | $\sum_a P(s,a) V(\text{succ}(s,a))$ |
| Opponent policy $\pi_{\text{opp}}$ known (stochastic or deterministic) | **Expectimax** | $\max_a V(\text{succ}(s,a))$ | $\sum_a \pi_{\text{opp}}(s,a) V(\text{succ}(s,a))$ | N/A |
| Opponent unknown / worst-case adversary | **Minimax** | $\max_a V(\text{succ}(s,a))$ | $\min_a V(\text{succ}(s,a))$ | N/A |
| Worst-case adversary + stochastic nature (dice/coin) | **Expectiminimax** | $\max_a V(\text{succ}(s,a))$ | $\min_a V(\text{succ}(s,a))$ | $\sum_a P(s,a) V(\text{succ}(s,a))$ |

Base case for all recurrences: if `isEnd(s)`, return `utility(s)`.

## Policy Types
- **Deterministic policy**: $\pi_p(s) \to a$ (special case of stochastic policy with probability `1.0` on `a`).
- **Stochastic policy**: $\pi_p(s, a) \in [0, 1]$ with $\sum_a \pi_p(s, a) = 1$.
- **Minimax optimal policies**:
  - $\pi_{\max}(s) = \arg\max_{a \in \text{Actions}(s)} V_{\text{minimax}}(\text{succ}(s, a))$
  - $\pi_{\min}(s) = \arg\min_{a \in \text{Actions}(s)} V_{\text{minimax}}(\text{succ}(s, a))$

## Three Fundamental Minimax Bound Properties
For any alternative opponent policy $\pi_7$ and its best-response agent policy $\pi_{\text{exptmax}(7)}$:
1. **Upper bound against a minimizer**:
   $$V(\pi_{\max}, \pi_{\min}) \ge V(\pi_{\text{agent}}, \pi_{\min})$$
   *(If the opponent truly minimizes, no policy beats $\pi_{\max}$.)*
2. **Lower bound guarantee**:
   $$V(\pi_{\max}, \pi_{\min}) \le V(\pi_{\max}, \pi_{\text{opp}})$$
   *(Playing $\pi_{\max}$ guarantees at least the minimax value even if the opponent deviates.)*
3. **Exploitation gain when opponent is known**:
   $$V(\pi_{\max}, \pi_7) \le V(\pi_{\text{exptmax}(7)}, \pi_7)$$
   *(If you know the opponent's policy $\pi_7$, Expectimax exploits it better than conservative Minimax.)*

## Tool Execution
Use `tools/solvers.py` (`policy_evaluation`, `expectimax`, `minimax`, `expectiminimax`) or run:
- `python3 scripts/02_buckets_policy_matrix.py` to verify all 3 inequalities.
- `python3 scripts/03_expectiminimax_coin_buckets.py` for chance-node evaluation.
