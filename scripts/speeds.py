"""Why does safe thinking have to keep up with training? That would explain pattern (b).

Pattern (b) says that resolving stops helping after about the same number of training passes for
each step. Suppose that the loss after T passes is a * T^(-p). Suppose that thinking for N steps
leaves a share r of it, plus an error of its own, c * N^(-q). Then thinking stops helping where
    T = ((1 - r) * a / c)^(1/p) * N^(q/p).
So T grows like N^(q/p) if r is below 1 and the same for every bot, and in proportion to N if
training and thinking also get better equally fast (p = q).

Here a and p come from the losses without thinking. The numbers r, c and q are fitted together, to
all losses with resolving in the same span of passes and steps. An earlier version took q from the
whole loss after thinking, which also holds the share r. A strict reviewer of the paper found that
this is not the q of the formula. I looked at all of this after the fact, so it describes and does
not test.

Usage: ./run python scripts/speeds.py    (under a minute, after scripts/new_decks.py)
Reads results/runs, results/new_decks/runs and results/locked_checks.json. Writes
results/speeds.json and results/speeds.md.
"""

import json
import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from functools import cache
from statistics import mean
from typing import NamedTuple

import numpy as np
from scipy.optimize import least_squares

from overthink.intervals import Interval
from overthink.measures import WEAK_SHARE, Curves, Read, bot_at, ratio, stopping_level
from overthink.patterns import MANY_STEPS, RATE_KIND, RATE_STEPS
from overthink.tables import (
    RESULTS,
    WAYS,
    Group,
    game_words,
    measure,
    number,
    save,
    show,
    table,
)
from scripts.figures import games, load

FIRST, LAST = RATE_STEPS[0], RATE_STEPS[-1]  # the same span for passes and for steps
ENOUGH = 5  # numbers of steps with a stopping point, to say how it grows
LONG_SOLVES = "locked_checks"  # the report with the longest solves in Goofspiel with 5 cards
NEARLY_ALL = 0.02  # a share this close to 1 means that there is almost nothing to gain
STRENGTHS = (WEAK_SHARE, 0.05, 0.01)  # weak and better bots, by the share of random play's loss
START_SHARE, START_POWER = 0.7, 1.5  # where the search for r and q begins
FAMILIES = {
    "leduc": "Leduc",
    "liars_dice": "Liar's Dice",
    "goofspiel-4": "Goofspiel, 4 cards",
    "goofspiel-5": "Goofspiel, 5 cards",
}

Load = Callable[[str, str, str], Group]


class Fit(NamedTuple):
    """Loss with resolving = share * loss without it + error * steps^(-power)."""

    share: float  # r
    error: float  # c
    power: float  # q
    off: float  # factor by which this misses a loss, on average


class Speeds(NamedTuple):
    """One game and timing."""

    training: Interval  # p
    solving: Interval  # q
    kept: Interval  # r
    expected: Interval  # q / p: how the stopping point grows with the steps, by the formula
    growth: Interval  # how it really grows
    agreement: Interval  # the real growth divided by the expected one
    left: tuple[Interval, ...]  # the share left after the most steps, for bots of the STRENGTHS
    losses_off: float  # factor by which the formula misses a loss, on average
    stops_off: float  # and a stopping point


def slope(places: Sequence[float], values: Sequence[float]) -> float:
    """The power b in values = a * places^b."""
    return power_law(places, values)[1]


def power_law(places: Sequence[float], values: Sequence[float]) -> tuple[float, float]:
    """The numbers a and b in values = a * places^b."""
    b, log_a = np.polyfit(np.log(places), np.log(values), 1)
    return math.exp(log_a), float(b)


def in_span(curves: Curves) -> list[int]:
    """The places of the training levels that are fitted."""
    return [place for place, level in enumerate(curves.levels) if FIRST <= level <= LAST]


def training_curve(curves: Curves) -> tuple[float, float]:
    """The numbers a and p of the formula."""
    places = in_span(curves)
    a, power = power_law([curves.levels[i] for i in places], [curves.trained[i] for i in places])
    return a, -power


def of_training(curves: Curves) -> float:
    return training_curve(curves)[1]


def after_resolving(curves: Curves, place: int) -> list[float]:
    """Losses of one bot for each of the RATE_STEPS."""
    row = [curves.thinking[place][curves.budgets.index(steps)] for steps in RATE_STEPS]
    found = [loss for loss in row if loss is not None]
    if len(found) < len(row):
        raise ValueError(f"not all numbers of steps were run after {curves.levels[place]} passes")
    return found


