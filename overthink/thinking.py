"""The simple kind of thinking: solve round two afresh before playing it.

It trusts that both players reached round two the way the trained strategy would.
That trust is what makes it unsafe: a perfect opponent need not oblige.
"""

from collections.abc import Iterable

import numpy as np

from overthink.betting import mix, walk_down
from overthink.leduc import Leduc, Strategy
from overthink.solver import PLAYERS, improve_round, normalise, start_training
from overthink.values import round_two_start_reach, round_two_values


def think_simple(game: Leduc, trained: Strategy, budgets: Iterable[int]) -> dict[int, Strategy]:
    """Re-solve every round-two position with CFR+ and return the bot per budget.

    One run serves every budget, since a longer solve passes through the shorter ones.
    """
    wanted = sorted(set(budgets))
    if not wanted or wanted[0] < 1 or any(int(b) != b for b in wanted):
        raise ValueError(f"budgets must be positive whole numbers, got {wanted}")

    starts = tuple(
        round_two_start_reach(game, walk_down(p, trained.round1, np.ones(game.ranks)))
        for p in PLAYERS
    )
    blank = start_training(game)
    regrets, totals = blank.regrets.round2, blank.totals.round2
    bots = {}
    for step in range(1, wanted[-1] + 1):
        for player in PLAYERS:
            regrets, totals = _think_once(game, regrets, totals, starts, player, step)
        if step in wanted:
            bots[step] = Strategy(trained.round1, tuple(normalise(t) for t in totals))
    return bots


def _think_once(game, regrets, totals, starts, player, step):
    plan = tuple(normalise(r) for r in regrets)
    reach = tuple(walk_down(p, plan, starts[p]) for p in PLAYERS)
    values, action_values = round_two_values(
        game, player, plan, reach[1 - player], lambda i, q: mix(plan[i], q)
    )
    return improve_round(
        player, regrets, totals, plan, reach[player], values, action_values, float(step)
    )
