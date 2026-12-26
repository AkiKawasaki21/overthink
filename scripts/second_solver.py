"""The second reviewer's own solver: does it work here, and does it agree with ours?

Another instance of Claude wrote second_solver/ in a separate conversation with the author. It
shares no code with our solver, and it uses other random starts. This script compiles it into
.cache/, lets it repeat a few of its saved runs, and reads the saved runs with the measures of the
plan. Then it puts them next to our results, interval by interval.

For the eight predicted numbers, "agrees" means two things: the 95% intervals overlap, and with the
other solver's value the prediction would still count as right by the frozen rule.

Usage: ./run python scripts/second_solver.py    (about a minute; after scripts/in_step.py)
Reads second_solver/saved, PREDICTION.md and results/. Writes results/second_solver.json and .md.
"""

import csv
import json
import subprocess
from collections.abc import Iterable, Mapping, Sequence
from functools import cache
from pathlib import Path
from statistics import median
from typing import Any, NamedTuple

from overthink.answers import CLOSE, SAFE_CLOSE, _is_right
from overthink.guesses import curves_in
from overthink.intervals import Interval
from overthink.last_call import LAST_CALL
from overthink.locks import PREDICTION
from overthink.measures import Curves
from overthink.patterns import MANY_STEPS, weak_ratio
from overthink.runs import EVEN_START
from overthink.sweep import open_game
from overthink.tables import RESULTS, WAYS, Group, game_words, measure, number, save, show, table
from scripts import in_step
from scripts.locked_games import READS, SAFE, is_close
from scripts.other_training import load_usual
from scripts.predict import NAMES

ROOT = Path(__file__).resolve().parent.parent
NAME = "second_solver"
FOLDER = ROOT / NAME
BUILDS = ROOT / ".cache" / NAME
COMPILE = ("cc", "-O2", "-ffp-contract=off")  # as its README says
STEPS = MANY_STEPS
NESTED, KEPT = "every_move", "keeps_last_fold_or_call"
COLUMNS = {  # what each command prints after the start and the passes of training
    "once": ("trained", "once"),
    "moves": ("trained", NESTED, "resolving_once", "resolving_every_move"),
    "repair": ("trained", NESTED, KEPT, "keeps_all_other"),
    "starts": ("trained",),
}
# What runs again: ranks and how many random starts. One start with 20 ranks takes 45 seconds.
TRY = {"once": (15, 2), "moves": (20, 1), "repair": (6, 3), "starts": (6, 3)}
OWN_MIX, SHARED_MIX = 1, 2  # its kinds of first pass, see second_solver.c
EARLY = 48  # passes of training for which rounding does not show yet
NUMBERS = {  # where its saved runs hold a predicted number. It did not measure break-even hands
    ("stopping_point", "once"): ("once", "once"),
    ("worth", "once"): ("once", "once"),
    (SAFE, "once"): ("moves", "resolving_once"),
    ("stopping_point", NESTED): ("moves", NESTED),
    ("worth", NESTED): ("moves", NESTED),
    (SAFE, NESTED): ("moves", "resolving_every_move"),
}
Rows = dict[int, dict[int, dict[str, float]]]  # [start][passes][column]


class Pair(NamedTuple):
    ours: Interval
    theirs: Interval


class Again(NamedTuple):
    """Some of its saved runs, made again on this computer. Differences are shares of the loss."""

    ranks: int
    starts: int
    early_off: float  # largest difference without thinking, with up to EARLY passes of training
    training_off: float  # the same with any training
    typical_off: float  # middle difference with thinking
    largest_off: float  # largest difference with thinking


class Number(NamedTuple):
    """One of the eight predicted numbers for 20 ranks."""

    name: str
    timing: str
    ours: Interval
    theirs: Interval | None
    starts: int  # its random starts
    still_right: bool  # whether the prediction counts as right with its value

    @property
    def meets(self) -> bool:
        return self.theirs is not None and meet(self.ours, self.theirs)

    @property
    def agrees(self) -> bool:
        return self.meets and self.still_right


class Repair(NamedTuple):
    """A weak bot's loss with simple thinking before every move, divided by its loss without."""

    everywhere: Pair
    kept: Pair  # the same, but its last fold or call is the trained one
    starts: int
    training_off: float  # from the usual start: largest difference of the two solvers' bots
    ratios_off: float  # from the usual start: largest difference of the two ratios


