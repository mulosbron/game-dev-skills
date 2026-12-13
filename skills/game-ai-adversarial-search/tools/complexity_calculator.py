"""Search Complexity & Effective Depth Calculator for Adversarial Search.

Formulas from the Stanford CS221 Games lecture (d full moves = 2d plies):
  - Full Minimax / Worst-Order Alpha-Beta: O(b^{2d})
  - Random-Order Alpha-Beta:               O(b^{2 * (3/4) * d}) = O(b^{1.5d})
  - Best-Order Alpha-Beta:                 O(b^d)  (doubles searchable depth!)
  - Space complexity (DFS tree search):    O(d)
"""

from __future__ import annotations

import math
from typing import Dict


def analyze_search_complexity(branching: float, depth: float) -> Dict[str, object]:
    """Compute log10 node counts, exact counts (when small), and effective depth gains."""
    if branching < 1 or depth < 1:
        raise ValueError("branching and depth must be >= 1")

    log10_b = math.log10(branching)
    minimax_log10 = 2.0 * depth * log10_b
    random_ab_log10 = 1.5 * depth * log10_b
    best_ab_log10 = 1.0 * depth * log10_b

    def fmt_nodes(log10_val: float) -> str:
        if log10_val <= 12:
            return f"{int(round(10 ** log10_val)):,}"
        exp = int(math.floor(log10_val))
        mantissa = 10 ** (log10_val - exp)
        return f"{mantissa:.2f} x 10^{exp}"

    return {
        "branching_factor_b": branching,
        "full_move_depth_d": depth,
        "plies_2d": 2 * depth,
        "space_complexity": f"O({depth:g})",
        "minimax_worst_order": {
            "formula": "O(b^(2d))",
            "log10_nodes": round(minimax_log10, 2),
            "estimated_nodes": fmt_nodes(minimax_log10),
        },
        "alpha_beta_random_order": {
            "formula": "O(b^(1.5d))",
            "log10_nodes": round(random_ab_log10, 2),
            "estimated_nodes": fmt_nodes(random_ab_log10),
            "effective_depth_same_budget": round(depth * (4.0 / 3.0), 2),
        },
        "alpha_beta_best_order": {
            "formula": "O(b^d)",
            "log10_nodes": round(best_ab_log10, 2),
            "estimated_nodes": fmt_nodes(best_ab_log10),
            "effective_depth_same_budget": round(depth * 2.0, 2),
        },
    }
