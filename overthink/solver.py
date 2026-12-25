"""CFR+ with alternating updates and linear averaging."""

from collections.abc import Sequence
from typing import NamedTuple

import numpy as np

from overthink.betting import Reach, mix, walk_down
from overthink.leduc import ROUND_TREE, Leduc, Strategy, round_shapes
from overthink.locks import require_open
from overthink.values import round_one_values, round_two_start_reach, round_two_values

PLAYERS = (0, 1)
TINY = 1e-9  # random starting regrets are this small, so they only decide the first pass


class SolverState(NamedTuple):
    """Everything CFR+ remembers between passes."""

    passes: int
    regrets: Strategy
    totals: Strategy


def normalise(weights: np.ndarray) -> np.ndarray:
    """Turn non-negative weights into probabilities; all zeros become uniform."""
    total = weights.sum(axis=0, keepdims=True)
    flat = np.full_like(weights, 1.0 / weights.shape[0])
    return np.divide(weights, total, out=flat, where=total > 0)


def uniform_strategy(game: Leduc) -> Strategy:
    """Every action equally likely."""
    shapes = round_shapes(game)
    return Strategy(
        tuple(np.full(shape, 1.0 / shape[0]) for shape in shapes.round1),
        tuple(np.full(shape, 1.0 / shape[0]) for shape in shapes.round2),
    )


def start_training(game: Leduc, seed: int | None = None) -> SolverState:
    """An untrained solver. Its first strategy is even, or random if a seed is given.

    CFR+ has to begin somewhere, and that arbitrary choice moves the results. The seed lets
    us measure by how much.
    """
    require_open("leduc", game.ranks)
    shapes = round_shapes(game)
    zeros = Strategy(
        tuple(np.zeros(shape) for shape in shapes.round1),
        tuple(np.zeros(shape) for shape in shapes.round2),
    )
    if seed is None:
        return SolverState(0, zeros, zeros)
    rng = np.random.default_rng(seed)
    regrets = Strategy(
        tuple(TINY * rng.exponential(size=shape) for shape in shapes.round1),
        tuple(TINY * rng.exponential(size=shape) for shape in shapes.round2),
    )
    return SolverState(0, regrets, zeros)


def average_strategy(state: SolverState) -> Strategy:
    """The strategy a trained bot actually plays."""
    return Strategy(
        tuple(normalise(t) for t in state.totals.round1),
        tuple(normalise(t) for t in state.totals.round2),
    )


def improve_round(
    player: int,
    regrets: Sequence,
    totals: Sequence,
    plan: Sequence,
    own: Reach,
    values: Sequence,
    action_values: Sequence,
    weight: float,
) -> tuple[tuple, tuple]:
    """One CFR+ update of `player`'s nodes in one betting round, where the walk went."""
    new_regrets, new_totals = [], []
    for index, node in enumerate(ROUND_TREE):
        if node.player != player or own.nodes[index] is None:
            new_regrets.append(regrets[index])
            new_totals.append(totals[index])
            continue
        gain = action_values[index] - values[index]
        new_regrets.append(np.maximum(regrets[index] + gain, 0.0))
        new_totals.append(totals[index] + weight * own.nodes[index] * plan[index])
    return tuple(new_regrets), tuple(new_totals)


def update_player(game: Leduc, state: SolverState, player: int, weight: float):
    """Walk the whole game once and improve one player."""
    plan1 = tuple(normalise(r) for r in state.regrets.round1)
    plan2 = tuple(normalise(r) for r in state.regrets.round2)
    start = np.ones(game.ranks)
    first = tuple(walk_down(p, plan1, start) for p in PLAYERS)
    second = tuple(walk_down(p, plan2, round_two_start_reach(game, first[p])) for p in PLAYERS)
    other = 1 - player

    values2, q2 = round_two_values(
        game, player, plan2, second[other], lambda i, q: mix(plan2[i], q)
    )
    values1, q1 = round_one_values(
        game, player, plan1, first[other], lambda i, q: mix(plan1[i], q), values2[0]
    )
    regrets1, totals1 = improve_round(
        player,
        state.regrets.round1,
        state.totals.round1,
        plan1,
        first[player],
        values1,
        q1,
        weight,
    )
    regrets2, totals2 = improve_round(
        player,
        state.regrets.round2,
        state.totals.round2,
        plan2,
        second[player],
        values2,
        q2,
        weight,
    )
    return SolverState(state.passes, Strategy(regrets1, regrets2), Strategy(totals1, totals2))


def train(game: Leduc, state: SolverState, passes: int) -> SolverState:
    """Run more CFR+ passes. The input state is left untouched."""
    for _ in range(passes):
        count = state.passes + 1
        for player in PLAYERS:
            state = update_player(game, state, player, weight=float(count))
        state = state._replace(passes=count)
    return state
