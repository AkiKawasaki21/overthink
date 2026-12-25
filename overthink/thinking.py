"""The simple kind of thinking: solve round two afresh before playing it.

It trusts its guess at how both players reached round two. That trust is what makes it
unsafe: a perfect opponent need not oblige. The bot can think once, when round two begins,
or right before each of its own decisions. It never plans while it waits for the other
player.

Many bots can think at once. Their arrays get one extra axis: [action, bot, outcome,
public, hand].
"""

from collections.abc import Iterable, Sequence

import numpy as np

from overthink.betting import last_own_node, mix, nodes_from, walk_down
from overthink.leduc import OUTCOMES, ROUND_TREE, Leduc, Strategy
from overthink.locks import require_open
from overthink.solver import PLAYERS, improve_round, normalise
from overthink.values import round_two_start_reach, round_two_values

CARRIED, TRAINED = "carried", "trained"


def think_simple(game: Leduc, trained: Strategy, budgets: Iterable[int]) -> dict[int, Strategy]:
    """Think once, when round two begins, and return the bot for each budget."""
    bots = think_simple_many(game, [trained], budgets)
    return {budget: made[0] for budget, made in bots.items()}


def think_simple_many(
    game: Leduc, bots: Sequence[Strategy], budgets: Iterable[int]
) -> dict[int, list[Strategy]]:
    """`think_simple` for many bots at once: a list of bots for each budget."""
    plans = _solve(game, starting_reach(game, bots), budgets)
    return {budget: split(bots, plan) for budget, plan in plans.items()}


def think_every_move(
    game: Leduc, bots: Sequence[Strategy], budget: int, beliefs: str = CARRIED
) -> list[Strategy]:
    """Think right before every own round-two decision, `budget` steps each time.

    Each new solve needs a guess at how both players got there. "carried" takes it from the
    plan the bot made at its last decision, which is what it has really been playing, or from
    the trained strategy if this is its first one. "trained" always uses the trained strategy.
    """
    if beliefs not in (CARRIED, TRAINED):
        raise ValueError(f"beliefs must be {CARRIED!r} or {TRAINED!r}, got {beliefs!r}")
    start, trained = starting_reach(game, bots), stack_plans(bots)
    reach: dict[int, tuple] = {}
    plans: dict[int, tuple] = {}
    for index in range(len(ROUND_TREE)):
        last = last_own_node(index) if beliefs == CARRIED else None
        guess, known, root = (
            (trained, start, 0) if last is None else (plans[last], reach[last], last)
        )
        reach[index] = tuple(walk_down(p, guess, known[p], root).nodes[index] for p in PLAYERS)
        plans[index] = _solve(game, reach[index], [budget], index)[budget]
    return split(bots, tuple(plans[index][index] for index in range(len(ROUND_TREE))))


def starting_reach(game: Leduc, bots: Sequence[Strategy]) -> tuple[np.ndarray, ...]:
    """How each player's hands reach round two when both follow the trained bot."""
    everyone = np.ones(game.ranks)
    return tuple(
        np.stack([round_two_start_reach(game, walk_down(p, b.round1, everyone)) for b in bots])
        for p in PLAYERS
    )


def stack_plans(bots: Sequence[Strategy]) -> tuple[np.ndarray, ...]:
    """Every bot's trained round-two play, joined into one set of arrays."""
    played = [bot.round2 for bot in bots]
    return tuple(np.stack(nodes, axis=1) for nodes in zip(*played, strict=True))


def split(bots: Sequence[Strategy], plan: Sequence[np.ndarray]) -> list[Strategy]:
    """Give each bot its own part of the new round-two plan."""
    return [
        Strategy(bot.round1, tuple(node[:, place] for node in plan))
        for place, bot in enumerate(bots)
    ]


def check_budgets(game: Leduc, budgets: Iterable[int]) -> list[int]:
    """The budgets in rising order, if this game may be thought about at all."""
    require_open("leduc", game.ranks)
    wanted = sorted(set(budgets))
    if not wanted or wanted[0] < 1 or any(int(b) != b for b in wanted):
        raise ValueError(f"budgets must be positive whole numbers, got {wanted}")
    return wanted


def blank_plan(game: Leduc, bots: int, root: int) -> tuple:
    """Zeros for every node from `root` down, and None for the rest."""
    inside = nodes_from(root)
    shape = (bots, OUTCOMES, game.ranks, game.ranks)
    return tuple(
        np.zeros((len(node.results), *shape)) if index in inside else None
        for index, node in enumerate(ROUND_TREE)
    )


def _solve(
    game: Leduc, start: Sequence[np.ndarray], budgets: Iterable[int], root: int = 0
) -> dict[int, tuple]:
    """CFR+ on round two from node `root` down. Returns the average plan per budget.

    One run serves every budget, since a longer solve passes through the shorter ones.
    """
    wanted = check_budgets(game, budgets)
    blank = blank_plan(game, len(start[0]), root)
    regrets, totals, plans = blank, blank, {}
    for step in range(1, wanted[-1] + 1):
        for player in PLAYERS:
            regrets, totals = _improve(game, regrets, totals, start, player, step, root)
        if step in wanted:
            plans[step] = strategy_from(totals)
    return plans


def strategy_from(weights: Sequence) -> tuple:
    return tuple(None if w is None else normalise(w) for w in weights)


def _improve(game, regrets, totals, start, player, step, root):
    plan = strategy_from(regrets)
    reach = tuple(walk_down(p, plan, start[p], root) for p in PLAYERS)
    values, action_values = round_two_values(
        game, player, plan, reach[1 - player], lambda i, q: mix(plan[i], q), root
    )
    return improve_round(
        player, regrets, totals, plan, reach[player], values, action_values, float(step)
    )
