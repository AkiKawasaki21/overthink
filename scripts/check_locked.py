"""Second opinions on the locked games, now that they may run.

Before they were opened, only their random play could be compared with other programs. The report on
that (scripts/check_solver.py) stays as it was, because it also shows that the solver refused.
- Short runs: the package's own Python for Leduc, and the plain solver for the other two games.
- Real runs of the main test: the package's Python trains, thinks and scores again for every random
  start, at the training levels that decide tests 6 and 9.
- Real runs of the other two games: OpenSpiel scores the bots. It has no Leduc with 20 ranks.

Usage: ./run python scripts/check_locked.py    (a few minutes)
Writes results/locked_checks.json and results/locked_checks.md.
"""

import json
import os
from collections.abc import Iterable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path
from typing import NamedTuple

import numpy as np

from overthink import proof, solver
from overthink.answers import TARGET
from overthink.fast import KINDS, TIMINGS, FastGame, built_version
from overthink.leduc import make_leduc
from overthink.matching import Matching
from overthink.measures import WEAK_SHARE, stopping_level
from overthink.plain_games import first_spot, load_game, openspiel_loss
from overthink.runs import EVEN_START, RUNS, Run
from overthink.score import loss_per_hand
from overthink.sweep import Group as Trainees
from overthink.sweep import levels_near, seeds_of, train
from overthink.tables import BUDGET, WAYS, Group, game_words, load_group, save, table
from overthink.tables import KINDS as KIND_WORDS
from scripts.check_solver import (
    Found,
    leduc_thinking,
    with_plain_python,
    with_python_leduc,
)
from scripts.check_solver import table as short_table

ROOT = Path(__file__).resolve().parent.parent
MAX_CORES = 4
CORES = min(MAX_CORES, int(os.environ.get("CORES", MAX_CORES)))
PLAIN_RUNS = {"goofspiel": ((2, 2), (4, 4)), "liars_dice": ((2, 2),)}  # passes and steps, few
SCORED_KINDS = ("simple", "resolving")  # that tests 6 and 9 are about
SCORED_PLACES = (3, 10, 19)  # training levels whose bots OpenSpiel scores: 4, 48, 1,024 passes
Wanted = Mapping[tuple[str, str], Sequence[int]]  # kind and timing -> places of training levels


class Gap(NamedTuple):
    """How far a second program is from one number in a results file."""

    game: str
    kind: str  # of thinking, empty for a bot that does not think
    timing: str
    passes: int
    share: float  # of the loss


@cache
def saved(game: str, kind: str) -> Mapping:
    return json.loads((ROOT / RUNS / Run(game, "full", kind).path).read_text())


def saved_loss(game: str, kind: str, timing: str, seed: int, place: int) -> float:
    """What the results file says. Without a kind: before thinking."""
    content = saved(game, kind or SCORED_KINDS[0])
    row = content["seeds"].index(seed)
    if not kind:
        return content["loss_trained"][row][place]
    return content["timings"][timing]["loss"][row][place][content["budgets"].index(BUDGET)]


def deciding_places(group: Group) -> list[int]:
    """The training levels around the weak bot, and those around the stopping point."""
    curves = group.typical
    trained = [seed.trained for seed in group.seeds]
    places = set(levels_near(trained, WEAK_SHARE * curves.random_play_loss))
    stops = stopping_level(BUDGET)(curves)
    if stops is not None:
        after = next(i for i, level in enumerate(curves.levels) if level >= stops)
        places |= {max(after - 1, 0), after}
    return sorted(places)


def repeat_start(ranks: int, seed: int, wanted: Wanted) -> list[Gap]:
    """One random start of the real Leduc runs, all in the package's own Python."""
    game, name = make_leduc(ranks), f"leduc-{ranks}"
    levels = saved(name, SCORED_KINDS[0])["levels"]
    state, bots = solver.start_training(game, seed), {}
    for place in sorted({place for places in wanted.values() for place in places}):
        state = solver.train(game, state, levels[place] - state.passes)
        bots[place] = solver.average_strategy(state)
    gaps = []
    for (kind, timing), places in wanted.items():
        for place in places:
            played = leduc_thinking(game, bots[place], kind, timing, BUDGET)
            truth = saved_loss(name, kind, timing, seed, place)
            share = abs(loss_per_hand(game, played) / truth - 1)
            gaps.append(Gap(name, kind, timing, levels[place], share))
    return gaps


def score_with_openspiel(family: str, size: int, places: Iterable[int]) -> list[Gap]:
    """OpenSpiel's loss for real bots of the first random start, before and after thinking."""
    plan = json.loads((ROOT / "plan.json").read_text())
    name, seed = f"{family}-{size}", EVEN_START + 1
    game, fast = load_game(family, size), FastGame(family, size)
    root = first_spot(game, family)
    matching = Matching(fast, root)
    bots, gaps = train(plan, Trainees(family, size, "full"), seed), []
    for place in places:
        bot = bots.strategies[place]
        played: dict[tuple[str, str], np.ndarray] = {("", ""): bot}
        for kind in SCORED_KINDS:
            for timing in TIMINGS:
                played[kind, timing] = fast.think(bot, kind, timing, [BUDGET]).strategies[0]
        for (kind, timing), strategy in played.items():
            loss = openspiel_loss(game, root, matching.to_openspiel(strategy))
            share = abs(loss / saved_loss(name, kind, timing, seed, place) - 1)
            passes = saved(name, SCORED_KINDS[0])["levels"][place]
            gaps.append(Gap(name, kind, timing, passes, share))
    return gaps


