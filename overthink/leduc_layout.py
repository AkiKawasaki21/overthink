"""Moves Leduc strategies between the Python layout (leduc.py) and the fast solver's."""

from collections.abc import Iterator
from typing import NamedTuple

import numpy as np

from overthink.leduc import ROUND_TREE, End, Leduc, Move, Strategy, round_shapes


class Place(NamedTuple):
    """One decision: a node of the betting tree and, in round two, what came before."""

    node: int
    outcome: int | None = None  # how round one ended
    card: int | None = None  # the public card


FIRST = Place(0)


def places(ranks: int, start: Place = FIRST) -> Iterator[Place]:
    """Every decision in the order of the fast solver: what follows a move comes right after."""
    yield start
    for result in ROUND_TREE[start.node].results:
        if isinstance(result, Move):
            yield from places(ranks, start._replace(node=result.node))
        elif isinstance(result, End) and start.card is None:
            for card in range(ranks):
                yield from places(ranks, Place(0, result.outcome, card))


def _block(numbers: Strategy, place: Place) -> np.ndarray:
    """A view of the [move, hand] numbers of one decision."""
    if place.card is None:
        return numbers.round1[place.node]
    return numbers.round2[place.node][:, place.outcome, place.card]


def to_fast(game: Leduc, numbers: Strategy) -> np.ndarray:
    """One flat array for the fast solver."""
    return np.concatenate([_block(numbers, place).ravel() for place in places(game.ranks)])


def from_fast(game: Leduc, flat: np.ndarray) -> Strategy:
    """The Python layout of a flat array."""
    shapes = round_shapes(game)
    numbers = Strategy(
        tuple(np.zeros(shape) for shape in shapes.round1),
        tuple(np.zeros(shape) for shape in shapes.round2),
    )
    start = 0
    for place in places(game.ranks):
        block = _block(numbers, place)
        block[...] = flat[start : start + block.size].reshape(block.shape)
        start += block.size
    return numbers
