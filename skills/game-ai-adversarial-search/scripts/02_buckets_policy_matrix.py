#!/usr/bin/env python3
"""Script 02: Buckets Game 2x2 Policy Matrix & Minimax Bounds (Lecture [38:11 - 52:24]).

Reproduces the exact 2x2 table from the lecture:
  - V(pi_max,        pi_min) =  1
  - V(pi_exptmax(7), pi_min) = -5
  - V(pi_max,        pi_7)   =  2
  - V(pi_exptmax(7), pi_7)   =  5
and verifies all three Minimax bound inequalities.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.game_engine import BucketsGame
from tools.solvers import expectimax, minimax, policy_evaluation, uniform_random_policy


def run() -> None:
    game = BucketsGame()  # A=[-50, 50], B=[1, 3], C=[-5, 15]

    pi_max = lambda g, s: minimax(g, s).action
    pi_min = lambda g, s: minimax(g, s).action
    pi_exptmax_7 = lambda g, s: expectimax(g, uniform_random_policy, s).action
    pi_7 = uniform_random_policy

    v_max_min = policy_evaluation(game, pi_max, pi_min).value
    v_expt_min = policy_evaluation(game, pi_exptmax_7, pi_min).value
    v_max_7 = policy_evaluation(game, pi_max, pi_7).value
    v_expt_7 = policy_evaluation(game, pi_exptmax_7, pi_7).value

    header_col = "Agent / Opponent"
    print("=== Buckets Game: 2x2 Policy Interaction Matrix ===")
    print(f"Buckets: {game.buckets}\n")
    print(f"{header_col:<22} | {'pi_min (Adversarial)':>20} | {'pi_7 (Stochastic 50/50)':>23}")
    print("-" * 72)
    print(f"{'pi_max (Minimax)':<22} | {v_max_min:>20.1f} | {v_max_7:>23.1f}")
    print(f"{'pi_exptmax(7)':<22} | {v_expt_min:>20.1f} | {v_expt_7:>23.1f}")
    print()

    ineq1 = v_max_min >= v_expt_min
    ineq2 = v_max_min <= v_max_7
    ineq3 = v_max_7 <= v_expt_7
    print("Minimax Bound Theorems:")
    print(f"  1. Upper bound vs minimizer: V(max, min)={v_max_min} >= V(expt, min)={v_expt_min}  -> {ineq1}")
    print(f"  2. Lower bound guarantee:    V(max, min)={v_max_min} <= V(max, 7)={v_max_7}      -> {ineq2}")
    print(f"  3. Known-opponent exploit:   V(max, 7)={v_max_7}   <= V(expt, 7)={v_expt_7}     -> {ineq3}")
    assert ineq1 and ineq2 and ineq3, "Minimax inequality check failed!"


if __name__ == "__main__":
    run()
