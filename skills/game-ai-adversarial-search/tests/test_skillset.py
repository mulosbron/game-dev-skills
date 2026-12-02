"""Comprehensive unit & integration tests for the Stanford Game AI Skillset."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from tools.cli_tool import build_lecture_tree
from tools.complexity_calculator import analyze_search_complexity
from tools.eval_framework import (
    chess_material_mobility_evaluator,
    halving_heuristic_eval,
    order_actions_by_eval,
)
from tools.game_engine import BucketsGame, CoinBucketsGame, HalvingGame
from tools.solvers import (
    alpha_beta_search,
    expectimax,
    expectiminimax,
    minimax,
    policy_evaluation,
    uniform_random_policy,
)


class TestStanfordGameAISkillset(unittest.TestCase):
    def test_buckets_minimax_and_expectimax(self) -> None:
        game = BucketsGame()
        mm = minimax(game)
        self.assertEqual(mm.action, "B")
        self.assertEqual(mm.value, 1.0)

        em = expectimax(game, opponent_policy=uniform_random_policy)
        self.assertEqual(em.action, "C")
        self.assertEqual(em.value, 5.0)

    def test_buckets_policy_evaluation_and_bounds(self) -> None:
        game = BucketsGame()
        # Lecture [22:35]: Agent always picks A, opponent 50/50 -> value 0
        always_a = lambda _g, _s: "A"
        self.assertEqual(policy_evaluation(game, always_a, uniform_random_policy).value, 0.0)

        pi_max = lambda g, s: minimax(g, s).action
        pi_min = lambda g, s: minimax(g, s).action
        pi_expt_7 = lambda g, s: expectimax(g, uniform_random_policy, s).action

        v_max_min = policy_evaluation(game, pi_max, pi_min).value
        v_expt_min = policy_evaluation(game, pi_expt_7, pi_min).value
        v_max_7 = policy_evaluation(game, pi_max, uniform_random_policy).value
        v_expt_7 = policy_evaluation(game, pi_expt_7, uniform_random_policy).value

        self.assertEqual((v_max_min, v_expt_min, v_max_7, v_expt_7), (1.0, -5.0, 2.0, 5.0))
        self.assertGreaterEqual(v_max_min, v_expt_min)
        self.assertLessEqual(v_max_min, v_max_7)
        self.assertLessEqual(v_max_7, v_expt_7)

    def test_coin_buckets_expectiminimax(self) -> None:
        game = CoinBucketsGame()
        res = expectiminimax(game)
        self.assertEqual(res.action, "C")
        self.assertAlmostEqual(res.value, -2.0)

    def test_halving_game_minimax_matches_alpha_beta(self) -> None:
        for n in [1, 2, 5, 10, 15]:
            game = HalvingGame(N=n)
            mm = minimax(game)
            ab = alpha_beta_search(game)
            self.assertEqual(mm.value, ab.value)
            self.assertLessEqual(ab.nodes_visited, mm.nodes_visited)

        # Lecture [36:38]: At N=15, subtracting to 14 keeps winning line (+inf), dividing to 7 loses (-inf)
        g15 = HalvingGame(N=15)
        self.assertEqual(minimax(g15).value, float("inf"))
        self.assertEqual(minimax(g15).action, "-")
        self.assertEqual(minimax(g15, g15.succ(g15.startState(), "/")).value, float("-inf"))

    def test_alpha_beta_pruning_lecture_trees(self) -> None:
        simple = build_lecture_tree("simple")
        res_simple = alpha_beta_search(simple, record_trace=True)
        self.assertEqual(res_simple.value, 3.0)
        self.assertEqual(res_simple.pruned_branches, 1)

        swapped = build_lecture_tree("swapped")
        res_swapped = alpha_beta_search(swapped, record_trace=True)
        self.assertEqual(res_swapped.value, 3.0)
        self.assertEqual(res_swapped.pruned_branches, 0)

        three = build_lecture_tree("three-branch")
        res_three = alpha_beta_search(three, record_trace=True)
        self.assertEqual(res_three.value, 7.0)
        self.assertEqual(res_three.pruned_branches, 2)

    def test_depth_limited_eval_and_move_ordering(self) -> None:
        game = HalvingGame(N=30)
        mm = minimax(game, max_depth=8, eval_fn=halving_heuristic_eval)
        ab = alpha_beta_search(game, max_depth=8, eval_fn=halving_heuristic_eval, order_moves=True)
        self.assertAlmostEqual(mm.value, ab.value)
        self.assertLessEqual(ab.nodes_visited, mm.nodes_visited)

        ordered = order_actions_by_eval(game, game.startState(), halving_heuristic_eval)
        self.assertEqual(set(ordered), {"-", "/"})

        chess_res = chess_material_mobility_evaluator(
            {"K": 1, "Q": 1}, {"K": 1}, legal_moves_white=20, legal_moves_black=10
        )
        self.assertGreater(chess_res["eval_score"], 9.0)

    def test_complexity_calculator(self) -> None:
        comp = analyze_search_complexity(35, 50)
        self.assertEqual(comp["plies_2d"], 100)
        self.assertEqual(comp["alpha_beta_best_order"]["effective_depth_same_budget"], 100.0)

    def test_cli_commands(self) -> None:
        cli = os.path.join(ROOT_DIR, "tools", "cli_tool.py")
        out = subprocess.check_output([sys.executable, cli, "bounds"], text=True)
        data = json.loads(out)
        self.assertTrue(all(data["inequalities_verified"].values()))

        out2 = subprocess.check_output(
            [sys.executable, cli, "solve", "--game", "coin-buckets", "--algorithm", "expectiminimax"],
            text=True,
        )
        data2 = json.loads(out2)
        self.assertEqual(data2["optimal_action"], "C")
        self.assertEqual(data2["value"], -2.0)


if __name__ == "__main__":
    unittest.main()
