"""What changes if training begins in the usual way?

CFR+ usually begins with every regret at zero, so in the first pass every move is equally likely.
Our 20 starts begin with tiny random regrets instead, which decide only the first pass. The plan
uses them to see how much luck there is, and it promised to report the usual start as well. A strict
reviewer of the paper found that the two are not the same: in Leduc our starts train better bots.
So this puts the usual start next to the average of our starts, for every game. It is a single run
for each game, so it has no interval. Nobody predicted anything here: it describes, and does not
test.

It also asks how many steps a safe solve needs, compared with the passes of training. And it lets
the solver run one thing that nobody had run from the usual start: a bot that keeps its trained
answer at the last fold or call, see results/last_call.md.

Usage: ./run python scripts/usual_start.py    (a minute or two, after scripts/new_decks.py)
Reads results/runs, results/new_decks/runs and results/more_starts. Writes results/usual_start.json
and results/usual_start.md.
"""

import json
import math
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from statistics import mean, median
from typing import NamedTuple

from overthink import last_call, more_starts
from overthink.measures import Curves, stopping_level
from overthink.patterns import MANY_STEPS, RATE_KIND, best_steps, weak_ratio, worths
from overthink.runs import EVEN_START
from overthink.tables import KINDS, WAYS, Group, every_game, game_words, number, save, show, table
from scripts.figures import games, load
from scripts.other_training import load_usual, turns

ROOT = Path(__file__).resolve().parent.parent
NAME = "usual_start"
SETTLED = 8  # passes: from here on the two starts are compared
SOLVED = (16, 32, 64, 128, 256)  # passes: four times as many steps were still run
SAME, TWICE, FOUR, LONGEST = "as many", "twice as many", "four times as many", f"{MANY_STEPS:,}"
LENGTHS: dict[str, Callable[[int], int]] = {  # steps of a solve for a bot with so many passes
    SAME: lambda passes: passes,
    TWICE: lambda passes: 2 * passes,
    FOUR: lambda passes: 4 * passes,
    LONGEST: lambda _: MANY_STEPS,
}
NEARLY = 1.03  # four times as many steps leave at most this much more than the longest solves
EXCEPTION = "leduc-3"  # the one deck where the usual start does not train worse bots


class Blueprints(NamedTuple):
    """The usual start against our starts, without thinking, from SETTLED passes on."""

    lowest: float  # loss of the usual start, divided by the average of our starts
    highest: float
    middle: float
    worse: int  # levels where the usual start loses more than every one of our starts
    levels: int


class Pair(NamedTuple):
    """The same number from the usual start and from the average of our starts."""

    usual: float | None
    ours: float | None


class Nested(NamedTuple):
    """Simple thinking before every move from the usual start: what it is worth to a weak bot."""

    best: int  # number of steps
    best_worth: float
    many_worth: float
    turns: bool


class Stop(NamedTuple):
    """Passes of training after which simple thinking once, with MANY_STEPS, stops helping."""

    usual: float
    ours: float  # from the 200 new starts where there are any, elsewhere from the 20 of the plan
    later: int | None  # how many of the new starts stop at least as late as the usual one
    new: int  # how many new starts there are


class Repair(NamedTuple):
    """From the usual start: loss of a weak bot with simple thinking before every move and
    MANY_STEPS, divided by its loss without thinking."""

    everywhere: float
    kept: float  # the same, but its last fold or call is the trained one


class Solves(NamedTuple):
    """Loss with resolving, divided by the loss without, over many decks and bots."""

    average: float
    lowest: float
    highest: float
    helps: int
    cases: int


def blueprints(ratios: Mapping[float, float], above_all: Sequence[bool]) -> Blueprints:
    values = list(ratios.values())
    return Blueprints(min(values), max(values), median(values), sum(above_all), len(values))


def compare(game: str) -> tuple[dict[float, float], list[bool]]:
    """For each level: the loss of the usual start divided by our average, and whether it is worse
    than every one of our starts."""
    usual, ours = load_usual(game, RATE_KIND, "once"), load(game, RATE_KIND, "once")
    levels = [place for place, level in enumerate(usual.levels) if level >= SETTLED]
    ratios = {usual.levels[i]: usual.trained[i] / ours.typical.trained[i] for i in levels}
    return ratios, [all(usual.trained[i] > one.trained[i] for one in ours.seeds) for i in levels]


def worth_pair(game: str, kind: str, timing: str) -> Pair:
    both = load_usual(game, kind, timing), load(game, kind, timing).typical
    return Pair(*(worths(curves)[MANY_STEPS] for curves in both))


def nested(game: str) -> Nested:
    curves = load_usual(game, "simple", "every_move")
    found, best = worths(curves), best_steps(curves)
    top, many = found[best], found[MANY_STEPS]
    if top is None or many is None:
        raise ValueError(f"{game}: the worth of thinking was not measured")
    return Nested(best, top, many, turns(curves))


