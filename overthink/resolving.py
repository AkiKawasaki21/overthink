"""Safe thinking: the resolving gadget of Burch, Johanson and Bowling (2014).

Before a new plan is made, every hand of the opponent is promised what it could win at most
against the bot's last plan. In the new problem the opponent may leave and take the promise,
or stay and play. A plan that gives some hand more than its promise makes that hand stay, so
the bot learns not to. Solved fully, this can never raise the loss.

A promise is made to one opponent, so the bot plans for one seat at a time. At its first
decision of the round, the last plan it had is the trained strategy.
"""

from collections.abc import Iterable, Sequence

import numpy as np

from overthink.betting import last_own_node, mix, walk_down
from overthink.leduc import ROUND_TREE, Leduc, Strategy
from overthink.solver import PLAYERS, improve_round, normalise
from overthink.thinking import (
    blank_plan,
    check_budgets,
    split,
    stack_plans,
    starting_reach,
    strategy_from,
)
from overthink.values import round_two_values

LEAVE, STAY = 0, 1


def think_resolving(
    game: Leduc, bots: Sequence[Strategy], budgets: Iterable[int]
) -> dict[int, list[Strategy]]:
    """Think once, when round two begins. Returns a list of bots for each budget."""
    trained, start = stack_plans(bots), starting_reach(game, bots)
    seats = [plan_for_seat(game, seat, start[seat], trained, budgets, 0) for seat in PLAYERS]
    return {
        budget: split(bots, tuple(seats[node.player][budget][i] for i, node in _nodes()))
        for budget in seats[0]
    }


def think_resolving_every_move(
    game: Leduc, bots: Sequence[Strategy], budget: int
) -> list[Strategy]:
    """Think right before each own decision, keeping the promises of the bot's last plan."""
    trained, start = stack_plans(bots), starting_reach(game, bots)
    reach: dict[int, np.ndarray] = {}
    plans: dict[int, tuple] = {}
    for index, node in _nodes():
        last, seat = last_own_node(index), node.player
        old, known, root = (
            (trained, start[seat], 0) if last is None else (plans[last], reach[last], last)
        )
        reach[index] = walk_down(seat, old, known, root).nodes[index]
        plans[index] = plan_for_seat(game, seat, reach[index], old, [budget], index)[budget]
    return split(bots, tuple(plans[index][index] for index, _ in _nodes()))


def _nodes():
    return list(enumerate(ROUND_TREE))


def _take_best(_index: int, action_values: np.ndarray) -> np.ndarray:
    return action_values.max(axis=0)


def promises(
    game: Leduc, seat: int, plan: Sequence, own_reach: np.ndarray, root: int
) -> np.ndarray:
    """The most each opponent hand can win from node `root` on, if the bot keeps `plan`."""
    reach = walk_down(seat, plan, own_reach, root)
    values, _ = round_two_values(game, 1 - seat, plan, reach, _take_best, root)
    return values[root]


def plan_for_seat(
    game: Leduc,
    seat: int,
    own_reach: np.ndarray,
    last_plan: Sequence,
    budgets: Iterable[int],
    root: int,
) -> dict[int, tuple]:
    """A safe plan for the bot in `seat`, from node `root` down, for each budget."""
    wanted = check_budgets(game, budgets)
    guest = 1 - seat
    promised = promises(game, seat, last_plan, own_reach, root)
    regrets = totals = blank_plan(game, len(own_reach), root)
    doors = np.zeros((2, *promised.shape))
    plans = {}
    for step in range(1, wanted[-1] + 1):
        for player in PLAYERS:
            plan, door = strategy_from(regrets), normalise(doors)
            start = {seat: own_reach, guest: door[STAY]}
            reach = tuple(walk_down(p, plan, start[p], root) for p in PLAYERS)
            values, action_values = round_two_values(
                game, player, plan, reach[1 - player], lambda i, q, now=plan: mix(now[i], q), root
            )
            regrets, totals = improve_round(
                player, regrets, totals, plan, reach[player], values, action_values, float(step)
            )
            if player == guest:
                options = np.stack([promised, values[root]])
                doors = np.maximum(doors + options - mix(door, options), 0.0)
        if step in wanted:
            plans[step] = strategy_from(totals)
    return plans
