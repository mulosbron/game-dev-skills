"""Feature-Based Evaluation Function Framework & Move Ordering Helpers.

Implements Eval(s) = w · phi(s) as taught in the Stanford CS221 Games lecture:
- Linear feature combination using domain knowledge
- Chess material + mobility + safety + center control template
- Halving Game heuristic evaluator for depth-limited demos
- Move ordering (decreasing Eval for Max nodes, increasing Eval for Min nodes)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Mapping

from .game_engine import AGENT, Game

FeatureExtractor = Callable[[Game, Any], Dict[str, float]]


@dataclass
class LinearFeatureEvaluator:
    """Computes Eval(s) = sum_i w_i * phi_i(s)."""

    weights: Dict[str, float]
    feature_extractor: FeatureExtractor

    def __call__(self, game: Game, state: Any) -> float:
        features = self.feature_extractor(game, state)
        return sum(self.weights.get(k, 0.0) * v for k, v in features.items())

    def explain(self, game: Game, state: Any) -> Dict[str, Any]:
        features = self.feature_extractor(game, state)
        contributions = {
            k: self.weights.get(k, 0.0) * v for k, v in features.items()
        }
        return {
            "total_eval": sum(contributions.values()),
            "features": features,
            "contributions": contributions,
        }


def chess_material_mobility_evaluator(
    piece_counts_white: Mapping[str, int],
    piece_counts_black: Mapping[str, int],
    legal_moves_white: int,
    legal_moves_black: int,
    center_control_diff: float = 0.0,
    king_safety_diff: float = 0.0,
) -> Dict[str, Any]:
    """Reference Chess Eval(s) from lecture: piece differences, mobility, king safety, center control."""
    weights = {
        "king_diff": 200.0,
        "queen_diff": 9.0,
        "rook_diff": 5.0,
        "bishop_diff": 3.0,
        "knight_diff": 3.0,
        "pawn_diff": 1.0,
        "mobility_diff": 0.1,
        "center_control_diff": 0.5,
        "king_safety_diff": 1.5,
    }
    features = {
        "king_diff": float(piece_counts_white.get("K", 0) - piece_counts_black.get("K", 0)),
        "queen_diff": float(piece_counts_white.get("Q", 0) - piece_counts_black.get("Q", 0)),
        "rook_diff": float(piece_counts_white.get("R", 0) - piece_counts_black.get("R", 0)),
        "bishop_diff": float(piece_counts_white.get("B", 0) - piece_counts_black.get("B", 0)),
        "knight_diff": float(piece_counts_white.get("N", 0) - piece_counts_black.get("N", 0)),
        "pawn_diff": float(piece_counts_white.get("P", 0) - piece_counts_black.get("P", 0)),
        "mobility_diff": float(legal_moves_white - legal_moves_black),
        "center_control_diff": float(center_control_diff),
        "king_safety_diff": float(king_safety_diff),
    }
    contributions = {k: weights[k] * features[k] for k in weights}
    return {
        "eval_score": sum(contributions.values()),
        "weights": weights,
        "features": features,
        "contributions": contributions,
    }


def halving_heuristic_eval(game: Game, state: Any) -> float:
    """Domain heuristic for HalvingGame used in depth-limited search & move ordering.

    In HalvingGame, being handed 0 wins immediately. Being handed an even positive
    number is generally advantageous (especially small even numbers like 2), while
    being handed 1 forces losing on the next ply (since both '-' and '/' give 0 to opponent).
    """
    turn, number = state
    if number == 0:
        return turn * 1000.0
    if number == 1:
        # Whoever must move from 1 hands 0 to opponent and loses
        return -turn * 500.0
    # Parity & proximity heuristic
    parity_bonus = 10.0 if (number % 2 == 0) else -10.0
    proximity_scale = 1.0 / (1.0 + 0.05 * number)
    return turn * parity_bonus * proximity_scale


def order_actions_by_eval(
    game: Game, state: Any, eval_fn: Callable[[Game, Any], float]
) -> List[Any]:
    """Order actions using lecture rule: decreasing Eval(succ) for Max, increasing for Min."""
    actions = list(game.actions(state))
    reverse = game.player(state) == AGENT
    return sorted(actions, key=lambda a: eval_fn(game, game.succ(state, a)), reverse=reverse)
