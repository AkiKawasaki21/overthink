"""The fast solver (solver/), as seen from Python.

A strategy is one flat array: every decision owns a block of [move][hand] numbers, in the order
the solver visits the game. `nodes` says where each block starts. Counting positions and scoring
a strategy always work. Training and thinking first ask whether the game is locked, here and
once more inside the C++.
"""

import ctypes
from collections.abc import Sequence
from functools import cache
from pathlib import Path
from typing import NamedTuple

import numpy as np

from overthink.build import build
from overthink.locks import ROOT, LockedGameError, require_open

KINDS = ("simple", "resolving", "max_margin", "resolving_with_prior")  # as numbered in think.hpp
TIMINGS = ("once", "every_move")
DONE, LOCKED = 0, 1  # what the C++ answers
NODE_FIELDS = ("kind", "player", "parent", "actions", "first_hands", "second_hands", "offset")

_handle = ctypes.c_void_p
_int, _long, _double = ctypes.c_int, ctypes.c_long, ctypes.c_double
_doubles = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
_ints = np.ctypeslib.ndpointer(np.int32, flags="C_CONTIGUOUS")
_longs = np.ctypeslib.ndpointer(np.int64, flags="C_CONTIGUOUS")
_maybe_doubles = ctypes.c_void_p
SIGNATURES = {
    "version": (ctypes.c_char_p, ()),
    "open": (_handle, (ctypes.c_char_p, _int, ctypes.c_char_p)),
    "close": (None, (_handle,)),
    "refuses": (_int, (_handle,)),
    "strategy_size": (_long, (_handle,)),
    "node_count": (_long, (_handle,)),
    "positions": (_double, (_handle,)),
    "nodes": (None, (_handle, _longs)),
    "score": (None, (_handle, _doubles, _doubles)),
    "train_full": (_int, (_handle, _maybe_doubles, _ints, _int, _doubles)),
    "train_sampled": (
        _int,
        (_handle, ctypes.c_ulong, _int, _int, _doubles, _int, _doubles, _doubles),
    ),
    "train_network": (
        _int,
        (_handle, ctypes.c_ulong, _int, _int, _int, _int, _double, _int)
        + (_doubles, _int, _doubles, _doubles, _doubles),
    ),
    "think": (
        _int,
        (_handle, _doubles, _int, _int, _ints, _int, _double, _doubles, _doubles, _doubles),
    ),
    "one_step": (
        _int,
        (_handle, _doubles, _double, _double, _ints, _int, _doubles, _doubles, _doubles),
    ),
}


class SampledRecipe(NamedTuple):
    """How external sampling is run. Chosen on 3-rank Leduc, see results/recipes.md."""

    cut_at_zero: bool = False
    later_counts_more: bool = False


class NetworkRecipe(NamedTuple):
    """How small networks are trained. Chosen on 3-rank Leduc, see results/recipes.md."""

    hidden: int = 64
    hands_per_round: int = 256
    batches: int = 16
    batch_size: int = 256
    learning_rate: float = 1e-3
    memory: int = 200_000


class OneStepSettings(NamedTuple):
    """The one-step update's two settings. Chosen on 3-rank Leduc, see results/recipes.md."""

    step_size: float = 0.5  # in shares of the largest payoff
    pull_to_even: float = 0.0


SAMPLED, NETWORK, ONE_STEP = SampledRecipe(), NetworkRecipe(), OneStepSettings()


class Thoughts(NamedTuple):
    """A bot after thinking, for each budget."""

    losses: np.ndarray  # [budget]
    positions_per_hand: np.ndarray  # [budget]
    strategies: np.ndarray  # [budget, number]


class Trained(NamedTuple):
    """Bots after sampled or network training, one per level."""

    strategies: np.ndarray  # [level, number]
    positions: np.ndarray  # really visited, a little over the level
    arithmetic: np.ndarray  # multiplications and additions, for networks


@cache
def _library() -> ctypes.CDLL:
    library = ctypes.CDLL(str(build()))
    for name, (result, arguments) in SIGNATURES.items():
        function = getattr(library, f"overthink_{name}")
        function.restype, function.argtypes = result, list(arguments)
    return library


def _call(name: str, *arguments):
    return getattr(_library(), f"overthink_{name}")(*arguments)


def built_version() -> str:
    """The name of the solver that is really loaded."""
    return _call("version").decode()


