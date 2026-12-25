"""The shared cost unit: game positions visited.

A position is one point in the game tree: a decision, a chance event or an ending,
for one pair of hands. Suits are merged, as everywhere in this code. CFR+ walks the
tree once per player, so one pass or one thinking step visits each position twice.

These are the positions a bot would have to visit when it thinks only about the hand in
front of it. Our experiments solve every round-two position at once to score the bot
exactly, so their running time is not the cost of playing one hand.
"""

import numpy as np

from overthink.betting import walk_down
from overthink.leduc import OUTCOMES, ROUND_TREE, End, Fold, Leduc, Strategy

WALKS_PER_STEP = 2


def _positions_per_betting_round() -> int:
    results = [result for node in ROUND_TREE for result in node.results]
    leaves = sum(isinstance(result, (Fold, End)) for result in results)
    return len(ROUND_TREE) + leaves


def positions_in_game(game: Leduc) -> int:
    """Every position in the whole game."""
    round1 = np.count_nonzero(game.deal)
    round2 = OUTCOMES * np.count_nonzero(game.deal_with_public)
    return _positions_per_betting_round() * int(round1 + round2)


def positions_per_pass(game: Leduc) -> int:
    """Cost of one CFR+ training pass over the whole game."""
    return WALKS_PER_STEP * positions_in_game(game)


def positions_per_thinking_step(game: Leduc) -> int:
    """Cost of one CFR+ step on the single round-two position being played."""
    one_public_card = int(np.count_nonzero(game.deal_with_public[0]))
    return WALKS_PER_STEP * _positions_per_betting_round() * one_public_card


def chance_of_round_two(game: Leduc, strategy: Strategy) -> float:
    """How often a hand reaches round two when the strategy plays itself."""
    first, second = (walk_down(p, strategy.round1, np.ones(game.ranks)) for p in (0, 1))
    reached = sum(a @ game.deal @ b for a, b in zip(first.ends, second.ends, strict=True))
    return float(reached)


def thinking_positions_per_hand(game: Leduc, strategy: Strategy, budget: int) -> float:
    """Average positions visited per hand by a bot that thinks for `budget` steps."""
    return chance_of_round_two(game, strategy) * budget * positions_per_thinking_step(game)
