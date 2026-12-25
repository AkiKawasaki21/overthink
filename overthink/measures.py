"""The measures in PLAN.md.

`Curves` holds one seed of one game. The seeds are averaged first, on logs, and every
measure is then read off that typical curve. Between training levels everything is read off
straight lines on a log-log plot.
"""

import math
from collections.abc import Callable, Mapping, Sequence
from typing import NamedTuple

import numpy as np

from overthink.intervals import Interval, interval, on_log_scale
from overthink.stopping import Stop, stopping_point

WEAK_SHARE = 0.25  # a weak bot loses this share of what random play loses
STRONG_SHARE = 0.001  # and a strong bot this share
SMALLEST_LOSS = 1e-12  # keeps logs finite if a loss ever rounds to zero
LONG_BUDGET = 4096  # only run near the strong bot, so it never decides a best budget

Read = Callable[["Curves"], float | None]


class Curves(NamedTuple):
    """Losses and costs for one seed and one way of thinking."""

    levels: tuple[float, ...]
    budgets: tuple[int, ...]
    random_play_loss: float
    trained: tuple[float, ...]
    thinking: tuple[tuple[float | None, ...], ...]  # [level][budget], None if not run
    positions_per_level: float  # training positions in one unit of `levels`
    positions_per_hand: tuple[tuple[float | None, ...], ...]  # [level][budget]


class Bot(NamedTuple):
    """One bot at a chosen strength, with its results for each budget that was run."""

    training: float
    loss: float
    thinking: Mapping[int, float]
    cost: Mapping[int, float]  # positions per hand


class NotReachedError(Exception):
    """A measure does not exist for some choice of seeds."""


def _table(rows: np.ndarray) -> tuple[tuple[float | None, ...], ...]:
    return tuple(tuple(None if math.isnan(x) else float(x) for x in row) for row in rows)


def average(seeds: Sequence[Curves]) -> Curves:
    """The typical curve: losses averaged on logs, costs averaged plainly."""
    first = seeds[0]
    if any((c.levels, c.budgets) != (first.levels, first.budgets) for c in seeds):
        raise ValueError("every seed needs the same training levels and budgets")

    def typical_loss(values) -> np.ndarray:
        losses = np.array(values, dtype=float)  # a gap (None) becomes nan and stays a gap
        return np.exp(np.log(np.maximum(losses, SMALLEST_LOSS)).mean(axis=0))

    return first._replace(
        trained=tuple(float(x) for x in typical_loss([c.trained for c in seeds])),
        thinking=_table(typical_loss([c.thinking for c in seeds])),
        positions_per_hand=_table(
            np.array([c.positions_per_hand for c in seeds], dtype=float).mean(axis=0)
        ),
    )


def _between(first: float, second: float, share: float) -> float:
    """A point part of the way from `first` to `second` on a log scale."""
    return math.exp((1 - share) * math.log(first) + share * math.log(second))


def _where(curves: Curves, target: float) -> tuple[int, float] | None:
    """The first place the trained loss falls to `target`: a level, and a share of the way to
    it from the level before. None off either end, where nobody saw it happen."""
    losses = curves.trained
    if math.isclose(losses[0], target, rel_tol=1e-9):
        return 0, 1.0
    if losses[0] < target:
        return None
    for index in range(1, len(losses)):
        before, after = losses[index - 1], losses[index]
        if after <= target:
            return index, math.log(before / target) / math.log(before / after)
    return None


def training_to_match(curves: Curves, target: float) -> float | None:
    """The least training that alone brings the loss to `target`, or None if we cannot tell."""
    place = _where(curves, target)
    if place is None:
        return None
    index, share = place
    return _between(curves.levels[max(index - 1, 0)], curves.levels[index], share)


def bot_at(curves: Curves, strength: float) -> Bot | None:
    """The bot whose loss has just fallen to `strength` times random play's loss."""
    place = _where(curves, strength * curves.random_play_loss)
    if place is None:
        return None
    index, share = place
    before = max(index - 1, 0)

    def read(rows) -> dict[int, float]:
        pairs = zip(curves.budgets, rows[before], rows[index], strict=True)
        return {b: _between(x, y, share) for b, x, y in pairs if None not in (x, y)}

    return Bot(
        _between(curves.levels[before], curves.levels[index], share),
        _between(curves.trained[before], curves.trained[index], share),
        read(curves.thinking),
        read(curves.positions_per_hand),
    )


def worth(curves: Curves, bot: Bot, budget: int) -> float | None:
    """Training that would match the thinking bot, divided by the training it had.

    None if the thinking bot is worse than our least training, or better than our most.
    """
    if budget not in bot.thinking:
        return None
    needed = training_to_match(curves, bot.thinking[budget])
    return None if needed is None else needed / bot.training


def best_break_even_hands(curves: Curves, bot: Bot) -> tuple[float, int | None]:
    """The most hands over which thinking stays the cheaper choice, and at which budget."""
    best: tuple[float, int | None] = (0.0, None)
    for budget in bot.thinking:
        times = worth(curves, bot, budget)
        if times is None or times <= 1 or budget >= LONG_BUDGET:
            continue
        extra = (times - 1) * bot.training * curves.positions_per_level
        hands = extra / bot.cost[budget]
        if hands > best[0]:
            best = (hands, budget)
    return best


def ratio(bot: Bot, budget: int) -> float | None:
    """Loss with thinking divided by loss without it."""
    return bot.thinking[budget] / bot.loss if budget in bot.thinking else None