class FastGame:
    """One game in the fast solver."""

    def __init__(self, family: str, size: int, repository: Path = ROOT) -> None:
        self.family, self.size = family, size
        self._solver = _call("open", family.encode(), size, str(repository).encode())
        if not self._solver:
            raise ValueError(f"the fast solver does not know {family} with size {size}")
        self.strategy_size: int = _call("strategy_size", self._solver)
        self.positions: float = _call("positions", self._solver)
        nodes = np.zeros((_call("node_count", self._solver), len(NODE_FIELDS)), dtype=np.int64)
        _call("nodes", self._solver, nodes)
        self.nodes = nodes

    def __del__(self) -> None:
        if getattr(self, "_solver", None):
            _call("close", self._solver)

    @property
    def refuses(self) -> bool:
        """Whether the C++ would refuse to train or think on this game now."""
        return bool(_call("refuses", self._solver))

    def _work(self, name: str, *arguments) -> None:
        """Call something that trains or thinks, unless the game is locked."""
        require_open(self.family, self.size)
        code = _call(name, self._solver, *arguments)
        if code == LOCKED:
            raise LockedGameError(f"the fast solver refuses {self.family} {self.size}: locked")
        if code != DONE:
            raise RuntimeError(f"the fast solver failed in {name}")

    def _checked(self, strategy: np.ndarray) -> np.ndarray:
        flat = np.ascontiguousarray(strategy, dtype=np.float64)
        if flat.shape != (self.strategy_size,):
            raise ValueError(f"a strategy has {self.strategy_size} numbers, not {flat.shape}")
        return flat

    def random_play(self) -> np.ndarray:
        """Every legal move equally likely."""
        return np.concatenate(
            [
                np.full(actions * (first, second)[player], 1.0 / actions)
                for _kind, player, _parent, actions, first, second, _offset in self.nodes
                if player >= 0
            ]
        )

    def loss(self, strategy: np.ndarray) -> float:
        """Loss per hand to a perfect opponent, averaged over both seats."""
        wins = np.zeros(2)
        _call("score", self._solver, self._checked(strategy), wins)
        return float(wins.mean())

    def train(self, levels: Sequence[int], first_regrets: np.ndarray | None = None) -> np.ndarray:
        """Full passes of CFR+, one strategy per rising level. Starts from even play, or from
        the given regrets."""
        out = np.zeros((len(levels), self.strategy_size))
        first = None if first_regrets is None else self._checked(first_regrets)
        pointer = None if first is None else first.ctypes.data
        self._work("train_full", pointer, _rising(levels), len(levels), out)
        return out

    def train_sampled(
        self, seed: int, levels: Sequence[float], recipe: SampledRecipe = SAMPLED
    ) -> Trained:
        """External sampling. Levels are positions visited."""
        out, visited = np.zeros((len(levels), self.strategy_size)), np.zeros(len(levels))
        wanted = np.array(levels, dtype=np.float64)
        self._work("train_sampled", seed, *recipe, wanted, len(levels), out, visited)
        return Trained(out, visited, np.zeros(len(levels)))

    def train_network(
        self, seed: int, levels: Sequence[float], recipe: NetworkRecipe = NETWORK
    ) -> Trained:
        """Small neural networks. Levels are positions visited."""
        out, visited = np.zeros((len(levels), self.strategy_size)), np.zeros(len(levels))
        wanted, arithmetic = np.array(levels, dtype=np.float64), np.zeros(len(levels))
        self._work("train_network", seed, *recipe, wanted, len(levels), out, visited, arithmetic)
        return Trained(out, visited, arithmetic)

    def think(
        self,
        strategy: np.ndarray,
        kind: str,
        timing: str,
        budgets: Sequence[int],
        nudge: float = 0.0,
    ) -> Thoughts:
        """The bot after thinking, for rising budgets in steps per plan. `nudge` breaks exact
        ties and is only for comparing two solvers, see think.hpp."""
        found = self._room(len(budgets))
        which = (KINDS.index(kind), TIMINGS.index(timing))
        self._work(
            "think", self._checked(strategy), *which, _rising(budgets), len(budgets), nudge, *found
        )
        return found

    def one_step(
        self,
        strategy: np.ndarray,
        budgets: Sequence[int],
        settings: OneStepSettings = ONE_STEP,
    ) -> Thoughts:
        """The one-step update before every move. Budgets are playouts for each legal move, and
        the results are averages over all the ways the playouts can go. The last result is the
        exact version, which is the only one for steps above 1."""
        found = self._room(len(budgets) + 1)
        self._work(
            "one_step",
            self._checked(strategy),
            *settings,
            _rising(budgets) if budgets else np.zeros(0, dtype=np.int32),
            len(budgets),
            *found,
        )
        return found

    def _room(self, count: int) -> Thoughts:
        return Thoughts(np.zeros(count), np.zeros(count), np.zeros((count, self.strategy_size)))


def _rising(values: Sequence[int]) -> np.ndarray:
    """Whole numbers above zero, each larger than the last."""
    found = np.array(values, dtype=np.int32)
    if len(found) == 0 or found[0] < 1 or np.any(np.diff(found) <= 0):
        raise ValueError(f"levels and budgets must rise from at least 1, not {list(values)}")
    return found
