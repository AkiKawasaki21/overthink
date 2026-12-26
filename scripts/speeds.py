"""Why does safe thinking have to keep up with training? That would explain pattern (b).

Pattern (b) says that resolving stops helping after about the same number of training passes for
each step. Suppose that the loss after T passes is a * T^(-p). Suppose that thinking for N steps
leaves a share r of it, plus an error of its own, c * N^(-q). Then thinking stops helping where
    T = ((1 - r) * a / c)^(1/p) * N^(q/p).
So T grows in proportion to N if two things are true: training and thinking get better equally fast
(p = q), and even perfect thinking would take away a fixed share of the loss (r stays the same, and
below 1). This measures p, q, r, and how T really grows. A strict reviewer pointed out the second
condition. I looked at this after the fact, so it describes and does not test.

Usage: ./run python scripts/speeds.py    (some seconds, after scripts/new_decks.py)
Reads results/runs and results/new_decks/runs. Writes results/speeds.json and results/speeds.md.
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import NamedTuple

import numpy as np

from overthink.intervals import Interval
from overthink.measures import WEAK_SHARE, Curves, Read, bot_at, ratio, stopping_level
from overthink.patterns import MANY_STEPS, RATE_KIND, RATE_STEPS
from overthink.tables import WAYS, Group, game_words, measure, number, save, show, table
from scripts.figures import games, load

FIRST, LAST = RATE_STEPS[0], RATE_STEPS[-1]  # the same span for passes and for steps
ENOUGH = 5  # numbers of steps with a stopping point, to say how it grows
BETTER = (0.05, 0.01)  # better bots, by the share of random play's loss. Weak ones have 25%
EXTREME = "goofspiel-5"  # where the pattern breaks most

Load = Callable[[str, str, str], Group]


class Speeds(NamedTuple):
    """One game and timing."""

    training: Interval  # p
    solving: Interval  # q
    left: Interval  # r: the share of a weak bot's loss that is left after the most steps
    growth: Interval  # power with which the stopping point grows with the steps
    left_better: tuple[Interval, ...]  # r once more, for the BETTER bots

    @property
    def expected(self) -> float:
        """The growth that the two speeds alone would give."""
        return self.solving.centre / self.training.centre

    @property
    def shares(self) -> tuple[Interval, ...]:
        """What is left of the loss, from weak to good bots."""
        return (self.left, *self.left_better)


def slope(places: Sequence[float], values: Sequence[float]) -> float:
    """The power b in values = a * places^b."""
    return float(np.polyfit(np.log(places), np.log(values), 1)[0])


def of_training(curves: Curves) -> float:
    pairs = zip(curves.levels, curves.trained, strict=True)
    kept = [(level, loss) for level, loss in pairs if FIRST <= level <= LAST]
    return -slope(*zip(*kept, strict=True))


def of_solving(curves: Curves) -> float:
    """For the bot with the most training, whose own loss is far below what short solves give."""
    after = curves.thinking[curves.levels.index(LAST)]
    losses = [after[curves.budgets.index(steps)] for steps in RATE_STEPS]
    return -slope(RATE_STEPS, [loss for loss in losses if loss is not None])


def of_stopping(curves: Curves) -> float | None:
    """How the stopping point grows: 1 means in proportion to the steps."""
    stops = [(steps, stopping_level(steps)(curves)) for steps in RATE_STEPS]
    found = [(steps, level) for steps, level in stops if level is not None]
    return slope(*zip(*found, strict=True)) if len(found) >= ENOUGH else None


def left_at(share: float) -> Read:
    """The share of the loss that is left after the most steps, for a bot of this strength."""

    def read(curves: Curves) -> float | None:
        bot = bot_at(curves, share)
        return ratio(bot, MANY_STEPS) if bot else None

    return read


def speeds_of(load: Load, game: str, timing: str) -> Speeds:
    group = load(game, RATE_KIND, timing)
    reads = (of_training, of_solving, left_at(WEAK_SHARE), of_stopping, *map(left_at, BETTER))
    found = [one for read in reads if (one := measure(group, read)) is not None]
    if len(found) < len(reads):
        raise ValueError(f"{game} has no speed")
    training, solving, left, growth, *better = found
    return Speeds(training, solving, left, growth, tuple(better))


def span(some: Iterable[Interval]) -> str:
    """From the lowest to the highest middle value."""
    middles = sorted(one.centre for one in some)
    return f"{number(middles[0])} to {number(middles[-1])}"


def family(found: Mapping[str, Mapping[str, Speeds]], name: str) -> list[Speeds]:
    return [one for game, row in found.items() if game.startswith(name) for one in row.values()]


def words_for(some: Sequence[Speeds]) -> str:
    """One family of games in one sentence."""
    return (
        f"training {span(one.training for one in some)}, thinking "
        f"{span(one.solving for one in some)}, share left "
        f"{span(share for one in some for share in one.shares)}, and "
        f"the stopping point grows with a power of {span(one.growth for one in some)}"
    )


def report(found: Mapping[str, Mapping[str, Speeds]]) -> list[str]:
    rows = [
        [
            game_words(game),
            WAYS[timing],
            show(one.training),
            show(one.solving),
            *map(show, one.shares),
            number(one.expected),
            show(one.growth),
        ]
        for game, by_timing in found.items()
        for timing, one in by_timing.items()
    ]
    heads = [
        "Game",
        "Thinking",
        "Power, training",
        "Power, thinking",
        f"Share of the loss left after {MANY_STEPS:,} steps, weak bot",
        *(f"The same, bot at {share:.0%}" for share in BETTER),
        "Growth that the powers alone would give",
        "Growth of the stopping point",
    ]
    others = [
        f"- **{words}:** {words_for(family(found, name))}."
        for name, words in (("liars_dice", "Liar's Dice"), (EXTREME, game_words(EXTREME)))
        if family(found, name)
    ]
    return [
        "# Why does safe thinking have to keep up with training?",
        "Made by `scripts/speeds.py`. Loss falls like a power of the work. A power of 1 means that "
        "twice the work halves the loss. Training: loss of the bot without thinking, from "
        f"{FIRST} to {LAST:,} passes. Thinking: loss after resolving, from {FIRST} to {LAST:,} "
        f"steps, for the bot with {LAST:,} passes. Share left: loss with resolving divided by loss "
        f"without, for bots at {WEAK_SHARE:.0%} (weak), {BETTER[0]:.0%} and {BETTER[1]:.0%} of "
        "random play's loss. The stopping point is the training after which resolving no longer "
        "helps. If it grows with a power of 1, twice the steps work for twice the training. 20 "
        "random starts, 95% intervals in brackets. I looked at this after the fact, so it "
        "describes and does not test.",
        "**When should it grow in proportion?** If training and thinking get better equally fast, "
        "and if even perfect thinking takes away a fixed share of the loss.",
        "- **Leduc has both, nearly:** " + words_for(family(found, "leduc")) + ".",
        *others,
        "If nearly all of the loss is left, as in Goofspiel with 5 cards, there is little to win, "
        "and longer thinking cannot make up for more training.",
        table(heads, rows),
    ]


def content_of(found: Mapping[str, Mapping[str, Speeds]]) -> dict:
    return {
        game: {
            timing: {
                **{name: getattr(one, name)._asdict() for name in Speeds._fields[:4]},
                "left_better": {
                    str(share): left._asdict()
                    for share, left in zip(BETTER, one.left_better, strict=True)
                },
                "expected": one.expected,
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
