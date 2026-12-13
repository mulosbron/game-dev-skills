#!/usr/bin/env python3
"""Script 03: Expectiminimax on Coin-Flip Buckets Game (Lecture [52:24 - 56:56]).

Agent picks A, B, or C -> Coin flips (50% tails = stay, 50% heads = shift left with wraparound)
-> Adversarial Opponent picks minimum in resulting bin.
Expected optimal value = -2.0 by choosing bucket C.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.game_engine import CoinBucketsGame
from tools.solvers import expectiminimax


def run() -> None:
    game = CoinBucketsGame()
    s0 = game.startState()

    print("=== Expectiminimax: Coin-Flip Wraparound Buckets Game ===")
    for bucket in game.actions(s0):
        chance_state = game.succ(s0, bucket)
        sub_res = expectiminimax(game, chance_state)
        print(f"  If Agent picks '{bucket}': expected adversarial value = {sub_res.value:.2f}")

    res = expectiminimax(game)
    print(f"\nOptimal Expectiminimax Choice: '{res.action}' with V_exptminimax = {res.value:.2f}")
    assert abs(res.value - (-2.0)) < 1e-9 and res.action == "C"


if __name__ == "__main__":
    run()
