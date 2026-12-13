#!/usr/bin/env python3
"""Script 05: Depth-Limited Search, Feature-Based Eval(s) & Move Ordering Benchmark.

Demonstrates:
  1. Chess feature-based linear evaluation function Eval(s) = w · phi(s).
  2. Depth-limited Minimax vs Alpha-Beta (unordered vs Eval-ordered) on HalvingGame(N=40).
  3. Complexity scaling comparison (Chess b=35, d=50 and depth-doubling demo b=10, d=10).
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.complexity_calculator import analyze_search_complexity
from tools.eval_framework import chess_material_mobility_evaluator, halving_heuristic_eval
from tools.game_engine import HalvingGame
from tools.solvers import alpha_beta_search, minimax


def run() -> None:
    print("=== 1. Chess Linear Evaluation Function Eval(s) = w · phi(s) ===")
    chess_eval = chess_material_mobility_evaluator(
        piece_counts_white={"K": 1, "Q": 1, "R": 2, "B": 2, "N": 1, "P": 7},
        piece_counts_black={"K": 1, "Q": 1, "R": 2, "B": 1, "N": 2, "P": 6},
        legal_moves_white=34,
        legal_moves_black=26,
        center_control_diff=2.0,
        king_safety_diff=1.0,
    )
    print(f"  Eval(s) = {chess_eval['eval_score']:.2f}")
    print(f"  Contributions = {chess_eval['contributions']}\n")

    print("=== 2. Depth-Limited Search & Move Ordering on HalvingGame(N=40, depth=10) ===")
    game = HalvingGame(N=40)
    mm = minimax(game, max_depth=10, eval_fn=halving_heuristic_eval)
    ab_plain = alpha_beta_search(
        game, max_depth=10, eval_fn=halving_heuristic_eval, order_moves=False
    )
    ab_ordered = alpha_beta_search(
        game, max_depth=10, eval_fn=halving_heuristic_eval, order_moves=True
    )
    assert abs(mm.value - ab_plain.value) < 1e-9
    assert abs(mm.value - ab_ordered.value) < 1e-9

    print(f"  Minimax (depth=10):                value={mm.value:+.3f}, nodes={mm.nodes_visited}")
    print(
        f"  Alpha-Beta (unordered):            value={ab_plain.value:+.3f}, "
        f"nodes={ab_plain.nodes_visited}, pruned={ab_plain.pruned_branches}"
    )
    print(
        f"  Alpha-Beta (Eval-ordered moves):   value={ab_ordered.value:+.3f}, "
        f"nodes={ab_ordered.nodes_visited}, pruned={ab_ordered.pruned_branches}\n"
    )

    print("=== 3. Complexity & Depth-Doubling Analysis ===")
    for label, b, d in [("Chess (lecture)", 35, 50), ("Depth-10 Demo", 10, 10)]:
        comp = analyze_search_complexity(b, d)
        print(f"  {label} (b={b}, d={d} full moves = {int(comp['plies_2d'])} plies):")
        print(f"    Minimax / Worst AB  O(b^2d):   {comp['minimax_worst_order']['estimated_nodes']}")
        print(
            f"    Random-Order AB     O(b^1.5d): {comp['alpha_beta_random_order']['estimated_nodes']}"
        )
        print(
            f"    Best-Order AB       O(b^d):    {comp['alpha_beta_best_order']['estimated_nodes']} "
            f"(same budget reaches depth {comp['alpha_beta_best_order']['effective_depth_same_budget']})"
        )


if __name__ == "__main__":
    run()