class Stop(NamedTuple):
    """Passes of training after which simple thinking once stops helping."""

    ours: Interval
    theirs: Interval
    curve: float


class Usual(NamedTuple):
    """The usual start of CFR+ against random first mixes."""

    gain: Pair  # its loss divided by the typical loss
    gone: Pair  # share of the gain that is gone if all hands of a spot share one mix


class Found(NamedTuple):
    again: Mapping[str, Again]
    numbers: Sequence[Number]
    repairs: Mapping[int, Repair]
    stops: Mapping[int, Stop]
    usual: Mapping[int, Usual]


def off(one: float, other: float) -> float:
    return abs(one / other - 1)


def meet(one: Interval, other: Interval) -> bool:
    """Whether two intervals overlap."""
    return one.low <= other.high and other.low <= one.high


# ---- its runs --------------------------------------------------------------------------------


def rows_of(lines: Iterable[Mapping[str, str]], columns: Sequence[str]) -> Rows:
    found: Rows = {}
    for line in lines:
        values = {column: float(line[column]) for column in columns}
        found.setdefault(int(line["seed"]), {})[int(line["passes"])] = values
    return found


@cache
def saved_lines(command: str, ranks: int) -> list[dict[str, str]]:
    with (FOLDER / "saved" / f"{command}_{ranks}.csv").open() as file:
        return list(csv.DictReader(file))


def saved_rows(command: str, ranks: int) -> Rows:
    return rows_of(saved_lines(command, ranks), COLUMNS[command])


def saved(command: str, ranks: int, column: str, usual: bool = False) -> Group:
    """Its saved runs in the form that the plan's measures read: the random starts, or the one run
    from the usual start."""
    game = open_game("leduc", ranks)
    random_play = float(game.loss(game.random_play()))
    return Group(
        [
            Curves(
                levels=tuple(sorted(rows)),
                budgets=(STEPS,),
                random_play_loss=random_play,
                trained=tuple(rows[level]["trained"] for level in sorted(rows)),
                thinking=tuple((rows[level][column],) for level in sorted(rows)),
                positions_per_level=2.0 * game.positions,
                positions_per_hand=((None,),) * len(rows),
            )
            for seed, rows in sorted(saved_rows(command, ranks).items())
            if (seed == EVEN_START) is usual
        ]
    )


def compiled(ranks: int) -> Path:
    """Its program for one deck. The folder itself stays as it came."""
    BUILDS.mkdir(parents=True, exist_ok=True)
    program = BUILDS / f"second{ranks}"
    source = FOLDER / "second_solver.c"
    words = [*COMPILE, f"-DR={ranks}", "-o", str(program), str(source), "-lm"]
    subprocess.run(words, check=True, capture_output=True)
    return program


def run_again(command: str, ranks: int, starts: int) -> Again:
    """Repeats its first random starts and compares every loss with the saved one."""
    last = OWN_MIX if command == "starts" else STEPS
    words = [str(compiled(ranks)), command, "1", str(starts), str(last)]
    printed = subprocess.run(words, check=True, capture_output=True, text=True).stdout
    names = ("seed", "passes", *COLUMNS[command])
    now = rows_of(csv.DictReader(printed.splitlines(), names), COLUMNS[command])
    kept = [line for line in saved_lines(command, ranks) if line.get("kind") in (None, str(last))]
    then = rows_of(kept, COLUMNS[command])
    if sorted(now) != list(range(1, starts + 1)):
        raise ValueError(f"{command} did not run every start")
    apart = [
        (column, level, off(now[seed][level][column], value))
        for seed in now
        for level, values in then[seed].items()
        for column, value in values.items()
    ]
    thinking = [one for column, _, one in apart if column != "trained"] or [0.0]
    training = [(level, one) for column, level, one in apart if column == "trained"]
    early = max(one for level, one in training if level <= EARLY)
    largest = max(one for _, one in training)
    return Again(ranks, starts, early, largest, median(thinking), max(thinking))


def few_starts(commands: Iterable[str] = tuple(TRY)) -> dict[str, Again]:
    return {command: run_again(command, *TRY[command]) for command in commands}


