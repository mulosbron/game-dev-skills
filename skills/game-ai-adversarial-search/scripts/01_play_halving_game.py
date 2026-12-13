#!/usr/bin/env python3
"""Script 01: Interactive Halving Game (Lecture [11:35 - 21:24] & [34:10 - 38:11]).

Play Human vs Human, Human vs Minimax, or watch Minimax vs Minimax on N=15 (or custom N).
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.game_engine import AGENT, OPPONENT, HalvingGame
from tools.solvers import minimax


def human_policy(game: HalvingGame, state: tuple[int, int]) -> str:
    player, number = state
    valid = game.actions(state)
    while True:
        action = input(
            f"[Player {player:+d}] Current number = {number}. Choose action {valid}: "
        ).strip()
        if action in valid:
            return action
        print(f"Invalid action '{action}'. Please enter one of {valid}.")


def minimax_policy(game: HalvingGame, state: tuple[int, int]) -> str:
    res = minimax(game, state)
    print(
        f"[Minimax Player {game.player(state):+d}] state={state} -> action='{res.action}' "
        f"(guaranteed value={res.value}, nodes={res.nodes_visited})"
    )
    assert res.action is not None
    return str(res.action)


def play_game(n: int, agent_mode: str, opponent_mode: str) -> float:
    game = HalvingGame(N=n)
    policies = {
        AGENT: human_policy if agent_mode == "human" else minimax_policy,
        OPPONENT: human_policy if opponent_mode == "human" else minimax_policy,
    }

    state = game.startState()
    print(f"=== Halving Game (N={n}) | Agent(+1)={agent_mode}, Opponent(-1)={opponent_mode} ===")
    while not game.isEnd(state):
        print(f"State: player={state[0]:+d}, number={state[1]}")
        player = game.player(state)
        action = policies[player](game, state)
        state = game.succ(state, action)

    util = game.utility(state)
    winner = "Agent (+1)" if util > 0 else "Opponent (-1)"
    print(f"Terminal state: {state} -> Utility = {util} ({winner} wins!)")
    return util


def main() -> None:
    parser = argparse.ArgumentParser(description="Play the Stanford Halving Game")
    parser.add_argument("--n", type=int, default=15, help="Starting number N (default: 15)")
    parser.add_argument("--agent", choices=["human", "minimax"], default="human")
    parser.add_argument("--opponent", choices=["human", "minimax"], default="minimax")
    args = parser.parse_args()
    play_game(args.n, args.agent, args.opponent)


if __name__ == "__main__":
    main()
