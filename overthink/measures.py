"""The measures in PLAN.md, computed from one bot's results.

`Curves` holds one seed of one game: the loss at each training level, and the loss after
thinking at each level and budget.
"""

import math
from typing import NamedTuple

WEAK_SHARE = 0.25  # a weak bot loses at most this share of what random play loses


class Curves(NamedTuple):
    """Results for one trained bot and one kind of thinking."""

    levels: tuple[float, ...]
    budgets: tuple[int, ...]
    random_play_loss: float
    trained: tuple[float, ...]
    thinking: tuple[tuple[float, ...], ...]  # [level][budget]
    positions_per_level: float  # training positions in one unit of `levels`
    positions_per_hand: tuple[tuple[float, ...], ...]  # [level][budget]


def _column(curves: Curves, budget: int) -> int:
    if budget not in curves.budgets:
        raise ValueError(f"budget {budget} was not run; have {curves.budgets}")
    return curves.budgets.index(budget)


def training_to_match(curves: Curves, target: float) -> float | None:
    """The least training that alone brings the loss to `target`.

    Read off straight lines between levels on a log-log plot. The curve can wobble, so this
    is the first time it gets there. None means more training than we ran.
    """
    levels, losses = curves.levels, curves.trained
    if losses[0] <= target:
        return float(levels[0])
    for index in range(1, len(levels)):
        before, after = losses[index - 1], losses[index]
        if after <= target:
            share = math.log(before / target) / math.log(before / after)
            return levels[index - 1] * (levels[index] / levels[index - 1]) ** share
    return None


def weak_level(curves: Curves) -> int | None:
    """Position in `levels` of the first bot that counts as weak rather than random."""
    limit = WEAK_SHARE * curves.random_play_loss
    return next((i for i, loss in enumerate(curves.trained) if loss <= limit), None)


def worth(curves: Curves, level: int, budget: int) -> float | None:
    """Training that would match the thinking bot, divided by the training it had."""
    needed = training_to_match(curves, curves.thinking[level][_column(curves, budget)])
    return None if needed is None else needed / curves.levels[level]


def best_break_even_hands(curves: Curves, level: int) -> tuple[float, int | None]:
    """The most hands over which thinking stays the cheaper choice, and at which budget."""
    best: tuple[float, int | None] = (0.0, None)
    for column, budget in enumerate(curves.budgets):
        needed = training_to_match(curves, curves.thinking[level][column])
        if needed is None:
            continue
        extra = (needed - curves.levels[level]) * curves.positions_per_level
        hands = extra / curves.positions_per_hand[level][column]
        if hands > best[0]:
            best = (hands, budget)
    return best


def ratios(curves: Curves, budget: int) -> list[float]:
    """Loss with thinking divided by loss without it, at each training level."""
    column = _column(curves, budget)
    return [t[column] / u for t, u in zip(curves.thinking, curves.trained, strict=True)]
