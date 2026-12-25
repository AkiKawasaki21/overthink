"""Small games in both solvers, shared by several test files."""

from functools import cache
from typing import NamedTuple

import numpy as np

from overthink import plain_games
from overthink.fast import FastGame
from overthink.matching import Matching
from overthink.plain_games import Spot

SMALL_GAMES = [("leduc", 3), ("liars_dice", 3), ("goofspiel", 4)]
LARGEST_PAYOFF = {"leduc": 13, "liars_dice": 1, "goofspiel": 1}


class BothWays(NamedTuple):
    """One game in the fast solver and in OpenSpiel, and how they match."""

    fast: FastGame
    game: object
    root: Spot
    matching: Matching


@cache
def both_ways(family: str, size: int) -> BothWays:
    fast = FastGame(family, size)
    game = plain_games.load_game(family, size)
    root = plain_games.first_spot(game, family)
    return BothWays(fast, game, root, Matching(fast, root))


def random_start(game: FastGame, seed: int, scale: float = 0.01) -> np.ndarray:
    """Random first regrets. Not tiny, so that rounding cannot decide exact ties."""
    return scale * np.random.default_rng(seed).exponential(size=game.strategy_size)


def random_bot(game: FastGame, seed: int) -> np.ndarray:
    """A strategy that is random but legal: training that stops before it learned anything."""
    return game.train([1], random_start(game, seed))[0]


def is_strategy(game: FastGame, strategy: np.ndarray) -> bool:
    """Whether the chances at every decision add up to 1 for every hand."""
    for _kind, player, _parent, actions, first, second, offset in game.nodes:
        if player < 0:
            continue
        hands = (first, second)[player]
        block = strategy[offset : offset + actions * hands].reshape(actions, hands)
        if block.min() < 0 or not np.allclose(block.sum(axis=0), 1.0, atol=1e-6):
            return False
    return True


def largest_gap(first: dict, second: dict) -> float:
    """The largest difference between two strategies in OpenSpiel's layout."""
    return max(abs(p - q) for key in first for p, q in zip(first[key], second[key], strict=True))
