"""Do the two poker patterns hold when the bots start or train in another way?

Patterns (b) and (c) of GUESSES.md are about full passes of CFR+ from 20 random starts. Here the
same two questions are asked for
- the usual start of CFR+, where every move is equally likely in the first pass. The plan promised
  to report it. It has no luck in it, so there is one run for each deck and no interval.
- sampled passes and small neural networks, in the five decks that were run with them.
A strict reviewer of the paper asked for this after the results were in. So it describes, and does
not test.

Usage: ./run python scripts/other_training.py    (some seconds, after scripts/new_decks.py)
Reads results/runs and results/new_decks/runs. Writes results/other_training.json and .md.
"""

import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from statistics import mean
from typing import NamedTuple

from overthink.intervals import Interval
from overthink.last_call import FEW
from overthink.measures import Curves, stop
from overthink.new_decks import RUNS as NEW_RUNS
from overthink.patterns import (
    MANY_STEPS,
    MORE_HURTS_KIND,
    MORE_HURTS_TIMING,
    RATE,
    RATE_KIND,
    RATE_STEPS,
    RATE_WITHIN,
    best_steps,
    more_steps_hurt,
    near_the_rate,
    weak_ratio,
)
from overthink.runs import EVEN_START, RUNS, Run, read_curves
from overthink.sweep import open_game
from overthink.tables import (
    WAYS,
    Group,
    game_words,
    load_group,
    measure,
    number,
    save,
    show,
    table,
)
from scripts.figures import games, is_new

ROOT = Path(__file__).resolve().parent.parent
KINDS = {"sampled": "sampled passes", "network": "small neural networks"}
ALWAYS, NEVER = "always helps", "never helps"  # there is no training where resolving stops helping
Rates = dict[int, float | str]


class Turn(NamedTuple):
    """What simple thinking before every move does to a weak bot."""

    best: int  # number of steps
    few: Interval | float | None  # loss with a few steps, divided by loss without thinking
    many: Interval | float | None  # the same with many steps
    turns: bool  # a few steps help and are best, and many are worse than none


def folder_of(game: str) -> Path:
    return ROOT / (NEW_RUNS if is_new(game) else RUNS)


def decks() -> list[str]:
    """All poker decks that were run with full passes, by size."""
    found = [game for game in games() if game.startswith("leduc")]
    return sorted(found, key=lambda game: int(game.removeprefix("leduc-")))


def usual_start(content: Mapping, timing: str) -> Curves:
    """The run from the usual start. The plan's own reader leaves it out of every average."""
    place, timed = content["seeds"].index(EVEN_START), content["timings"][timing]
    alone = {
        **content,
        "seeds": [EVEN_START + 1],
        "loss_trained": [content["loss_trained"][place]],
        "timings": {timing: {key: [timed[key][place]] for key in ("loss", "positions_per_hand")}},
    }
    return read_curves(alone, timing)[0]


def load_usual(game: str, kind: str, timing: str) -> Curves:
    path = folder_of(game) / Run(game, "full", kind).path
    return usual_start(json.loads(path.read_text()), timing)


def rates(curves: Curves, positions_per_pass: float) -> Rates:
    """Training after which resolving stops helping, for each step, counted in full passes."""

    def rate(steps: int) -> float | str:
        found = stop(curves, steps)
        if found is None:
            return ALWAYS
        if found.hurt_from_the_start:
            return NEVER
        return found.level * curves.positions_per_level / positions_per_pass / steps

    return {steps: rate(steps) for steps in RATE_STEPS}


def pass_of(game: str) -> float:
    """Positions that one full pass visits."""
    return 2.0 * open_game("leduc", int(game.removeprefix("leduc-"))).positions


def turns(curves: Curves) -> bool:
    """Pattern (c), and a few steps must also help. GUESSES.md forgot to ask for that, but after
    full passes it is true in every deck."""
    few = weak_ratio(FEW)(curves)
    return few is not None and few < 1 and more_steps_hurt(curves)


def turn_of_group(group: Group) -> Turn:
    few, many = (measure(group, weak_ratio(steps)) for steps in (FEW, MANY_STEPS))
    return Turn(best_steps(group.typical), few, many, turns(group.typical))