def check_limits(rows: Iterable[Found]) -> None:
    """Stop if a short run is further off than the plan allows for the open games."""
    for row in rows:
        if not abs(row.difference) <= proof.LIMITS[row.method]:
            raise ValueError(f"{row.family}-{row.size} disagrees: {row.method}")


def largest(gaps: Sequence[Gap]) -> str:
    """The largest difference in percent of the loss."""
    return f"{100 * max(gap.share for gap in gaps):.2g}%"


def main_table(gaps: Sequence[Gap]) -> str:
    """The real runs of the main test."""
    rows = []
    for kind, timing in dict.fromkeys((gap.kind, gap.timing) for gap in gaps):
        some = [gap for gap in gaps if (gap.kind, gap.timing) == (kind, timing)]
        passes = ", ".join(str(n) for n in sorted({gap.passes for gap in some}))
        words = KIND_WORDS[kind].capitalize()
        rows.append([words, WAYS[timing], passes, str(len(some)), largest(some)])
    head = ["Kind", "Thinking", "Bots with this many passes", "Bots", "Largest difference"]
    return table(head, rows)


def openspiel_table(gaps: Sequence[Gap]) -> str:
    """The real runs of the other two games."""
    rows = []
    for game, kind, timing in dict.fromkeys((gap.game, gap.kind, gap.timing) for gap in gaps):
        some = [gap for gap in gaps if (gap.game, gap.kind, gap.timing) == (game, kind, timing)]
        words = f"{KIND_WORDS[kind]}, {WAYS[timing]}" if kind else "none"
        rows.append([game_words(game), words, str(len(some)), largest(some)])
    return table(["Game", "Thinking", "Bots", "Largest difference"], rows)


def report(short: Sequence[Found], main: Sequence[Gap], others: Sequence[Gap]) -> list[str]:
    check_limits(short)
    rows = [{**one._asdict(), "game": f"{one.family}-{one.size}"} for one in short]
    return [
        "# Is the fast solver right on the locked games too?",
        f"Made by `scripts/check_locked.py` for solver version `{built_version()}`. Before the "
        "locked games were opened, only their random play could be compared "
        "([solver_checks.md](solver_checks.md)). These checks came afterwards.",
        "**The runs that decide tests 6 and 9.** The package's own Python shares no code with the "
        "fast solver. It trained, thought and scored again for Leduc with 20 ranks, "
        f"{BUDGET:,} steps per plan, at the training levels around the weak bot and around the "
        "stopping point. The last column is the largest difference between the two losses, in "
        "percent of the loss.",
        main_table(main),
        "**Real bots of the other two games**, scored by OpenSpiel. Its loss is compared with the "
        "one in the results files.",
        openspiel_table(others),
        "**Short runs**, as for the open games. For Liar's Dice and Goofspiel a plain solver walks "
        "OpenSpiel's own games one history at a time. Differences are in chips per hand, for costs "
        "a share of the cost.",
        short_table(rows),
    ]


def all_short_runs(pool: ProcessPoolExecutor) -> list:
    """The slow plain solver gets one job for each kind of thinking."""
    jobs = [pool.submit(with_python_leduc, TARGET[1])]
    for family, runs in PLAIN_RUNS.items():
        size = json.loads((ROOT / "plan.json").read_text())["games"][family]["locked"][0]
        jobs += [pool.submit(with_plain_python, family, size, runs, (kind,)) for kind in KINDS]
    return jobs


def main() -> None:
    plan = json.loads((ROOT / "plan.json").read_text())
    family, ranks = TARGET
    wanted = {
        (kind, timing): deciding_places(
            load_group(ROOT / RUNS, Run(f"{family}-{ranks}", "full", kind), timing)
        )
        for kind in SCORED_KINDS
        for timing in TIMINGS
    }
    others = [(f, n) for f, setup in plan["games"].items() for n in setup["locked"] if f != family]
    seeds = [seed for seed in seeds_of(plan, "full") if seed != EVEN_START]
    with ProcessPoolExecutor(CORES) as pool:
        short = all_short_runs(pool)
        scored = [pool.submit(score_with_openspiel, *game, SCORED_PLACES) for game in others]
        repeated = [pool.submit(repeat_start, ranks, seed, wanted) for seed in seeds]
        # each job of the plain solver checks the training again, which gives the very same row
        found = list(dict.fromkeys(one for job in short for one in job.result()))
        main_gaps = [gap for job in repeated for gap in job.result()]
        other_gaps = [gap for job in scored for gap in job.result()]
    content = {
        "solver": built_version(),
        "short": [one._asdict() for one in found],
        "main_test": [gap._asdict() for gap in main_gaps],
        "openspiel": [gap._asdict() for gap in other_gaps],
    }
    print(save("locked_checks", content, report(found, main_gaps, other_gaps)))


if __name__ == "__main__":
    main()