def stop(curves: Curves, budget: int) -> Stop | None:
    """Where thinking with this budget stops helping, or None if it always helped."""
    column = curves.budgets.index(budget)
    thinking = [loss for row in curves.thinking if (loss := row[column]) is not None]
    if len(thinking) != len(curves.levels):
        raise ValueError(f"budget {budget} was not run at every training level")
    return stopping_point(curves.levels, curves.trained, thinking)


def crossings_of(curves: Curves, budget: int) -> int:
    """How often the raw ratio crosses 1. More than once makes the stopping point shaky."""
    column = curves.budgets.index(budget)
    pairs = zip(curves.thinking, curves.trained, strict=True)
    helps = [loss is not None and loss < plain for row, plain in pairs for loss in [row[column]]]
    return sum(a != b for a, b in zip(helps, helps[1:], strict=False))


def worth_at(strength: float, budget: int) -> Read:
    """Worth for the bot of a chosen strength."""

    def read(curves: Curves) -> float | None:
        bot = bot_at(curves, strength)
        return worth(curves, bot, budget) if bot else None

    return read


def worth_or_limit_at(strength: float, budget: int) -> Read:
    """The same or, if that is off the training curve, the limit we can prove.

    Thinking that is worse than our least training is worth at most that. Thinking that beats
    our most training is worth at least that: see `only_a_lower_limit`.
    """

    def read(curves: Curves) -> float | None:
        bot = bot_at(curves, strength)
        if bot is None or budget not in bot.thinking:
            return None
        exact = worth(curves, bot, budget)
        if exact is not None:
            return exact
        worse_than_least = bot.thinking[budget] > curves.trained[0]
        return curves.levels[0 if worse_than_least else -1] / bot.training

    return read


def only_a_lower_limit(curves: Curves, strength: float, budget: int) -> bool:
    """Whether thinking beats all our training, so that its worth could be any higher number."""
    bot = bot_at(curves, strength)
    if bot is None or budget not in bot.thinking or worth(curves, bot, budget) is not None:
        return False
    return bot.thinking[budget] <= curves.trained[0]


def weak_worth(budget: int) -> Read:
    """Worth for the weak bot."""
    return worth_at(WEAK_SHARE, budget)


def weak_worth_or_limit(budget: int) -> Read:
    """Worth for the weak bot, or the limit we can prove."""
    return worth_or_limit_at(WEAK_SHARE, budget)


def weak_hands(curves: Curves) -> float | None:
    """Break-even hands for the weak bot, at its best-value budget."""
    bot = bot_at(curves, WEAK_SHARE)
    return best_break_even_hands(curves, bot)[0] if bot else None


def strong_ratio(budget: int) -> Read:
    """Loss with thinking divided by loss without it, for the strong bot."""

    def read(curves: Curves) -> float | None:
        bot = bot_at(curves, STRONG_SHARE)
        return ratio(bot, budget) if bot else None

    return read


def _seen_stop(curves: Curves, budget: int) -> Stop | None:
    """The stopping point, unless thinking hurt from our first level and we missed it."""
    found = stop(curves, budget)
    return None if found is None or found.hurt_from_the_start else found


def stopping_level(budget: int) -> Read:
    """The training level where thinking stops helping."""

    def read(curves: Curves) -> float | None:
        found = _seen_stop(curves, budget)
        return found.level if found else None

    return read


def stopping_loss(budget: int) -> Read:
    """How strong a bot is when thinking stops helping: its share of random play's loss."""

    def read(curves: Curves) -> float | None:
        found = _seen_stop(curves, budget)
        return found.trained_loss / curves.random_play_loss if found else None

    return read


def _log(value: float | None) -> float:
    if value is None or value <= 0:
        raise NotReachedError
    return math.log(value)


def measured(seeds: Sequence[Curves], read: Read) -> Interval | None:
    """`read` applied to the typical curve, with a 95% interval over seeds.

    None if the measure does not exist, or exists only thanks to a single seed.
    """
    try:
        return on_log_scale(interval(seeds, lambda chosen: _log(read(average(chosen)))))
    except NotReachedError:
        return None


def planning_again(
    once: Sequence[Curves], every: Sequence[Curves], strength: float, budget: int
) -> Interval | None:
    """Loss when thinking before every move, divided by loss when thinking once.

    Both lists hold the same trained bots, seed by seed.
    """
    if [c.trained for c in once] != [c.trained for c in every]:
        raise ValueError("both ways of thinking need the very same trained bots")

    def log_ratio(chosen: Sequence[int]) -> float:
        bots = [bot_at(average([seeds[i] for i in chosen]), strength) for seeds in (once, every)]
        if any(bot is None or budget not in bot.thinking for bot in bots):
            raise NotReachedError
        first, again = (bot.thinking[budget] for bot in bots if bot is not None)
        return _log(again / first)

    try:
        return on_log_scale(interval(range(len(once)), log_ratio))
    except NotReachedError:
        return None


def growth(
    sizes: Sequence[Sequence[Curves]], positions: Sequence[float], read: Read
) -> Interval | None:
    """How many times a measure grows when the game gets ten times bigger."""
    counts = {len(seeds) for seeds in sizes}
    if len(counts) != 1:
        raise ValueError("every size needs the same number of seeds")
    places = np.log10(np.array(positions, dtype=float))

    def slope(chosen: Sequence[int]) -> float:
        logs = [_log(read(average([seeds[i] for i in chosen]))) for seeds in sizes]
        return float(np.polyfit(places, logs, 1)[0])

    try:
        return on_log_scale(interval(range(counts.pop()), slope))
    except NotReachedError:
        return None
