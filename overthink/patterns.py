"""Two patterns in the poker results. A second reviewer saw them after the locked games opened.

- Resolving stops helping after about 0.8 passes of training for each step of thinking.
- With simple thinking before every move, a weak bot does best with 8 to 32 steps. With 1,024 it
  is worse off than without any thinking.
Nobody predicted them, so they need a test on decks that nobody has run yet: see guesses.py.
"""

from typing import NamedTuple

from overthink.intervals import Interval
from overthink.measures import (
    LONG_BUDGET,
    WEAK_SHARE,
    Bot,
    Curves,
    Read,
    bot_at,
    ratio,
    stopping_level,
    worth,
)
from overthink.tables import Group, measure

RATE = 0.8  # passes of training for each step of thinking
RATE_WITHIN = 1.5  # the factor by which the rate may be off
RATE_KIND = "resolving"
RATE_STEPS = (16, 32, 64, 128, 256, 512, 1024)

FEW_STEPS = (8, 16, 32)  # where weak bots do best
MANY_STEPS = 1024
MORE_HURTS_KIND, MORE_HURTS_TIMING = "simple", "every_move"


class Rate(NamedTuple):
    """Passes of training for each step, where thinking stops helping. None: there is no such
    point. The interval can be missing even if the middle value exists."""

    middle: float | None
    interval: Interval | None

    @property
    def near(self) -> bool:
        return near_the_rate(self.middle)

    @property
    def wholly_near(self) -> bool:
        """Whether the whole 95% interval is close enough too."""
        ends = self.interval
        return self.near and ends is not None and all(map(near_the_rate, (ends.low, ends.high)))


def passes_per_step(steps: int) -> Read:
    """The training after which thinking stops helping, for each step of thinking."""

    def read(curves: Curves) -> float | None:
        level = stopping_level(steps)(curves)
        return None if level is None else level / steps

    return read


def near_the_rate(value: float | None) -> bool:
    """Whether a rate is close enough to 0.8. One that does not exist is not."""
    return value is not None and max(value / RATE, RATE / value) <= RATE_WITHIN


def rate_of(group: Group, steps: int) -> Rate:
    read = passes_per_step(steps)
    return Rate(read(group.typical), measure(group, read))


def _weak_bot(curves: Curves) -> Bot:
    bot = bot_at(curves, WEAK_SHARE)
    if bot is None:
        raise ValueError("no bot is weak enough")
    return bot


def worths(curves: Curves) -> dict[int, float | None]:
    """What each number of steps is worth to a weak bot, as a multiple of its training."""
    bot = _weak_bot(curves)
    return {steps: worth(curves, bot, steps) for steps in bot.thinking if steps != LONG_BUDGET}


def best_steps(curves: Curves) -> int:
    """The number of steps after which a weak bot loses the least."""
    bot = _weak_bot(curves)
    losses = {steps: loss for steps, loss in bot.thinking.items() if steps != LONG_BUDGET}
    return min(losses, key=losses.__getitem__)


def weak_ratio(steps: int) -> Read:
    """A weak bot's loss with thinking, divided by its loss without. Above 1, thinking hurts."""
    return lambda curves: ratio(_weak_bot(curves), steps)


def more_steps_hurt(curves: Curves) -> bool:
    """Whether a few steps are best for a weak bot, and many are worse than none."""
    many = weak_ratio(MANY_STEPS)(curves)
    return best_steps(curves) in FEW_STEPS and many is not None and many > 1