@cache
def fit(curves: Curves) -> Fit:
    """The numbers r, c and q of the formula, by least squares on logs over all cells."""
    places, steps = in_span(curves), np.array(RATE_STEPS, float)
    trained = np.array([[curves.trained[place]] for place in places])
    after = np.array([after_resolving(curves, place) for place in places])

    def misses(values: np.ndarray) -> np.ndarray:
        share, error, power = math.exp(values[0]), math.exp(values[1]), values[2]
        return np.log((share * trained + error * steps**-power) / after).ravel()

    first_error = math.log(after[-1, 0]) + START_POWER * math.log(FIRST)
    found = least_squares(misses, (math.log(START_SHARE), first_error, START_POWER))
    if not found.success:
        raise ValueError(f"no fit: {found.message}")
    share, error, power = found.x
    off = math.exp(float(np.abs(misses(found.x)).mean()))
    return Fit(math.exp(share), math.exp(error), float(power), off)


def of_solving(curves: Curves) -> float:
    return fit(curves).power


def kept_share(curves: Curves) -> float:
    return fit(curves).share


def expected_growth(curves: Curves) -> float:
    return of_solving(curves) / of_training(curves)


def real_growth(curves: Curves) -> float | None:
    """How the stopping point grows: 1 means in proportion to the steps."""
    stops = [(steps, stopping_level(steps)(curves)) for steps in RATE_STEPS]
    found = [(steps, level) for steps, level in stops if level is not None]
    return slope(*zip(*found, strict=True)) if len(found) >= ENOUGH else None


def agreement(curves: Curves) -> float | None:
    real = real_growth(curves)
    return real / expected_growth(curves) if real else None


def formula_stop(curves: Curves, steps: int) -> float:
    """Where thinking stops helping by the formula."""
    (a, p), found = training_curve(curves), fit(curves)
    if found.share >= 1:
        raise ValueError("by this formula thinking never helps")
    level: float = ((1 - found.share) * a / found.error) ** (1 / p) * steps ** (found.power / p)
    return level


def stops_off(curves: Curves) -> float:
    """The factor by which the formula misses a stopping point, on average."""
    pairs = [(formula_stop(curves, steps), stopping_level(steps)(curves)) for steps in RATE_STEPS]
    return math.exp(mean(abs(math.log(guess / real)) for guess, real in pairs if real))


def left_at(share: float) -> Read:
    """The share of the loss that is left after the most steps, for a bot of this strength."""

    def read(curves: Curves) -> float | None:
        bot = bot_at(curves, share)
        return ratio(bot, MANY_STEPS) if bot else None

    return read


def speeds_of(load: Load, game: str, timing: str) -> Speeds:
    group = load(game, RATE_KIND, timing)
    reads = (
        of_training,
        of_solving,
        kept_share,
        expected_growth,
        real_growth,
        agreement,
        *map(left_at, STRENGTHS),
    )
    found = [one for read in reads if (one := measure(group, read)) is not None]
    if len(found) < len(reads):
        raise ValueError(f"{game} has no speed")
    training, solving, kept, expected, growth, agrees, *left = found
    return Speeds(
        training,
        solving,
        kept,
        expected,
        growth,
        agrees,
        tuple(left),
        losses_off=fit(group.typical).off,
        stops_off=stops_off(group.typical),
    )


def span(values: Iterable[float]) -> str:
    """From the lowest to the highest value."""
    some = sorted(values)
    return f"{number(some[0])} to {number(some[-1])}"


def family(found: Mapping[str, Mapping[str, Speeds]], name: str) -> list[Speeds]:
    return [one for game, row in found.items() if game.startswith(name) for one in row.values()]


def words_for(some: Sequence[Speeds]) -> str:
    """One family of games in some sentences."""

    def of(name: str) -> str:
        return span(getattr(one, name).centre for one in some)

    holds = sum(one.agreement.low <= 1 <= one.agreement.high for one in some)
    return (
        f"p is {of('training')}, q is {of('solving')}, and r is {of('kept')}. So the formula "
        f"expects the stopping point to grow with a power of {of('expected')}. It really grows "
        f"with {of('growth')}. In {holds} of {len(some)} cases the interval allows that both are "
        f"the same. The formula misses a loss by a factor of "
        f"{span(one.losses_off for one in some)} on average, and a stopping point by "
        f"{span(one.stops_off for one in some)}. After {MANY_STEPS:,} steps, the share that is "
        f"left was measured as {span(left.centre for one in some for left in one.left)}."
    )


