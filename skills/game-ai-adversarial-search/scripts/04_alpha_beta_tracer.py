#!/usr/bin/env python3
"""Script 04: Alpha-Beta Pruning Step-by-Step Tracer & Ordering Impact (Lecture [01:02:55 - 01:20:48]).

Traces all three Alpha-Beta trees from the lecture:
  1. Simple tree:  Max(Min(3, 5), Min(2, 10))  -> prunes 10!
  2. Swapped tree: Max(Min(2, 10), Min(3, 5))  -> 0 branches pruned (order matters!)
  3. Three-branch: Min(9, 7), Min(6, 100, 200), Min(8, 3) -> prunes middle branch, returns 7!
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.cli_tool import build_lecture_tree
from tools.solvers import alpha_beta_search, minimax


def run() -> None:
    for name in ["simple", "swapped", "three-branch"]:
        tree = build_lecture_tree(name)
        mm = minimax(tree)
        ab = alpha_beta_search(tree, record_trace=True)
        assert mm.value == ab.value, "Alpha-Beta must match exact Minimax value!"
        print(f"\n=== Alpha-Beta Trace: '{name}' ===")
        print(
            f"Optimal value={ab.value}, action={ab.action} | "
            f"Minimax nodes={mm.nodes_visited}, Alpha-Beta nodes={ab.nodes_visited}, "
            f"Pruned branches={ab.pruned_branches}"
        )
        for line in ab.trace:
            print(" ", line)


if __name__ == "__main__":
    run()
