"""The shared cost unit: game positions visited.

A position is one point in the game tree: a decision, a chance event or an ending,
for one pair of hands. Suits are merged, as everywhere in this code. CFR+ walks the
tree once per player, so one pass or one thinking step visits each position twice.

These are the positions a bot would have to visit when it thinks only about the hand in
front of it. Our experiments solve every round-two position at once to score the bot
exactly, so their running time is not the cost of playing one hand.
"""

import numpy as np

from overthink.betting import nodes_from, walk_down
from overthink.leduc import OUTCOMES, ROUND_TREE, End, Fold, Leduc, Strategy
from overthink.solver import PLAYERS
from overthink.values import round_two_start_reach

WALKS_PER_STEP = 2
LEAVE_OR_STAY = 2  # what the resolving gadget adds: that choice, and the ending if they leave


def _positions_per_betting_round(root: int = 0) -> int:
    """Decisions and endings from node `root` down, for one pair of hands."""
    inside = nodes_from(root)
    results = [result for index in inside for result in ROUND_TREE[index].results]
    return len(inside) + sum(isinstance(result, (Fold, End)) for result in results)


def positions_in_game(game: Leduc) -> int:
    """Every position in the whole game."""
    round1 = np.count_nonzero(game.deal)
    round2 = OUTCOMES * np.count_nonzero(game.deal_with_public)
    return _positions_per_betting_round() * int(round1 + round2)


def positions_per_pass(game: Leduc) -> int:
    """Cost of one CFR+ training pass over the whole game."""
    return WALKS_PER_STEP * positions_in_game(game)


def _pairs_of_hands(game: Leduc) -> int:
    """Pairs of hands that are possible once the public card is known."""
    return int(np.count_nonzero(game.deal_with_public[0]))


def positions_per_thinking_step(game: Leduc, root: int = 0) -> int:
    """Cost of one CFR+ step on the single round-two position being played.

    `root` is the decision the bot thinks from; 0 is the start of the round.
    """
    return WALKS_PER_STEP * _positions_per_betting_round(root) * _pairs_of_hands(game)


def positions_per_plan(game: Leduc, budget: int, root: int = 0, safe: bool = False) -> int:
    """Cost of one whole plan of `budget` steps for the position being played.

    A safe plan also pays for the opponent's choice to leave or stay, and for one walk to find
    what the opponent was promised.
    """
    positions = _positions_per_betting_round(root)
    if not safe:
        return budget * positions_per_thinking_step(game, root)
    steps = budget * WALKS_PER_STEP * (positions + LEAVE_OR_STAY)
    return (steps + positions) * _pairs_of_hands(game)


def chance_of_decision(game: Leduc, strategy: Strategy, index: int) -> float:
    """How often a hand reaches round-two node `index` when the strategy plays itself."""
    reach = []
    for player in PLAYERS:
        start = round_two_start_reach(game, walk_down(player, strategy.round1, np.ones(game.ranks)))
        reach.append(walk_down(player, strategy.round2, start).nodes[index])
    return float(np.einsum("kij,oki,okj->", game.deal_with_public, *reach))


def chance_of_round_two(game: Leduc, strategy: Strategy) -> float:
    """How often a hand reaches round two when the strategy plays itself."""
    return chance_of_decision(game, strategy, 0)


def thinking_positions_per_hand(
    game: Leduc, strategy: Strategy, budget: int, safe: bool = False
) -> float:
    """Average positions visited per hand by a bot that thinks once, for `budget` steps."""
    return chance_of_round_two(game, strategy) * positions_per_plan(game, budget, safe=safe)


def thinking_positions_every_move(
    game: Leduc, strategy: Strategy, budget: int, safe: bool = False
) -> float:
    """The same for a bot that thinks right before each own decision, averaged over both seats.

    `strategy` is the bot as it really plays. Every decision belongs to one seat, and only
    that seat makes a plan there.
    """
    plans = (
        chance_of_decision(game, strategy, index) * positions_per_plan(game, budget, index, safe)
        for index in range(len(ROUND_TREE))
    )
    return sum(plans) / len(PLAYERS)