def turn_of_run(curves: Curves) -> Turn:
    few, many = (weak_ratio(steps)(curves) for steps in (FEW, MANY_STEPS))
    return Turn(best_steps(curves), few, many, turns(curves))


def geometric(values: Sequence[float]) -> float:
    return math.exp(mean(map(math.log, values)))


class Compared(NamedTuple):
    """The usual start next to the random starts, wherever both have a rate."""

    usual: float  # average rate
    random: float
    higher: int  # cells where the usual start has the higher rate
    cells: int


def compare(usual: Mapping[str, Mapping[str, Rates]], random: Mapping) -> Compared:
    pairs = [
        (one, other)
        for game, by_timing in usual.items()
        for timing, row in by_timing.items()
        for steps, one in row.items()
        if isinstance(one, float) and isinstance(other := random[game][timing][steps], float)
    ]
    ones, others = zip(*pairs, strict=True)
    higher = sum(one > other for one, other in pairs)
    return Compared(geometric(ones), geometric(others), higher, len(pairs))


def flat(found: Mapping[str, Mapping[str, Rates]]) -> list[float | str]:
    return [rate for row in found.values() for some in row.values() for rate in some.values()]


def new_decks_of(found: Mapping[str, Mapping[str, Rates]]) -> dict[str, Mapping[str, Rates]]:
    """Only the five decks that the guesses were tested on."""
    return {game: row for game, row in found.items() if is_new(game)}


def rates_table(found: Mapping[str, Mapping[str, Rates]]) -> str:
    rows = [
        [
            game_words(game),
            WAYS[timing],
            *(rate if isinstance(rate, str) else number(rate) for rate in row.values()),
        ]
        for game, by_timing in found.items()
        for timing, row in by_timing.items()
    ]
    return table(["Game", "Thinking", *(f"{steps:,} steps" for steps in RATE_STEPS)], rows)


def turns_table(found: Mapping[str, Turn]) -> str:
    rows = [
        [
            game_words(game),
            str(one.best),
            show(one.few),
            show(one.many),
            "yes" if one.turns else "no",
        ]
        for game, one in found.items()
    ]
    head = ["Game", "Best number of steps", f"{FEW} steps", f"{MANY_STEPS:,} steps", "Pattern (c)?"]
    return table(head, rows)


def near_count(some: Sequence[float | str]) -> int:
    return sum(isinstance(rate, float) and near_the_rate(rate) for rate in some)


def decks_wholly_near(found: Mapping[str, Mapping[str, Rates]]) -> int:
    """Decks where every rate is close, and none is missing."""
    decks = [flat({game: row}) for game, row in found.items()]
    return sum(near_count(rates) == len(rates) for rates in decks)


def count_words(some: Sequence[float | str]) -> str:
    real = [rate for rate in some if isinstance(rate, float)]
    without = [
        f"In {some.count(words)} cases it {words}, for all the training that we ran."
        for words in (ALWAYS, NEVER)
        if words in some
    ]
    parts = [
        f"{near_count(some)} of {len(some)} rates are within a factor of {RATE_WITHIN} of {RATE}.",
        f"They run from {number(min(real))} to {number(max(real))}." if real else "",
        *without,
    ]
    return " ".join(filter(None, parts))


def new_decks_words(found: Mapping[str, Mapping[str, Rates]]) -> list[str]:
    new = new_decks_of(found)
    some = flat(new)
    if not some:
        return []
    return [
        f"In the new decks alone, {near_count(some)} of {len(some)} rates are that close. Guess "
        "(b) was made and counted with the random starts, so this is not its test. All rates of a "
        f"deck are that close in {decks_wholly_near(new)} of {len(new)} new decks, and in "
        f"{decks_wholly_near(found)} of all {len(found)}."
    ]


class Found(NamedTuple):
    usual_rates: dict[str, dict[str, Rates]]
    random_rates: dict[str, dict[str, Rates]]
    usual_turns: dict[str, Turn]
    other_rates: dict[str, dict[str, dict[str, Rates]]]  # [kind of training][game][timing]
    other_turns: dict[str, dict[str, Turn]]


