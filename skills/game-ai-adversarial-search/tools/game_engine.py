"""Core Game Formalization Engine (Two-Player Zero-Sum & Chance Games).

Implements the 6-component formalization from the Stanford Games lecture:
- startState()
- player(state)      -> +1 (AGENT), -1 (OPPONENT), 0 (CHANCE)
- actions(state)
- succ(state, action)
- isEnd(state)
- utility(state)     -> defined only when isEnd(state) is True
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Sequence, Tuple

AGENT = 1
OPPONENT = -1
CHANCE = 0


class Game(ABC):
    """Abstract base class for turn-taking, fully observable, zero-sum games."""

    @abstractmethod
    def startState(self) -> Any:
        """Return initial state s_start (must encode whose turn it is)."""

    @abstractmethod
    def player(self, state: Any) -> int:
        """Return who controls `state`: +1 (AGENT), -1 (OPPONENT), or 0 (CHANCE)."""

    @abstractmethod
    def actions(self, state: Any) -> List[Any]:
        """Return legal actions available in `state`."""

    @abstractmethod
    def succ(self, state: Any, action: Any) -> Any:
        """Return resulting state after taking `action` in `state`."""

    @abstractmethod
    def isEnd(self, state: Any) -> bool:
        """Return True iff `state` is a terminal (leaf) state."""

    @abstractmethod
    def utility(self, state: Any) -> float:
        """Return Agent (+1) utility at terminal `state`. Opponent utility is -utility."""

    def chanceDistribution(self, state: Any) -> List[Tuple[Any, float]]:
        """Return [(action, probability), ...] when player(state) == CHANCE (0)."""
        raise NotImplementedError("This game does not contain CHANCE nodes.")


class BucketsGame(Game):
    """Lecture running example: 3 buckets A=[-50, 50], B=[1, 3], C=[-5, 15].

    Agent (+1) chooses a bucket; Opponent (-1) chooses a number from that bucket.
    """

    DEFAULT_BUCKETS: Dict[str, List[float]] = {
        "A": [-50, 50],
        "B": [1, 3],
        "C": [-5, 15],
    }

    def __init__(self, buckets: Optional[Dict[str, Sequence[float]]] = None) -> None:
        raw = buckets if buckets is not None else self.DEFAULT_BUCKETS
        self.buckets: Dict[str, List[float]] = {k: list(v) for k, v in raw.items()}

    def startState(self) -> Tuple[int, Optional[str], Optional[float]]:
        return (AGENT, None, None)

    def player(self, state: Tuple[int, Optional[str], Optional[float]]) -> int:
        return state[0]

    def actions(self, state: Tuple[int, Optional[str], Optional[float]]) -> List[Any]:
        turn, bucket, value = state
        if value is not None:
            return []
        if turn == AGENT:
            return list(self.buckets.keys())
        assert bucket is not None
        return list(self.buckets[bucket])

    def succ(
        self, state: Tuple[int, Optional[str], Optional[float]], action: Any
    ) -> Tuple[int, Optional[str], Optional[float]]:
        turn, bucket, _ = state
        if turn == AGENT:
            if action not in self.buckets:
                raise ValueError(f"Unknown bucket: {action}")
            return (OPPONENT, action, None)
        assert bucket is not None
        if action not in self.buckets[bucket]:
            raise ValueError(f"Value {action} not in bucket {bucket}")
        return (AGENT, bucket, float(action))

    def isEnd(self, state: Tuple[int, Optional[str], Optional[float]]) -> bool:
        return state[2] is not None

    def utility(self, state: Tuple[int, Optional[str], Optional[float]]) -> float:
        assert self.isEnd(state), "utility() called on non-terminal state"
        assert state[2] is not None
        return float(state[2])


class CoinBucketsGame(Game):
    """Expectiminimax lecture example: Buckets + Coin-flip wraparound shift.

    1. Agent (+1) chooses bin A, B, or C.
    2. Chance / Coin (0) flips a fair coin:
       - 'tails' (0.5): stay in chosen bin.
       - 'heads' (0.5): shift one bin to the left with wraparound (A->C, B->A, C->B).
    3. Opponent (-1) chooses a number from the resulting bin.
    """

    def __init__(self, buckets: Optional[Dict[str, Sequence[float]]] = None) -> None:
        raw = buckets if buckets is not None else BucketsGame.DEFAULT_BUCKETS
        self.bucket_order: List[str] = list(raw.keys())
        self.buckets: Dict[str, List[float]] = {k: list(v) for k, v in raw.items()}

    def startState(self) -> Tuple[int, Optional[str], Optional[float]]:
        return (AGENT, None, None)

    def player(self, state: Tuple[int, Optional[str], Optional[float]]) -> int:
        return state[0]

    def actions(self, state: Tuple[int, Optional[str], Optional[float]]) -> List[Any]:
        turn, bucket, value = state
        if value is not None:
            return []
        if turn == AGENT:
            return list(self.bucket_order)
        if turn == CHANCE:
            return ["tails", "heads"]
        assert bucket is not None
        return list(self.buckets[bucket])

    def chanceDistribution(
        self, state: Tuple[int, Optional[str], Optional[float]]
    ) -> List[Tuple[str, float]]:
        assert state[0] == CHANCE, "chanceDistribution() called on non-chance state"
        return [("tails", 0.5), ("heads", 0.5)]

    def succ(
        self, state: Tuple[int, Optional[str], Optional[float]], action: Any
    ) -> Tuple[int, Optional[str], Optional[float]]:
        turn, bucket, _ = state
        if turn == AGENT:
            return (CHANCE, action, None)
        if turn == CHANCE:
            assert bucket is not None
            idx = self.bucket_order.index(bucket)
            if action == "tails":
                final_bucket = bucket
            elif action == "heads":
                final_bucket = self.bucket_order[(idx - 1) % len(self.bucket_order)]
            else:
                raise ValueError(f"Unknown coin outcome: {action}")
            return (OPPONENT, final_bucket, None)
        assert bucket is not None
        return (AGENT, bucket, float(action))

    def isEnd(self, state: Tuple[int, Optional[str], Optional[float]]) -> bool:
        return state[2] is not None

    def utility(self, state: Tuple[int, Optional[str], Optional[float]]) -> float:
        assert self.isEnd(state), "utility() called on non-terminal state"
        assert state[2] is not None
        return float(state[2])


class HalvingGame(Game):
    """Lecture live-coding game: Halving Game starting from integer N.

    Players take turns either decrementing n by 1 ('-') or dividing by 2 ('/').
    The player who is left with 0 wins: utility = player * +inf.
    """

    def __init__(self, N: int = 15) -> None:
        if N < 0:
            raise ValueError("N must be non-negative")
        self.N = int(N)

    def startState(self) -> Tuple[int, int]:
        return (AGENT, self.N)

    def player(self, state: Tuple[int, int]) -> int:
        return state[0]

    def actions(self, state: Tuple[int, int]) -> List[str]:
        _, number = state
        if number == 0:
            return []
        return ["-", "/"]

    def succ(self, state: Tuple[int, int], action: str) -> Tuple[int, int]:
        turn, number = state
        if action == "-":
            return (-turn, number - 1)
        if action == "/":
            return (-turn, number // 2)
        raise ValueError(f"Invalid HalvingGame action: {action}")

    def isEnd(self, state: Tuple[int, int]) -> bool:
        _, number = state
        return number == 0

    def utility(self, state: Tuple[int, int]) -> float:
        turn, number = state
        assert number == 0, "utility() requires number == 0"
        return turn * float("inf")


class TreeGame(Game):
    """Generic explicit tree game for Alpha-Beta tracing and unit tests.

    Nodes are nested dicts or numeric leaves:
      - Leaf: float or int (terminal utility)
      - Internal node: {"name": str, "player": +1|-1|0, "children": {action: child_node, ...}, "probs": {action: p}}
    """

    def __init__(self, root: Dict[str, Any]) -> None:
        self.root = root
        self._nodes: Dict[Tuple[Any, ...], Any] = {}
        self._index((), root)

    def _index(self, path: Tuple[Any, ...], node: Any) -> None:
        self._nodes[path] = node
        if isinstance(node, dict):
            for action, child in node["children"].items():
                self._index(path + (action,), child)

    def node_label(self, state: Tuple[Any, ...]) -> str:
        node = self._nodes[state]
        if isinstance(node, dict):
            return str(node.get("name", "->".join(map(str, state)) or "ROOT"))
        return f"LEAF({node})"

    def startState(self) -> Tuple[Any, ...]:
        return ()

    def player(self, state: Tuple[Any, ...]) -> int:
        node = self._nodes[state]
        if isinstance(node, dict):
            return int(node["player"])
        return AGENT

    def actions(self, state: Tuple[Any, ...]) -> List[Any]:
        node = self._nodes[state]
        if isinstance(node, dict):
            return list(node["children"].keys())
        return []

    def chanceDistribution(self, state: Tuple[Any, ...]) -> List[Tuple[Any, float]]:
        node = self._nodes[state]
        probs = node.get("probs")
        if probs is None:
            acts = list(node["children"].keys())
            p = 1.0 / len(acts)
            return [(a, p) for a in acts]
        return [(a, float(probs[a])) for a in node["children"].keys()]

    def succ(self, state: Tuple[Any, ...], action: Any) -> Tuple[Any, ...]:
        return state + (action,)

    def isEnd(self, state: Tuple[Any, ...]) -> bool:
        return not isinstance(self._nodes[state], dict)

    def utility(self, state: Tuple[Any, ...]) -> float:
        assert self.isEnd(state), "utility() called on non-terminal state"
        return float(self._nodes[state])