# ---- next to ours ----------------------------------------------------------------------------


def read(name: str) -> Any:
    return json.loads((RESULTS / f"{name}.json").read_text())


def measured(group: Group, how) -> Interval:
    found = measure(group, how)
    if found is None:
        raise ValueError("its saved runs do not hold this number")
    return found


def number_of(row: Mapping) -> Number:
    """One predicted number. `row` is ours, from results/locked_games.json."""
    name, timing = row["name"], row["timing"]
    ours = Interval(row["real"], row["low"], row["high"])
    if (name, timing) not in NUMBERS:
        return Number(name, timing, ours, None, 0, False)
    command, column = NUMBERS[name, timing]
    group = saved(command, 20, column)
    theirs = measured(group, READS[name])
    if name == SAFE:
        right = is_close(row["rule"], theirs.centre, SAFE_CLOSE)
    else:
        right = _is_right(theirs.centre, row["copies"]["8"], row["rule"], row["small"])
    return Number(name, timing, ours, theirs, len(group.seeds), right)


def repair_of(ranks: int, ratios: Mapping, usual: Mapping) -> Repair:
    how, game = weak_ratio(STEPS), f"leduc-{ranks}"

    def pair(where: str, column: str) -> Pair:
        ours = Interval(**ratios[game][where][str(STEPS)])
        return Pair(ours, measured(saved("repair", ranks, column), how))

    def without_luck(column: str) -> Curves:
        return saved("repair", ranks, column, usual=True).seeds[0]

    ours, theirs = load_usual(game, "simple", NESTED), without_luck(NESTED)
    training = max(
        off(loss, ours.trained[ours.levels.index(level)])
        for level, loss in zip(theirs.levels, theirs.trained, strict=True)
    )
    ways = {"everywhere": NESTED, "kept": KEPT}
    apart = [off(how(without_luck(way)) or 0.0, usual[game][name]) for name, way in ways.items()]
    return Repair(
        everywhere=pair("nowhere", NESTED),
        kept=pair(LAST_CALL, KEPT),
        starts=len(saved("repair", ranks, NESTED).seeds),
        training_off=training,
        ratios_off=max(apart),
    )


def usual_of(ranks: int, ours: Mapping) -> Usual:
    lines = saved_lines("starts", ranks)

    def typical(kind: int) -> list[float]:
        """The typical loss of each start over the levels of training, as in in_step.py."""
        found = rows_of([line for line in lines if int(line["kind"]) == kind], ("trained",))
        return [
            in_step.typical([rows[level]["trained"] for level in in_step.levels()])
            for rows in found.values()
        ]

    plain = typical(0)[0]
    own, shared = (in_step.gains(plain, typical(kind)) for kind in (OWN_MIX, SHARED_MIX))
    return Usual(
        Pair(Interval(**ours["gain"][in_step.OWN_MIX]), in_step.average(own)),
        Pair(Interval(**ours["gone"]), in_step.share_gone(own, shared)),
    )


def decks_with(command: str) -> list[int]:
    names = (FOLDER / "saved").glob(f"{command}_*.csv")
    return sorted(int(path.stem.split("_")[1]) for path in names)


def collect(again: Mapping[str, Again]) -> Found:
    curve = curves_in((ROOT / PREDICTION).read_text())["stopping_point", "once"]
    stops, ratios = read("more_starts")["stops"], read("last_call")["ratios"]
    usual, mixes = read("usual_start")["repairs"], read("in_step")["decks"]
    how = READS["stopping_point"]
    return Found(
        again,
        [number_of(row) for row in read("locked_games")["numbers"]],
        {ranks: repair_of(ranks, ratios, usual) for ranks in decks_with("repair")},
        {
            ranks: Stop(
                Interval(**stops[f"leduc-{ranks}"]["new"]),
                measured(saved("once", ranks, "once"), how),
                curve(ranks),
            )
            for ranks in decks_with("once")
            if ranks != 20
        },
        {ranks: usual_of(ranks, mixes[f"leduc-{ranks}"]) for ranks in decks_with("starts")},
    )


# ---- the report ------------------------------------------------------------------------------


