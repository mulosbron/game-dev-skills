#!/usr/bin/env python3
"""Unified CLI Tool for the Stanford Game AI Skillset.

Subcommands:
  - solve       : Solve buckets, coin-buckets, or halving game
  - bounds      : Compute the 2x2 policy matrix & verify 3 Minimax inequalities
  - prune-trace : Print step-by-step Alpha-Beta pruning trace on lecture trees
  - complexity  : Compute Minimax vs Alpha-Beta node counts & depth doubling
"""

from __future__ import annotations

import argparse
import json
import os
import sys

# Allow direct execution via `python3 tools/cli_tool.py`
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.complexity_calculator import analyze_search_complexity
from tools.eval_framework import halving_heuristic_eval
from tools.game_engine import AGENT, OPPONENT, BucketsGame, CoinBucketsGame, HalvingGame, TreeGame
from tools.solvers import (
    alpha_beta_search,
    expectimax,
    expectiminimax,
    minimax,
    policy_evaluation,
    uniform_random_policy,
)


def build_lecture_tree(example: str) -> TreeGame:
    if example == "simple":
        # Lecture [01:04:09]: Max(Min(3, 5), Min(2, 10))
        return TreeGame(
            {
                "name": "ROOT_MAX",
                "player": AGENT,
                "children": {
                    "Left": {
                        "name": "MIN_LEFT",
                        "player": OPPONENT,
                        "children": {"3": 3, "5": 5},
                    },
                    "Right": {
                        "name": "MIN_RIGHT",
                        "player": OPPONENT,
                        "children": {"2": 2, "10": 10},
                    },
                },
            }
        )
    if example == "swapped":
        # Lecture [01:18:58]: Swapped order Max(Min(2, 10), Min(3, 5)) -> no pruning
        return TreeGame(
            {
                "name": "ROOT_MAX",
                "player": AGENT,
                "children": {
                    "Left": {
                        "name": "MIN_LEFT",
                        "player": OPPONENT,
                        "children": {"2": 2, "10": 10},
                    },
                    "Right": {
                        "name": "MIN_RIGHT",
                        "player": OPPONENT,
                        "children": {"3": 3, "5": 5},
                    },
                },
            }
        )
    # Lecture [01:16:23]: 3-branch tree Min(9,7)=7, Min(6, ...)->pruned, Min(8,3)=3 -> optimal 7
    return TreeGame(
        {
            "name": "ROOT_MAX",
            "player": AGENT,
            "children": {
                "Branch1": {
                    "name": "MIN_1",
                    "player": OPPONENT,
                    "children": {"9": 9, "7": 7},
                },
                "Branch2": {
                    "name": "MIN_2",
                    "player": OPPONENT,
                    "children": {"6": 6, "100": 100, "200": 200},
                },
                "Branch3": {
                    "name": "MIN_3",
                    "player": OPPONENT,
                    "children": {"8": 8, "3": 3},
                },
            },
        }
    )


def cmd_solve(args: argparse.Namespace) -> dict:
    if args.game == "buckets":
        game = BucketsGame()
        eval_fn = None
    elif args.game == "coin-buckets":
        game = CoinBucketsGame()
        eval_fn = None
    else:
        game = HalvingGame(N=args.n)
        eval_fn = halving_heuristic_eval

    if args.algorithm == "minimax":
        res = minimax(game, max_depth=args.max_depth, eval_fn=eval_fn)
    elif args.algorithm == "expectimax":
        res = expectimax(
            game,
            opponent_policy=uniform_random_policy,
            max_depth=args.max_depth,
            eval_fn=eval_fn,
        )
    elif args.algorithm == "expectiminimax":
        res = expectiminimax(game, max_depth=args.max_depth, eval_fn=eval_fn)
    else:
        res = alpha_beta_search(
            game,
            max_depth=args.max_depth,
            eval_fn=eval_fn,
            order_moves=args.order_moves,
        )

    return {
        "game": args.game,
        "algorithm": args.algorithm,
        "value": str(res.value) if res.value in (float("inf"), float("-inf")) else res.value,
        "optimal_action": res.action,
        "nodes_visited": res.nodes_visited,
        "pruned_branches": res.pruned_branches,
    }


def cmd_bounds(_args: argparse.Namespace) -> dict:
    game = BucketsGame()

    pi_max = lambda g, s: minimax(g, s).action
    pi_min = lambda g, s: minimax(g, s).action
    pi_exptmax_7 = lambda g, s: expectimax(g, uniform_random_policy, s).action
    pi_7 = uniform_random_policy

    v_max_min = policy_evaluation(game, pi_max, pi_min).value
    v_expt_min = policy_evaluation(game, pi_exptmax_7, pi_min).value
    v_max_7 = policy_evaluation(game, pi_max, pi_7).value
    v_expt_7 = policy_evaluation(game, pi_exptmax_7, pi_7).value

    return {
        "matrix": {
            "V(pi_max, pi_min)": v_max_min,
            "V(pi_exptmax_7, pi_min)": v_expt_min,
            "V(pi_max, pi_7)": v_max_7,
            "V(pi_exptmax_7, pi_7)": v_expt_7,
        },
        "inequalities_verified": {
            "1_upper_bound_vs_minimizer (V(max,min) >= V(expt,min))": v_max_min >= v_expt_min,
            "2_lower_bound_guarantee (V(max,min) <= V(max,7))": v_max_min <= v_max_7,
            "3_exploitation_gain (V(max,7) <= V(expt,7))": v_max_7 <= v_expt_7,
        },
    }


def cmd_prune_trace(args: argparse.Namespace) -> dict:
    tree = build_lecture_tree(args.example)
    res = alpha_beta_search(tree, record_trace=True)
    return {
        "example": args.example,
        "optimal_value": res.value,
        "optimal_action": res.action,
        "nodes_visited": res.nodes_visited,
        "pruned_branches": res.pruned_branches,
        "trace": res.trace,
    }


def cmd_complexity(args: argparse.Namespace) -> dict:
    return analyze_search_complexity(args.branching, args.depth)


def main() -> None:
    parser = argparse.ArgumentParser(description="Stanford Game AI Skillset CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_solve = sub.add_parser("solve", help="Solve a lecture game")
    p_solve.add_argument("--game", choices=["buckets", "coin-buckets", "halving"], required=True)
    p_solve.add_argument(
        "--algorithm",
        choices=["minimax", "expectimax", "expectiminimax", "alpha-beta"],
        required=True,
    )
    p_solve.add_argument("--n", type=int, default=15)
    p_solve.add_argument("--max-depth", type=int, default=None)
    p_solve.add_argument("--order-moves", action="store_true")

    sub.add_parser("bounds", help="Verify 2x2 policy matrix & 3 Minimax inequalities")

    p_trace = sub.add_parser("prune-trace", help="Trace Alpha-Beta pruning on lecture trees")
    p_trace.add_argument(
        "--example", choices=["simple", "swapped", "three-branch"], default="three-branch"
    )

    p_comp = sub.add_parser("complexity", help="Analyze Minimax vs Alpha-Beta complexity")
    p_comp.add_argument("--branching", type=float, required=True)
    p_comp.add_argument("--depth", type=float, required=True)

    args = parser.parse_args()
    handlers = {
        "solve": cmd_solve,
        "bounds": cmd_bounds,
        "prune-trace": cmd_prune_trace,
        "complexity": cmd_complexity,
    }
    output = handlers[args.command](args)
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