def ranks_of(game: str) -> int:
    return int(game.removeprefix("leduc-"))


def stop_of(game: str) -> Stop:
    read, folder = stopping_level(MANY_STEPS), ROOT / more_starts.FOLDER
    has_more = more_starts.deck_path(folder, ranks_of(game)).exists()
    new = more_starts.load_deck(folder, ranks_of(game)) if has_more else []
    ours = Group(new) if new else load(game, "simple", "once")
    usual, middle = read(load_usual(game, "simple", "once")), read(ours.typical)
    singles = [level for one in new if (level := read(one)) is not None]
    if usual is None or middle is None or len(singles) < len(new):
        raise ValueError(f"{game}: simple thinking once never stops helping some bot")
    later = sum(level >= usual for level in singles) if new else None
    return Stop(usual, middle, later, len(new))


def repair(game: str) -> Repair:
    """Runs the solver: one bot from the usual start, with the code of guess (d)."""
    start = last_call.run_start(ranks_of(game), EVEN_START)
    groups, read = last_call.groups(ranks_of(game), [start]), weak_ratio(MANY_STEPS)
    everywhere, kept = (read(groups[where].typical) for where in ("nowhere", last_call.LAST_CALL))
    if everywhere is None or kept is None:
        raise ValueError(f"{game}: no weak bot from the usual start")
    return Repair(everywhere, kept)


def after(curves: Curves, length: Callable[[int], int]) -> list[float]:
    """Loss with resolving divided by the loss without, for bots with SOLVED passes of training. The
    length of a solve depends on the passes."""
    found = []
    for passes in SOLVED:
        steps = length(passes)
        loss = curves.thinking[curves.levels.index(passes)][curves.budgets.index(steps)]
        if loss is None:
            raise ValueError(f"{steps} steps were not run after {passes} passes")
        found.append(loss / curves.trained[curves.levels.index(passes)])
    return found


def solves(ratios: Sequence[float]) -> Solves:
    average = math.exp(mean(map(math.log, ratios)))
    helps = sum(ratio < 1 for ratio in ratios)
    return Solves(average, min(ratios), max(ratios), helps, len(ratios))


def solves_of(decks: Sequence[str], read: Callable[[str, str, str], Curves]) -> dict[str, Solves]:
    """All decks and both timings together, for each length of a solve."""
    runs = [read(game, RATE_KIND, timing) for game in decks for timing in WAYS]
    return {
        name: solves([ratio for curves in runs for ratio in after(curves, length)])
        for name, length in LENGTHS.items()
    }


class Found(NamedTuple):
    blueprints: dict[str, Blueprints]
    poker: Blueprints  # all decks but the smallest together
    worths: dict[str, dict[str, dict[str, Pair]]]  # [game][kind][timing]
    nested: dict[str, Nested]
    stops: dict[str, Stop]  # poker decks only
    repairs: dict[str, Repair]  # poker decks only
    solves: dict[str, dict[str, Solves]]  # [usual or ours][length], poker decks only
    elsewhere: dict[str, dict[str, Solves]]  # the same in the other games


def is_poker(game: str) -> bool:
    return game.startswith("leduc")


def timings_of(kind: str, plan: Mapping) -> list[str]:
    """Once, before every move, or both."""
    return [timing for timing in WAYS if timing in plan["thinking"][kind]]


def collect(names: Sequence[str], plan: Mapping) -> Found:
    compared, planned = {game: compare(game) for game in names}, every_game(plan)
    decks = [game for game in names if is_poker(game)]
    others = [game for game in names if game not in decks]
    rest = [compared[game] for game in decks if game != EXCEPTION]
    together = blueprints(
        dict(enumerate(ratio for ratios, _ in rest for ratio in ratios.values())),
        [worse for _, some in rest for worse in some],
    )

    def kinds_of(game: str) -> Sequence[str]:
        """Only simple thinking and resolving were run in the new decks."""
        return list(KINDS) if game in planned else ("simple", RATE_KIND)

    readers = {
        "usual": load_usual,
        "ours": lambda game, kind, timing: load(game, kind, timing).typical,
    }
    return Found(
        blueprints={game: blueprints(*found) for game, found in compared.items()},
        poker=together,
        worths={
            game: {
                kind: {timing: worth_pair(game, kind, timing) for timing in timings_of(kind, plan)}
                for kind in kinds_of(game)
            }
            for game in names
        },
        nested={game: nested(game) for game in names},
        stops={game: stop_of(game) for game in decks},
        repairs={game: repair(game) for game in decks},
        solves={name: solves_of(decks, read) for name, read in readers.items()},
        elsewhere={name: solves_of(others, read) for name, read in readers.items()},
    )


