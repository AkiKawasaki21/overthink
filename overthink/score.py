"""Exact scoring: how much a strategy loses per hand to a perfect opponent."""

import numpy as np

from overthink.betting import walk_down
from overthink.leduc import Leduc, Strategy
from overthink.values import round_one_values, round_two_start_reach, round_two_values


def _take_best(_index: int, action_values: np.ndarray) -> np.ndarray:
    return action_values.max(axis=0)


def best_response_value(game: Leduc, strategy: Strategy, player: int) -> float:
    """What `player` wins per hand by playing perfectly against `strategy`."""
    other = 1 - player
    first = walk_down(other, strategy.round1, np.ones(game.ranks))
    second = walk_down(other, strategy.round2, round_two_start_reach(game, first))
    values2, _ = round_two_values(game, player, strategy.round2, second, _take_best)
    values1, _ = round_one_values(game, player, strategy.round1, first, _take_best, values2[0])
    return float(values1[0].sum())


def best_response_values(game: Leduc, strategy: Strategy) -> tuple[float, float]:
    """Perfect-opponent winnings from each seat."""
    first = best_response_value(game, strategy, 0)
    second = best_response_value(game, strategy, 1)
    return first, second


def loss_per_hand(game: Leduc, strategy: Strategy) -> float:
    """Average loss per hand to a perfect opponent over both seats (exploitability)."""
    return sum(best_response_values(game, strategy)) / 2