def collect(some: Sequence[str], plan: Mapping) -> Found:
    def group(game: str, training: str, kind: str, timing: str) -> Group:
        return load_group(folder_of(game), Run(game, training, kind), timing)

    def ran(training: str) -> list[str]:
        sizes = plan["training"][training]["sizes"]["leduc"]
        return [game for game in some if int(game.removeprefix("leduc-")) in sizes]

    def rates_for(which: Sequence[str], training: str) -> dict[str, dict[str, Rates]]:
        return {
            game: {
                timing: rates(group(game, training, RATE_KIND, timing).typical, pass_of(game))
                for timing in WAYS
            }
            for game in which
        }

    how = (MORE_HURTS_KIND, MORE_HURTS_TIMING)
    return Found(
        usual_rates={
            game: {
                timing: rates(load_usual(game, RATE_KIND, timing), pass_of(game)) for timing in WAYS
            }
            for game in some
        },
        random_rates=rates_for(some, "full"),
        usual_turns={game: turn_of_run(load_usual(game, *how)) for game in some},
        other_rates={training: rates_for(ran(training), training) for training in KINDS},
        other_turns={
            training: {game: turn_of_group(group(game, training, *how)) for game in ran(training)}
            for training in KINDS
        },
    )


def report(found: Found) -> list[str]:
    both = compare(found.usual_rates, found.random_rates)
    turns = found.usual_turns.values()
    parts = [
        "# Do the two poker patterns hold for bots that start or train in another way?",
        "Made by `scripts/other_training.py`. Leduc. The patterns are (b) and (c) of "
        "[GUESSES.md](../GUESSES.md): resolving stops helping after a fixed number of passes for "
        "each step, and simple thinking before every move helps a weak bot with a few steps and "
        f"hurts it with many. Here (c) also asks that {FEW} steps help. A strict AI reviewer of "
        "the paper asked for this after the results were in. So it describes, and does not test.",
        "## The usual start",
        "CFR+ usually begins with every move equally likely. Our 20 random starts begin with "
        "random moves in the first pass, so that we can see how much luck there is. The usual "
        "start is one run for each deck, so it has no interval.",
        f"**The rate is higher: {number(both.usual)} passes per step on average, against "
        f"{number(both.random)} from the random starts.** It is higher in {both.higher} of "
        f"{both.cells} cases. {count_words(flat(found.usual_rates))}",
        *new_decks_words(found.usual_rates),
        rates_table(found.usual_rates),
        f"**Pattern (c) shows in {sum(one.turns for one in turns)} of {len(turns)} decks.** The "
        "loss of a weak bot with thinking, divided by its loss without:",
        turns_table(found.usual_turns),
    ]
    for training, words in KINDS.items():
        some = found.other_turns[training]
        hurt = sum(one.turns for one in some.values())
        parts += [
            f"## After {words}",
            f"**Pattern (c) shows in {hurt} of {len(some)} decks.** 95% intervals in brackets:",
            turns_table(some),
            "**Pattern (b).** Training is counted in positions, as so many full passes. "
            f"{count_words(flat(found.other_rates[training]))}",
            rates_table(found.other_rates[training]),
        ]
    return parts


def as_json(value: object) -> object:
    """Intervals and turns as plain dictionaries, and whole numbers of steps as words."""
    if isinstance(value, Interval | Turn):
        return {key: as_json(one) for key, one in value._asdict().items()}
    if isinstance(value, Mapping):
        return {str(key): as_json(one) for key, one in value.items()}
    return value


def content_of(found: Found) -> dict:
    return {
        **{name: as_json(one) for name, one in found._asdict().items()},
        "compared": compare(found.usual_rates, found.random_rates)._asdict(),
        "near": {
            "usual": near_count(flat(found.usual_rates)),
            "usual_new": near_count(flat(new_decks_of(found.usual_rates))),
            "usual_decks": decks_wholly_near(found.usual_rates),
            "usual_new_decks": decks_wholly_near(new_decks_of(found.usual_rates)),
            **{training: near_count(flat(some)) for training, some in found.other_rates.items()},
        },
    }


def main(some: Sequence[str] | None = None) -> int:
    plan = json.loads((ROOT / "plan.json").read_text())
    found = collect(some or decks(), plan)
    print(save("other_training", content_of(found), report(found)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