def span(values: Sequence[float | None]) -> str:
    """From the lowest to the highest. A missing value is an error."""
    real = [value for value in values if value is not None]
    if len(real) < len(values):
        raise ValueError("a game has no value")
    return f"{number(min(real))} to {number(max(real))}"


def once(found: Found, game: str, kind: str) -> Pair:
    return found.worths[game][kind]["once"]


def blueprints_part(found: Found) -> list[str]:
    poker = found.poker
    rows = [
        [
            game_words(game),
            f"{number(one.lowest)} to {number(one.highest)}",
            f"{one.worse} of {one.levels}",
        ]
        for game, one in found.blueprints.items()
    ]
    return [
        "## Which start trains better bots?",
        f"**In Leduc with 4 or more ranks, ours.** From {SETTLED} passes on, the bot from the "
        f"usual start loses {number(poker.lowest)} to {number(poker.highest)} times as much as our "
        f"average (middle value {number(poker.middle)}). In {poker.worse} of {poker.levels} cases "
        "it loses more than every one of our 20 bots. Part of the reason is that from the usual "
        "start all hands begin alike, see [in_step.md](in_step.md). In the other games there is no "
        "such rule.",
        table(
            ["Game", "Loss, usual start ÷ our average", "Levels where it is worse than all ours"],
            rows,
        ),
    ]


def worths_part(found: Found, plan: Mapping) -> list[str]:
    planned = every_game(plan)
    kinds = [
        [
            words.capitalize(),
            WAYS[timing],
            *(
                span([getattr(found.worths[game][kind][timing], start) for game in planned])
                for start in ("ours", "usual")
            ),
        ]
        for kind, words in KINDS.items()
        for timing in timings_of(kind, plan)
    ]
    rows = [
        [
            game_words(game),
            *(
                show(value)
                for kind in ("simple", RATE_KIND)
                for value in (once(found, game, kind).ours, once(found, game, kind).usual)
            ),
            str(one.best),
            number(one.best_worth),
            number(one.many_worth),
            "yes" if one.turns else "no",
        ]
        for game, one in found.nested.items()
    ]
    real = [game for game, one in found.nested.items() if one.turns]
    poker = sum(map(is_poker, real))
    decks = sum(map(is_poker, found.nested))
    return [
        "## What is thinking worth to a weak bot?",
        f"Worth with {MANY_STEPS:,} steps, from the lowest to the highest of the {len(planned)} "
        "games of the plan:",
        table(["Kind", "Thinking", "Our starts", "The usual start"], kinds),
        "**Simple thinking once does not always help from the usual start.** In Liar's Dice with 3 "
        "and 4 sides it is worth less than nothing.",
        f"**A few steps of simple thinking before every move help and many hurt** in {poker} of "
        f"{decks} decks, and in {len(real) - poker} of {len(found.nested) - decks} other games.",
        table(
            [
                "Game",
                "Simple once, ours",
                "Usual start",
                "Resolving once, ours",
                "Usual start",
                "Simple, every move, usual start: best number of steps",
                "Worth there",
                f"Worth with {MANY_STEPS:,}",
                "Help, then harm?",
            ],
            rows,
        ),
    ]


def stops_part(found: Found) -> list[str]:
    rows = [
        [
            game_words(game),
            number(one.usual),
            number(one.ours),
            "" if one.later is None else f"{one.later} of {one.new}",
        ]
        for game, one in found.stops.items()
    ]
    return [
        "## When does simple thinking once stop helping?",
        f"Passes of training, with {MANY_STEPS:,} steps. Our starts are the 200 new ones where "
        "there are any, and else the 20 of the plan. The last column counts new starts that stop "
        "at least as late as the usual start. The usual start mostly stops later, but it is one "
        "run for each deck.",
        table(["Deck", "The usual start", "Our starts", "Ours that stop as late"], rows),
    ]


def repairs_part(found: Found) -> list[str]:
    rows = [
        [game_words(game), number(one.everywhere), number(one.kept)]
        for game, one in found.repairs.items()
    ]
    harmed = sum(one.everywhere > 1 for one in found.repairs.values())
    return [
        "## Does one trained answer turn harm into help from the usual start too?",
        f"**Yes.** A weak bot thinks the simple way before every move, with {MANY_STEPS:,} steps. "
        f"That hurts it in {harmed} of {len(rows)} decks. If its last fold or call is the trained "
        f"one, it gains in all {len(rows)}, and more than without that. Its loss, divided by its "
        "loss without thinking, as in [last_call.md](last_call.md):",
        table(["Deck", "Thinks everywhere", "Its last fold or call is the trained one"], rows),
    ]