def check(found: Found) -> None:
    """Stops if a sentence of the report, or of the paper, is no longer true."""
    known = [one for one in found.numbers if one.theirs is not None]
    others = [one for one in known if not one.agrees]
    repairs = found.repairs.values()
    claims = {
        "it trains the same bots here": all(
            one.early_off < 1e-9 and one.training_off < 0.02 for one in found.again.values()
        ),
        "and mostly gets the same losses with thinking": all(
            one.typical_off < 1e-3 for one in found.again.values()
        ),
        "five of the eight numbers agree": sum(one.agrees for one in found.numbers) == 5,
        "the sixth is the shaky one, and its intervals overlap": [
            (one.name, one.timing, one.meets) for one in others
        ]
        == [("stopping_point", "once", True)],
        "the trained answer turns harm into help": all(
            min(one.everywhere.ours.low, one.everywhere.theirs.low) > 1
            and max(one.kept.ours.high, one.kept.theirs.high) < 1
            for one in repairs
        ),
        "by about as much in both solvers": all(
            meet(*pair) for one in repairs for pair in (one.everywhere, one.kept)
        ),
        "both train the same bots from the usual start": all(
            one.training_off < 1e-9 and one.ratios_off < 1e-3 for one in repairs
        ),
        "the curve fails with 15 and 18 ranks": list(found.stops) == [15, 18]
        and all(
            CLOSE * max(one.ours.high, one.theirs.high) < one.curve and meet(one.ours, one.theirs)
            for one in found.stops.values()
        ),
        "the usual start is worse": all(
            min(one.gain.ours.low, one.gain.theirs.low) > 1 and meet(*one.gain)
            for one in found.usual.values()
        ),
        "and a shared mix costs part of the gain": all(
            min(one.gone.ours.low, one.gone.theirs.low) > 0 and meet(*one.gone)
            for one in found.usual.values()
        ),
    }
    if wrong := [words for words, holds in claims.items() if not holds]:
        raise ValueError(f"the numbers no longer say that {'; that '.join(wrong)}")


def share(value: float) -> str:
    """A small difference, as a share of the loss."""
    if value < 1e-5:
        return "none" if value < 1e-9 else "under 0.001%"
    return f"{100 * value:.2g}%"


def percents(found: Interval) -> str:
    return "{:.0%} ({:.0%} to {:.0%})".format(*found)


def works_part(found: Found) -> list[str]:
    rows = []
    for command, one in found.again.items():
        thinks = command != "starts"
        rows.append(
            [
                f"`{command}`",
                game_words(f"leduc-{one.ranks}"),
                str(one.starts),
                share(one.early_off),
                share(one.training_off),
                share(one.typical_off) if thinks else "",
                share(one.largest_off) if thinks else "",
            ]
        )
    return [
        "## Does it work here?",
        "**Yes.** Compiled on this computer, it made some of its saved runs again. Those came "
        "from another kind of computer, which rounds a little differently. With up to "
        f"{EARLY} passes of training, every loss without thinking is the same to the last digit. "
        "Later the rounding errors slowly grow, as in [rounding.md](rounding.md). With thinking "
        "most losses are the same, but a single one can differ. Its README says why: after a long "
        "plan many answers are almost equally good, and rounding decides between them.",
        table(
            [
                "Command",
                "Deck",
                "Starts",
                f"Largest difference without thinking, up to {EARLY} passes",
                "With any training",
                "With thinking: middle difference",
                "Largest",
            ],
            rows,
        ),
    ]


def numbers_part(found: Found) -> list[str]:
    rows = [
        [
            NAMES[one.name],
            WAYS[one.timing],
            show(one.ours),
            show(one.theirs) if one.theirs else "not measured",
            str(one.starts or ""),
            "yes" if one.agrees else "" if one.theirs is None else "**no**",
        ]
        for one in found.numbers
    ]
    agree = sum(one.agrees for one in found.numbers)
    shaky = next(one for one in found.numbers if one.theirs and not one.agrees)
    return [
        "## The eight numbers for 20 ranks",
        f"**{agree} of the {len(found.numbers)} agree.** The intervals overlap, and with its "
        "value the prediction would still count as right. The sixth number that it measured is "
        f"the shaky one: thinking once stops helping after {show(shaky.theirs)} passes. There the "
        "intervals overlap too, but question 6 would get a no, see "
        "[more_starts.md](more_starts.md).",
        table(
            ["Number", "Thinking", "Ours, 20 starts", "Second solver", "Its starts", "Agrees?"],
            rows,
        ),
    ]


