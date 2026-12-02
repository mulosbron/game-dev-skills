"""Adversarial Search Solvers: Policy Evaluation, Expectimax, Minimax, Expectiminimax, Alpha-Beta Pruning.

Every recurrence matches the Stanford CS221 Games lecture verbatim, with optional
depth-limited Eval(s) cutoffs, move ordering, node visit counters, and pruning traces.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from .game_engine import AGENT, CHANCE, OPPONENT, Game

# Policy types:
# Stochastic policy: (game, state) -> list[(action, prob)]
# Deterministic policy: (game, state) -> action
StochasticPolicy = Callable[[Game, Any], List[Tuple[Any, float]]]
DeterministicPolicy = Callable[[Game, Any], Any]
EvalFn = Callable[[Game, Any], float]


def as_stochastic(policy: Callable[..., Any]) -> StochasticPolicy:
    """Wrap a deterministic or stochastic policy into a uniform stochastic interface."""

    def wrapped(game: Game, state: Any) -> List[Tuple[Any, float]]:
        result = policy(game, state)
        if isinstance(result, list) and result and isinstance(result[0], tuple):
            return result
        return [(result, 1.0)]

    return wrapped


def uniform_random_policy(game: Game, state: Any) -> List[Tuple[Any, float]]:
    """Stochastic policy pi_7: uniform distribution over all legal actions."""
    acts = game.actions(state)
    p = 1.0 / len(acts)
    return [(a, p) for a in acts]


@dataclass
class SearchResult:
    value: float
    action: Optional[Any]
    nodes_visited: int = 0
    pruned_branches: int = 0
    trace: List[str] = field(default_factory=list)


def policy_evaluation(
    game: Game,
    agent_policy: Callable[..., Any],
    opponent_policy: Callable[..., Any],
    state: Optional[Any] = None,
) -> SearchResult:
    """Evaluate V_eval(s) given fixed agent and opponent policies (deterministic or stochastic)."""
    s0 = game.startState() if state is None else state
    pi_agent = as_stochastic(agent_policy)
    pi_opp = as_stochastic(opponent_policy)
    visited = 0

    def recurse(s: Any) -> float:
        nonlocal visited
        visited += 1
        if game.isEnd(s):
            return game.utility(s)
        p = game.player(s)
        if p == AGENT:
            dist = pi_agent(game, s)
        elif p == OPPONENT:
            dist = pi_opp(game, s)
        elif p == CHANCE:
            dist = game.chanceDistribution(s)
        else:
            raise ValueError(f"Unknown player id: {p}")
        return sum(prob * recurse(game.succ(s, act)) for act, prob in dist)

    val = recurse(s0)
    return SearchResult(value=val, action=None, nodes_visited=visited)


def expectimax(
    game: Game,
    opponent_policy: Callable[..., Any] = uniform_random_policy,
    state: Optional[Any] = None,
    max_depth: Optional[int] = None,
    eval_fn: Optional[EvalFn] = None,
) -> SearchResult:
    """Compute V_exptmax(s) and optimal agent action assuming opponent follows `opponent_policy`."""
    s0 = game.startState() if state is None else state
    pi_opp = as_stochastic(opponent_policy)
    visited = 0

    def recurse(s: Any, depth: Optional[int]) -> Tuple[float, Optional[Any]]:
        nonlocal visited
        visited += 1
        if game.isEnd(s):
            return (game.utility(s), None)
        if depth is not None and depth == 0:
            if eval_fn is None:
                raise ValueError("eval_fn must be provided when max_depth is used")
            return (eval_fn(game, s), None)

        next_depth = None if depth is None else depth - 1
        p = game.player(s)
        if p == AGENT:
            best_val = float("-inf")
            best_act = None
            for a in game.actions(s):
                v, _ = recurse(game.succ(s, a), next_depth)
                if best_act is None or v > best_val:
                    best_val = v
                    best_act = a
            return (best_val, best_act)
        if p == OPPONENT:
            dist = pi_opp(game, s)
            val = sum(prob * recurse(game.succ(s, a), next_depth)[0] for a, prob in dist)
            return (val, None)
        if p == CHANCE:
            dist = game.chanceDistribution(s)
            val = sum(prob * recurse(game.succ(s, a), next_depth)[0] for a, prob in dist)
            return (val, None)
        raise ValueError(f"Unknown player id: {p}")

    val, act = recurse(s0, max_depth)
    return SearchResult(value=val, action=act, nodes_visited=visited)


def minimax(
    game: Game,
    state: Optional[Any] = None,
    max_depth: Optional[int] = None,
    eval_fn: Optional[EvalFn] = None,
) -> SearchResult:
    """Compute V_minimax(s) and optimal action (pi_max for AGENT, pi_min for OPPONENT)."""
    s0 = game.startState() if state is None else state
    visited = 0

    def recurse(s: Any, depth: Optional[int]) -> Tuple[float, Optional[Any]]:
        nonlocal visited
        visited += 1
        if game.isEnd(s):
            return (game.utility(s), None)
        if depth is not None and depth == 0:
            if eval_fn is None:
                raise ValueError("eval_fn must be provided when max_depth is used")
            return (eval_fn(game, s), None)

        next_depth = None if depth is None else depth - 1
        p = game.player(s)
        choices = [(recurse(game.succ(s, a), next_depth)[0], a) for a in game.actions(s)]
        if p == AGENT:
            return max(choices, key=lambda x: x[0])
        if p == OPPONENT:
            return min(choices, key=lambda x: x[0])
        raise ValueError("minimax() encountered CHANCE node; use expectiminimax() instead.")

    val, act = recurse(s0, max_depth)
    return SearchResult(value=val, action=act, nodes_visited=visited)


def expectiminimax(
    game: Game,
    state: Optional[Any] = None,
    max_depth: Optional[int] = None,
    eval_fn: Optional[EvalFn] = None,
) -> SearchResult:
    """Compute V_exptminimax(s) for games with AGENT (+1), OPPONENT (-1), and CHANCE (0) nodes."""
    s0 = game.startState() if state is None else state
    visited = 0

    def recurse(s: Any, depth: Optional[int]) -> Tuple[float, Optional[Any]]:
        nonlocal visited
        visited += 1
        if game.isEnd(s):
            return (game.utility(s), None)
        if depth is not None and depth == 0:
            if eval_fn is None:
                raise ValueError("eval_fn must be provided when max_depth is used")
            return (eval_fn(game, s), None)

        next_depth = None if depth is None else depth - 1
        p = game.player(s)
        if p == AGENT:
            choices = [(recurse(game.succ(s, a), next_depth)[0], a) for a in game.actions(s)]
            return max(choices, key=lambda x: x[0])
        if p == OPPONENT:
            choices = [(recurse(game.succ(s, a), next_depth)[0], a) for a in game.actions(s)]
            return min(choices, key=lambda x: x[0])
        if p == CHANCE:
            dist = game.chanceDistribution(s)
            val = sum(prob * recurse(game.succ(s, a), next_depth)[0] for a, prob in dist)
            return (val, None)
        raise ValueError(f"Unknown player id: {p}")

    val, act = recurse(s0, max_depth)
    return SearchResult(value=val, action=act, nodes_visited=visited)


def alpha_beta_search(
    game: Game,
    state: Optional[Any] = None,
    max_depth: Optional[int] = None,
    eval_fn: Optional[EvalFn] = None,
    order_moves: bool = False,
    record_trace: bool = False,
) -> SearchResult:
    """Exact Minimax with Alpha-Beta Pruning, optional depth cutoff, and Eval(s) move ordering.

    Maintains:
      - alpha: lower bound on Max ancestors
      - beta:  upper bound on Min ancestors
    Prunes whenever alpha >= beta (no non-trivial interval overlap).
    """
    s0 = game.startState() if state is None else state
    visited = 0
    pruned = 0
    trace: List[str] = []

    def label(s: Any) -> str:
        if hasattr(game, "node_label"):
            return str(getattr(game, "node_label")(s))
        return repr(s)

    def recurse(
        s: Any, alpha: float, beta: float, depth: Optional[int], indent: int
    ) -> Tuple[float, Optional[Any]]:
        nonlocal visited, pruned
        visited += 1
        pad = "  " * indent

        if game.isEnd(s):
            u = game.utility(s)
            if record_trace:
                trace.append(f"{pad}LEAF {label(s)} -> utility={u}")
            return (u, None)

        if depth is not None and depth == 0:
            if eval_fn is None:
                raise ValueError("eval_fn must be provided when max_depth is used")
            ev = eval_fn(game, s)
            if record_trace:
                trace.append(f"{pad}CUTOFF {label(s)} -> eval={ev:.3f}")
            return (ev, None)

        next_depth = None if depth is None else depth - 1
        p = game.player(s)
        acts = list(game.actions(s))

        if order_moves and eval_fn is not None and len(acts) > 1:
            # Max nodes: decreasing Eval(succ); Min nodes: increasing Eval(succ)
            reverse = p == AGENT
            acts.sort(key=lambda a: eval_fn(game, game.succ(s, a)), reverse=reverse)

        if p == AGENT:
            best_val = float("-inf")
            best_act = acts[0]
            if record_trace:
                trace.append(f"{pad}MAX {label(s)} [alpha={alpha}, beta={beta}]")
            for idx, a in enumerate(acts):
                v, _ = recurse(game.succ(s, a), alpha, beta, next_depth, indent + 1)
                if v > best_val:
                    best_val = v
                    best_act = a
                if best_val > alpha:
                    alpha = best_val
                if alpha >= beta:
                    remaining = acts[idx + 1 :]
                    if remaining:
                        pruned += len(remaining)
                        if record_trace:
                            trace.append(
                                f"{pad}  PRUNE at MAX {label(s)} (alpha={alpha} >= beta={beta}) -> skipped {remaining}"
                            )
                    break
            return (best_val, best_act)

        if p == OPPONENT:
            best_val = float("inf")
            best_act = acts[0]
            if record_trace:
                trace.append(f"{pad}MIN {label(s)} [alpha={alpha}, beta={beta}]")
            for idx, a in enumerate(acts):
                v, _ = recurse(game.succ(s, a), alpha, beta, next_depth, indent + 1)
                if v < best_val:
                    best_val = v
                    best_act = a
                if best_val < beta:
                    beta = best_val
                if alpha >= beta:
                    remaining = acts[idx + 1 :]
                    if remaining:
                        pruned += len(remaining)
                        if record_trace:
                            trace.append(
                                f"{pad}  PRUNE at MIN {label(s)} (alpha={alpha} >= beta={beta}) -> skipped {remaining}"
                            )
                    break
            return (best_val, best_act)

        raise ValueError("alpha_beta_search() only supports AGENT (+1) and OPPONENT (-1) nodes.")

    val, act = recurse(s0, float("-inf"), float("inf"), max_depth, 0)
    return SearchResult(
        value=val,
        action=act,
        nodes_visited=visited,
        pruned_branches=pruned,
        trace=trace,
    )
