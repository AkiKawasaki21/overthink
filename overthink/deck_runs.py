"""Runs many trained Leduc bots through one way of thinking, split into even jobs.

Used by the pilots, on decks that are open. The results have the layout of a results file, so
the plan's own measures can read them.
"""

from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

from overthink.cost import (
    positions_per_pass,
    thinking_positions_every_move,
    thinking_positions_per_hand,
)
from overthink.leduc import ROUND_TREE, Leduc, Strategy, make_leduc
from overthink.resolving import think_resolving, think_resolving_every_move
from overthink.runs import EVEN_START
from overthink.score import loss_per_hand
from overthink.solver import average_strategy, start_training, train, uniform_strategy
from overthink.thinking import CARRIED, think_every_move, think_simple_many

MAX_CORES = 4
SEEDS_PER_JOB = 4


class Way(NamedTuple):
    """One way of thinking. Thinking before every move takes a single budget.

    `while_waiting` is a timing we tried and dropped: the player who acts second also makes a
    safe plan when the round begins, before the other player has acted.
    """

    budgets: tuple[int, ...]
    every_move: bool = False
    safe: bool = False
    beliefs: str = CARRIED
    while_waiting: bool = False


class Job(NamedTuple):
    """A few seeds of one deck and one way of thinking."""

    ranks: int
    way: Way
    seeds: tuple[int, ...]
    levels: tuple[int, ...]


def train_levels(game: Leduc, seed: int, levels: Sequence[int]) -> list[Strategy]:
    """One bot at every training level."""
    state = start_training(game, None if seed == EVEN_START else seed)
    bots = []
    for level in levels:
        state = train(game, state, level - state.passes)
        bots.append(average_strategy(state))
    return bots


def planning_while_waiting(game: Leduc, bots: list[Strategy], budget: int) -> list[Strategy]:
    """Safe thinking before every move, plus a plan at the start of the round in the seat that
    acts second. That plan then counts as the last one this seat had."""
    early = think_resolving(game, bots, [budget])[budget]
    waits, plans_early = (think_resolving_every_move(game, b, budget) for b in (bots, early))
    return [
        a._replace(
            round2=tuple(
                y if node.player == 1 else x
                for node, x, y in zip(ROUND_TREE, a.round2, b.round2, strict=True)
            )
        )
        for a, b in zip(waits, plans_early, strict=True)
    ]


def think(game: Leduc, bots: list[Strategy], way: Way) -> tuple[list, list]:
    """Losses and costs per hand after thinking, as [bot][budget]."""
    if not way.every_move:
        after = (think_resolving if way.safe else think_simple_many)(game, bots, way.budgets)
        losses = [
            [loss_per_hand(game, after[budget][place]) for budget in way.budgets]
            for place in range(len(bots))
        ]
        costs = [
            [thinking_positions_per_hand(game, bot, k, way.safe) for k in way.budgets]
            for bot in bots
        ]
        return losses, costs
    (budget,) = way.budgets
    if way.while_waiting:
        made = planning_while_waiting(game, bots, budget)
    elif way.safe:
        made = think_resolving_every_move(game, bots, budget)
    else:
        made = think_every_move(game, bots, budget, way.beliefs)
    # one of the two seats pays for the early plan
    extra = [
        thinking_positions_per_hand(game, bot, budget, way.safe) / 2 * way.while_waiting
        for bot in made
    ]
    costs = [
        [thinking_positions_every_move(game, bot, budget, way.safe) + more]
        for bot, more in zip(made, extra, strict=True)
    ]
    return [[loss_per_hand(game, bot)] for bot in made], costs


def run_job(job: Job) -> dict:
    """Train the bots, let them think, and score everything."""
    game, size = make_leduc(job.ranks), len(job.levels)
    bots = [bot for seed in job.seeds for bot in train_levels(game, seed, job.levels)]
    losses, costs = think(game, bots, job.way)

    def by_seed(values: list) -> list:
        return [values[i : i + size] for i in range(0, len(values), size)]

    return {
        "loss_trained": by_seed([loss_per_hand(game, bot) for bot in bots]),
        "loss": by_seed(losses),
        "positions_per_hand": by_seed(costs),
    }


def run_all(
    decks: Sequence[int], ways: Mapping[str, Way], levels: Sequence[int], seeds: Sequence[int]
) -> dict[str, dict]:
    """Every deck and way of thinking, keyed as "ranks-way"."""
    groups = [tuple(seeds[i : i + SEEDS_PER_JOB]) for i in range(0, len(seeds), SEEDS_PER_JOB)]
    work = {
        (ranks, name, group): Job(ranks, way, group, tuple(levels))
        for ranks in sorted(decks, reverse=True)  # the slowest first
        for name, way in ways.items()
        for group in groups
    }
    with ProcessPoolExecutor(MAX_CORES) as pool:
        done = dict(zip(work, pool.map(run_job, work.values()), strict=True))
    return {
        f"{ranks}-{name}": _join(
            make_leduc(ranks), name, way, levels, seeds, [done[ranks, name, g] for g in groups]
        )
        for ranks in decks
        for name, way in ways.items()
    }


def _join(game: Leduc, name: str, way: Way, levels, seeds, parts: list[dict]) -> dict:
    """Put the seeds back together, in the layout of a results file."""

    def rows(key: str) -> list:
        return [row for part in parts for row in part[key]]

    return {
        "random_play_loss": loss_per_hand(game, uniform_strategy(game)),
        "positions_per_level": positions_per_pass(game),
        "seeds": list(seeds),
        "levels": list(levels),
        "budgets": list(way.budgets),
        "loss_trained": rows("loss_trained"),
        "timings": {name: {key: rows(key) for key in ("loss", "positions_per_hand")}},
    }
