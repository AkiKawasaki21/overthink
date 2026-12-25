"""Two other ways to count the cost of thinking (PLAN.md, sections 1 and 2).

- A bot in a tiny game could remember every plan it ever makes, and so pay for each only once.
- Arithmetic instead of positions, because a neural network does far more work per position.
"""

from collections import Counter
from collections.abc import Callable, Iterable
from functools import cache
from typing import NamedTuple

from overthink.cost import LEAVE_OR_STAY, WALKS_PER_STEP, positions_per_plan
from overthink.fast import FastGame
from overthink.leduc import OUTCOMES, ROUND_TREE, make_leduc
from overthink.plain_games import Spot, first_spot, load_game, opening_is_over
from overthink.plain_thinking import Start, count_positions, plans_here

SEATS = (0, 1)
SIMPLE = "simple"
PARENT = 2  # the column of FastGame.nodes that says what a node follows
END = 3  # the kind of node where a hand ends (solver/game.hpp)
PER_OWN_CHOICE = 10  # for each move and hand: 1 on the way down, 9 on the way up (walker.cpp)
PER_PAIR_AT_END = 2  # one multiplication and one addition for each pair of hands


class Plan(NamedTuple):
    """One place where a seat plans."""

    seen: tuple | None  # what everyone has seen by then
    positions: int  # from there to the end of the game
    starts: int  # pairs of hands that can be there


def cost_of_all_plans(family: str, size: int, kind: str, timing: str, steps: int) -> float:
    """Positions visited to make every plan that the bot could ever need, each once.

    A safe plan protects only the seat that made it. A simple plan is the same for both seats, so
    where both plan at the same place, the bot needs it only once.
    """
    safe = kind != SIMPLE
    if family == "leduc":
        return _all_leduc_plans(size, safe, timing, steps)
    plans: Iterable[Plan] = every_plan(family, size, timing)
    if not safe:
        plans = {plan.seen: plan for plan in plans}.values()
    cost = 0
    for _, positions, starts in plans:
        cost += WALKS_PER_STEP * steps * (positions + safe * LEAVE_OR_STAY * starts)
        cost += safe * positions  # to find out what the opponent was promised
    return cost


def _all_leduc_plans(ranks: int, safe: bool, timing: str, steps: int) -> float:
    game = make_leduc(ranks)
    if timing == "once":
        seats = len(SEATS) if safe else 1
        each = seats * positions_per_plan(game, steps, safe=safe)
    else:
        each = sum(positions_per_plan(game, steps, i, safe) for i in range(len(ROUND_TREE)))
    return OUTCOMES * ranks * each


@cache
def every_plan(family: str, size: int, timing: str) -> tuple[Plan, ...]:
    """Every place where some seat plans, first seat first. For Liar's Dice and Goofspiel."""
    root = first_spot(load_game(family, size), family)
    over = opening_is_over(family)
    plans = []
    for seat in SEATS:
        starts = _starts(root, over, seat if timing == "every_move" else None)
        plans += [Plan(seen, count_positions(group), len(group)) for seen, group in starts]
    return tuple(plans)


def _starts(
    root: Spot, over: Callable[[Spot], bool], seat: int | None
) -> list[tuple[tuple | None, list[Start]]]:
    """Where one seat plans, grouped by what everyone has seen: at each of its own choices, or
    (without a seat) only when the opening ends."""
    found: dict[tuple | None, list[Start]] = {}

    def go(spot: Spot, later: bool, planned: tuple | None) -> None:
        begins = not later and over(spot)
        later = later or begins
        here = begins if seat is None else later and plans_here(spot, seat)
        # when both choose at once, a seat has already planned before the other one's choice
        if here and spot.seen != planned:
            found.setdefault(spot.seen, []).append((spot, 1.0, 1.0, 1.0))
            planned = spot.seen
        for child in spot.children:
            go(child, later, planned)

    go(root, False, None)
    return list(found.items())


def _pairs_at_ends(game: FastGame) -> int:
    """Pairs of hands that the solver multiplies out where hands end, over the whole game."""
    if game.family != "goofspiel":
        ends = game.nodes[game.nodes[:, 0] == END]
        return int((ends[:, 4] * ends[:, 5]).sum())

    def endings(spot: Spot) -> int:  # here the solver skips pairs that cannot both be true
        return 1 if spot.terminal else sum(endings(child) for child in spot.children)

    return endings(first_spot(load_game(game.family, game.size), game.family))


def arithmetic_per_position(game: FastGame) -> float:
    """Multiplications and additions per position visited in one pass of CFR+ over the game."""
    total = WALKS_PER_STEP * PER_PAIR_AT_END * _pairs_at_ends(game)
    branches = Counter(game.nodes[1:, PARENT].tolist())
    for index, (kind, player, _, actions, *hands, _) in enumerate(game.nodes.tolist()):
        for walker in SEATS if kind != END else ():
            if player == walker:
                total += PER_OWN_CHOICE * actions * hands[walker]
            else:  # what follows is added up
                total += (branches[index] - 1) * hands[walker]
    return total / (WALKS_PER_STEP * game.positions)