def left_in_the_end(longer: Sequence[Mapping]) -> tuple[int, list[float]]:
    """Goofspiel with 5 cards, thinking once: the longest resolving that anyone ran there, for a
    few bots of results/locked_checks.json, and the shares of the loss that it leaves."""
    rows = [one["ratios"] for one in longer if one["kind"] == RATE_KIND]
    steps = max(int(key) for row in rows for key in row)
    left = sorted(row[str(steps)] for row in rows)
    if not 1 - NEARLY_ALL < left[0] <= left[-1] < 1 + NEARLY_ALL:
        raise ValueError("the longest solves no longer say that there is almost nothing to gain")
    return steps, left


def heads() -> list[str]:
    return [
        "Game",
        "Thinking",
        "Training: p",
        "Thinking: q",
        "Share kept: r",
        "Growth by the formula: q/p",
        "Real growth",
        "Real ÷ formula",
        *(f"Measured share left, bot at {share:.0%}" for share in STRENGTHS),
        "Losses missed by a factor of",
        "Stopping points missed by a factor of",
    ]


def report(found: Mapping[str, Mapping[str, Speeds]]) -> list[str]:
    longer = json.loads((RESULTS / f"{LONG_SOLVES}.json").read_text())["longer"]
    longest, end = left_in_the_end(longer)
    rows = [
        [
            game_words(game),
            WAYS[timing],
            *(show(value) for value in one[:6]),
            *map(show, one.left),
            number(one.losses_off),
            number(one.stops_off),
        ]
        for game, by_timing in found.items()
        for timing, one in by_timing.items()
    ]
    return [
        "# Why does safe thinking have to keep up with training?",
        "Made by `scripts/speeds.py`. A simple formula: T passes of training leave a loss of "
        "a ÷ T^p. Resolving for N steps leaves a share r of that, and adds an error of its own, "
        "c ÷ N^q. Then resolving stops helping at a training that grows like N^(q/p). If p and q "
        "are the same, twice the steps work for twice the training. The numbers a and p are fitted "
        f"to the losses without thinking, after {FIRST} to {LAST:,} passes. The numbers r, c and q "
        f"are fitted together to all losses with resolving after these passes, with {FIRST} to "
        f"{LAST:,} steps. 20 random starts, 95% intervals in brackets. I looked at this after the "
        "fact, so it describes and does not test.",
        "**Does the formula describe the games?**",
        *(
            f"- **{words}:** {words_for(family(found, name))}"
            for name, words in FAMILIES.items()
            if family(found, name)
        ),
        "In Leduc it is close, but not exact. In Goofspiel with 5 cards, thinking once, it fails, "
        "because there is almost nothing to gain. The better the bot, the more steps it needs to "
        f"do no harm, and even {longest:,} steps leave {span(end)} of the loss "
        f"([{LONG_SOLVES}.md]({LONG_SOLVES}.md), {len(end)} bots of one random start). So small "
        "errors decide where thinking stops helping.",
        table(heads(), rows),
    ]


def content_of(found: Mapping[str, Mapping[str, Speeds]]) -> dict:
    return {
        game: {
            timing: {
                **{name: getattr(one, name)._asdict() for name in Speeds._fields[:6]},
                "left": {
                    str(share): left._asdict()
                    for share, left in zip(STRENGTHS, one.left, strict=True)
                },
                "losses_off": one.losses_off,
                "stops_off": one.stops_off,
            }
            for timing, one in by_timing.items()
        }
        for game, by_timing in found.items()
    }


def in_order(names: Sequence[str]) -> list[str]:
    """Poker decks by size, the new ones among the known, then the other games."""
    poker = [name for name in names if name.startswith("leduc")]
    others = [name for name in names if name not in poker]
    return [*sorted(poker, key=lambda name: int(name.removeprefix("leduc-"))), *others]


def main(names: Sequence[str] | None = None) -> int:
    chosen = in_order(names or games())
    found = {game: {timing: speeds_of(load, game, timing) for timing in WAYS} for game in chosen}
    print(save("speeds", content_of(found), report(found)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
