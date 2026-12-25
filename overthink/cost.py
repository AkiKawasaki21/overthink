"""The shared cost unit: game positions visited.

A position is one point in the game tree: a decision, a chance event or an ending,
for one pair of hands. Suits are merged, as everywhere in this code. CFR+ walks the
tree once per player, so one pass or one thinking step visits each position twice.

These are the positions a bot would have to visit when it thinks only about the hand in
front of it. Our experiments solve every round-two position at once to score the bot
exactly, so their running time is not the cost of playing one hand.
"""

import numpy as np

from overthink.leduc import OUTCOMES, ROUND_TREE, End, Fold, Leduc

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