def solves_part(found: Found) -> list[str]:
    rows = [
        [
            games,
            words,
            length,
            number(one.average),
            f"{number(one.lowest)} to {number(one.highest)}",
            f"{one.helps} of {one.cases}",
        ]
        for games, some in (("Leduc", found.solves), ("the other games", found.elsewhere))
        for start, words in (("usual", "the usual start"), ("ours", "our starts"))
        for length, one in some[start].items()
    ]
    return [
        "## How many steps does safe thinking need?",
        f"Resolving in all games, once per hand and before every move, for bots with "
        f"{SOLVED[0]} to {SOLVED[-1]} passes of training. Loss with thinking divided by loss "
        "without, for solves that have as many steps as the bot had passes, twice as many, four "
        f"times as many, and always {MANY_STEPS:,}.",
        table(
            [
                "Games",
                "Training from",
                "Steps",
                "Average",
                "Lowest to highest",
                "Thinking helps in",
            ],
            rows,
        ),
        "So in Leduc as many steps as passes only break even. Twice as many always help. Four "
        "times as many give nearly all that the longest solves give. In the other games even twice "
        "as many are often too few.",
    ]


def alike_at_first() -> bool:
    """Whether hands that begin alike cost a part of the gain in every deck, see in_step.py."""
    right = json.loads((ROOT / "results" / "in_step.json").read_text())["right"]
    return right["shared_mix"] == right["asked"]


def check(found: Found) -> None:
    """Stops if a sentence of the report is no longer true."""
    rows = found.solves.values()
    dice = [once(found, f"liars_dice-{sides}", "simple").usual for sides in (3, 4)]
    claims = {
        "twice as many steps always help": all(
            row[TWICE].helps == row[TWICE].cases for row in rows
        ),
        "four times as many give nearly all": all(
            row[LONGEST].average < row[FOUR].average < NEARLY * row[LONGEST].average for row in rows
        ),
        "as many steps as passes about break even": 0.9
        < found.solves["usual"][SAME].average
        < found.solves["ours"][SAME].average
        < 1.2,
        "the usual start trains worse poker bots": found.poker.lowest > 1
        and found.poker.worse > 0.8 * found.poker.levels,
        "twice as many are often too few in the other games": all(
            row[TWICE].helps < 0.8 * row[TWICE].cases for row in found.elsewhere.values()
        ),
        "hands that begin alike are a part of the reason": alike_at_first(),
        "the usual start mostly stops later": sum(
            one.usual > one.ours for one in found.stops.values()
        )
        > 0.6 * len(found.stops),
        "the repair works in every deck": all(
            one.kept < min(1, one.everywhere) for one in found.repairs.values()
        ),
        "simple thinking once hurts in two sizes of Liar's Dice": all(
            value is not None and value < 1 for value in dice
        ),
    }
    if wrong := [words for words, holds in claims.items() if not holds]:
        raise ValueError(f"the numbers no longer say that {'; that '.join(wrong)}")


def report(found: Found, plan: Mapping) -> list[str]:
    check(found)
    return [
        "# What changes if training begins in the usual way?",
        f"Made by `scripts/{NAME}.py`. CFR+ usually begins with every move equally likely. Our 20 "
        "random starts begin with random moves in the first pass, to show how much luck there is. "
        "The usual start is one run for each game, so it has no interval. It is in every results "
        "file and never in an average. A strict AI reviewer of the paper asked for this after the "
        "results were in, so it describes and does not test. For the two poker patterns see also "
        "[other_training.md](other_training.md).",
        *blueprints_part(found),
        *worths_part(found, plan),
        *stops_part(found),
        *repairs_part(found),
        *solves_part(found),
    ]


def content_of(found: Found) -> dict:
    return {
        "blueprints": {game: one._asdict() for game, one in found.blueprints.items()},
        "poker": found.poker._asdict(),
        "worths": {
            game: {
                kind: {timing: pair._asdict() for timing, pair in by_timing.items()}
                for kind, by_timing in by_kind.items()
            }
            for game, by_kind in found.worths.items()
        },
        **{
            name: {game: one._asdict() for game, one in getattr(found, name).items()}
            for name in ("nested", "stops", "repairs")
        },
        **{
            name: {
                start: {length: one._asdict() for length, one in row.items()}
                for start, row in getattr(found, name).items()
            }
            for name in ("solves", "elsewhere")
        },
    }


def in_order(names: Sequence[str]) -> list[str]:
    """Poker decks by size, then the other games."""
    decks = sorted(filter(is_poker, names), key=ranks_of)
    return [*decks, *(game for game in names if not is_poker(game))]


def main() -> int:
    plan = json.loads((ROOT / "plan.json").read_text())
    found = collect(in_order(games()), plan)
    print(save(NAME, content_of(found), report(found, plan)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