def repairs_part(found: Found) -> list[str]:
    rows = [
        [
            game_words(f"leduc-{ranks}"),
            *map(show, (*one.everywhere, *one.kept)),
            str(one.starts),
        ]
        for ranks, one in found.repairs.items()
    ]
    ratios = max(one.ratios_off for one in found.repairs.values())
    return [
        "## The repair at the last fold or call",
        f"**It agrees in all {len(rows)} decks.** A weak bot thinks the simple way before every "
        f"move, with {STEPS:,} steps. Its loss, divided by its loss without thinking, as in "
        "[last_call.md](last_call.md):",
        table(
            [
                "Deck",
                "Thinks everywhere, ours",
                "Second solver",
                "Its last fold or call is the trained one, ours",
                "Second solver",
                "Its starts",
            ],
            rows,
        ),
        "From the usual start there is no luck, so the two solvers can be compared directly. They "
        "train the same bots, to the last digit, and the ratios of the table differ by at most "
        f"{share(ratios)}.",
    ]


def stops_part(found: Found) -> list[str]:
    rows = [
        [game_words(f"leduc-{ranks}"), number(one.curve), show(one.ours), show(one.theirs)]
        for ranks, one in found.stops.items()
    ]
    return [
        "## The curve that fails",
        "**It fails there too.** Passes of training after which simple thinking once stops "
        "helping:",
        table(["Deck", "The curve says", "Ours, 200 new starts", "Second solver"], rows),
    ]


def usual_part(found: Found) -> list[str]:
    rows = [
        [
            game_words(f"leduc-{ranks}"),
            *map(show, one.gain),
            *map(percents, one.gone),
        ]
        for ranks, one in found.usual.items()
    ]
    return [
        "## The usual start",
        "**It is worse there too**, and about as much of the gain is gone if all hands of a spot "
        "share one random first mix. As in [in_step.md](in_step.md):",
        table(
            [
                "Deck",
                "Loss, usual start ÷ random starts, ours",
                "Second solver",
                "Share that is gone with a shared mix, ours",
                "Second solver",
            ],
            rows,
        ),
    ]


def report(found: Found) -> tuple[dict, list[str]]:
    check(found)
    parts = [
        "# A second solver, written separately",
        f"Made by `scripts/{NAME}.py`. Another instance of Claude, the AI model that wrote our "
        "solver, wrote [second_solver](../second_solver) in a separate conversation with the "
        "author. It shares no code with ours, and it uses other random starts. It is not a check "
        "by a human: the same model could make the same mistake twice. This page reads its saved "
        "runs with the measures of the plan. 95% intervals in brackets.",
        *works_part(found),
        *numbers_part(found),
        *repairs_part(found),
        *stops_part(found),
        *usual_part(found),
    ]

    def pair(some: Pair) -> dict:
        return {who: one._asdict() for who, one in some._asdict().items()}

    content = {
        "again": {command: one._asdict() for command, one in found.again.items()},
        "asked": len(found.numbers),
        "agree": sum(one.agrees for one in found.numbers),
        "numbers": [
            {
                **one._asdict(),
                "ours": one.ours._asdict(),
                "theirs": one.theirs and one.theirs._asdict(),
                "agrees": one.agrees,
            }
            for one in found.numbers
        ],
        "repairs": {
            f"leduc-{ranks}": {
                **one._asdict(),
                "everywhere": pair(one.everywhere),
                "kept": pair(one.kept),
            }
            for ranks, one in found.repairs.items()
        },
        "stops": {
            f"leduc-{ranks}": {
                "ours": one.ours._asdict(),
                "theirs": one.theirs._asdict(),
                "curve": one.curve,
            }
            for ranks, one in found.stops.items()
        },
        "usual": {
            f"leduc-{ranks}": {"gain": pair(one.gain), "gone": pair(one.gone)}
            for ranks, one in found.usual.items()
        },
    }
    return content, parts


def main() -> int:
    print(save(NAME, *report(collect(few_starts()))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
