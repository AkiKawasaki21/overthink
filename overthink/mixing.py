"""How much of a Leduc bot's play in round two is a real mix of moves."""

from collections.abc import Iterable

import numpy as np

from overthink.betting import walk_down
from overthink.leduc import ROUND_TREE, Leduc, Strategy
from overthink.solver import PLAYERS
from overthink.values import round_two_start_reach

SURE = 0.02  # a move made less often than this counts as never
EVERY_DECISION = tuple(range(len(ROUND_TREE)))


def is_mixed(plan: np.ndarray) -> np.ndarray:
    """Where a decision is a real mix: no move is as good as certain."""
    return plan.max(axis=0) < 1 - SURE


def share_mixed(game: Leduc, bot: Strategy, decisions: Iterable[int] = EVERY_DECISION) -> float:
    """The share of these decisions that is a real mix, by how often they come up when the bot
    plays itself."""
    reach = []
    for player in PLAYERS:
        start = round_two_start_reach(game, walk_down(player, bot.round1, np.ones(game.ranks)))
        reach.append(walk_down(player, bot.round2, start).nodes)
    mixed = total = 0.0
    for index in decisions:
        player = ROUND_TREE[index].player
        # the chance of the cards, and of both players' own moves to here
        others = np.einsum("kij,okj->oki", game.deal_with_public, reach[1 - player][index])
        chance = others * reach[player][index]
        mixed += float((chance * is_mixed(bot.round2[index])).sum())
        total += float(chance.sum())
    return mixed / total
