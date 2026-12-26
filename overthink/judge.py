"""Counts which of the three guesses are right. The rules are pushed together with the guesses.

Every guess has many parts: 40 numbers, 70 rates and 5 decks. A part is right if its middle value
is, the way the frozen code of the plan judges. `wholly` also asks for its whole 95% interval.
"""

from collections.abc import Callable, Iterable, Mapping
from typing import NamedTuple, Protocol

from overthink.answers import BUDGET, CLOSE, SAFE_CLOSE
from overthink.guesses import HOLDS, NAMES, RIVALS, SAFE, TIMINGS
from overthink.intervals import Interval
from overthink.measures import Read, stopping_level, weak_hands, weak_worth
from overthink.patterns import (
    MANY_STEPS,
    MORE_HURTS_KIND,
    MORE_HURTS_TIMING,
    RATE_KIND,
    RATE_STEPS,
    Rate,
    best_steps,
    more_steps_hurt,
    rate_of,
    weak_ratio,
)
from overthink.tables import Group, measure

STOP, ONCE = "stopping_point", "once"
READS: dict[str, Read] = {  # as in the frozen code of tests 6 and 9
    STOP: stopping_level(BUDGET),
    "worth": weak_worth(BUDGET),
    "break_even_hands": weak_hands,
    SAFE: weak_worth(BUDGET),
}

Load = Callable[[str, str, str], Group]  # game, kind and timing
Many = Callable[[str], Group]  # the 200 more starts of one game


class Part(Protocol):
    @property
    def right(self) -> bool: ...

    @property
    def wholly(self) -> bool: ...


class Count(NamedTuple):
    """How many parts of a guess are right."""

    right: int
    asked: int

    @property
    def holds(self) -> bool:
        if not self.asked:
            raise ValueError("nothing was asked")
        return self.right >= HOLDS * self.asked


class Number(NamedTuple):
    """One number of guess (a), and the truth. None: the real number does not exist."""

    game: str
    name: str
    timing: str
    guess: float
    real: float | None
    interval: Interval | None
    copy: float | None  # what copying the nearest smaller deck would have said

    @property
    def right(self) -> bool:
        return number_is_right(self.name, self.guess, self.real)

    @property
    def wholly(self) -> bool:
        ends = (self.interval.low, self.interval.high) if self.interval else (None,)
        return self.right and all(number_is_right(self.name, self.guess, end) for end in ends)

    @property
    def copy_right(self) -> bool:
        return self.copy is not None and number_is_right(self.name, self.copy, self.real)


class Speed(NamedTuple):
    """One rate of guess (b)."""

    game: str
    timing: str
    steps: int
    rate: Rate

    @property
    def right(self) -> bool:
        return self.rate.near

    @property
    def wholly(self) -> bool:
        return self.rate.wholly_near


class Deck(NamedTuple):
    """One deck of guess (c)."""

    game: str
    best: int  # number of steps
    right: bool
    many: Interval | None  # loss with many steps, divided by loss without thinking

    @property
    def wholly(self) -> bool:
        """Only about the many steps: which number of steps is best has no interval."""
        return self.right and self.many is not None and self.many.low > 1


def number_is_right(name: str, guess: float, truth: float | None) -> bool:
    """Whether one guessed number is within the plan's factor of the truth."""
    if truth is None or truth <= 0 or guess <= 0:
        return False
    return max(guess / truth, truth / guess) <= (SAFE_CLOSE if name == SAFE else CLOSE)


def group_for(load: Load, many: Many, game: str, name: str, timing: str) -> Group:
    """The results that one number is read from."""
    if (name, timing) == (STOP, ONCE):
        return many(game)
    return load(game, RATE_KIND if name == SAFE else "simple", timing)


def first_guess(
    numbers: Mapping, new: Load, many: Many, old: Load, rivals: Mapping[int, int] = RIVALS
) -> list[Number]:
    """(a): every number that the curves predict for the new decks."""
    found = []
    for game, by_timing in numbers["a"].items():
        rival = f"leduc-{rivals[int(game.removeprefix('leduc-'))]}"
        for name in NAMES:
            for timing in TIMINGS:
                read, group = READS[name], group_for(new, many, game, name, timing)
                copy = read(group_for(old, many, rival, name, timing).typical)
                real, ends = read(group.typical), measure(group, read)
                guess = by_timing[timing][name]
                found.append(Number(game, name, timing, guess, real, ends, copy))
    return found


def second_guess(load: Load, games: Iterable[str]) -> list[Speed]:
    """(b): the rate for every deck, timing and number of steps."""
    return [
        Speed(game, timing, steps, rate_of(load(game, RATE_KIND, timing), steps))
        for game in games
        for timing in TIMINGS
        for steps in RATE_STEPS
    ]


def third_guess(load: Load, games: Iterable[str]) -> list[Deck]:
    """(c): whether a few steps are best and many are worse than none, for every deck."""
    found = []
    for game in games:
        group = load(game, MORE_HURTS_KIND, MORE_HURTS_TIMING)
        many = measure(group, weak_ratio(MANY_STEPS))
        typical = group.typical
        found.append(Deck(game, best_steps(typical), more_steps_hurt(typical), many))
    return found


def count(parts: Iterable[Part]) -> Count:
    """How many are right, by their middle values."""
    right = [part.right for part in parts]
    return Count(sum(right), len(right))


def count_wholly(parts: Iterable[Part]) -> Count:
    """How many are right with their whole 95% interval."""
    right = [part.wholly for part in parts]
    return Count(sum(right), len(right))
