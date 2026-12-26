"""Second opinions on the locked games, now that they may run.

Before they were opened, only random and perfect play could be compared with other programs. The
report on that (scripts/check_solver.py) stays as it was, because it also shows that the solver
refused.
- The main test: the package's own Python repeats, for every random start, all the training and
  thinking that decides tests 6 and 9. The eight numbers and the answers are then read from its
  results. It does so twice, the second time with starts nudged by a rounding error.
- The other two games: OpenSpiel scores real bots. It has no Leduc with 20 ranks.
- Short runs: the package's Python for Leduc, and the plain solver for the other two games.
- Goofspiel: safe thinking hurts strong bots there after 1,024 steps. In theory only too few steps
  can cause that, so three bots think for up to 64 times longer.

Usage: ./run python scripts/check_locked.py           (about 10 minutes on 4 cores)
       ./run python scripts/check_locked.py report    (writes the text again from saved numbers)
Writes results/locked_checks.json and results/locked_checks.md.
"""

import json
import math
import os
import sys
from collections.abc import Iterable, Mapping, Sequence
from concurrent.futures import Executor, ProcessPoolExecutor
from functools import cache
from itertools import repeat
from pathlib import Path
from typing import NamedTuple

import numpy as np

from overthink import proof, solver
from overthink.answers import SAFER, TARGET, read_prediction, safe_rate, three_numbers
from overthink.fast import KINDS, TIMINGS, FastGame, built_version
from overthink.leduc import Strategy, make_leduc
from overthink.locks import PREDICTION
from overthink.matching import Matching
from overthink.measures import LONG_BUDGET, WEAK_SHARE, Curves, stopping_level
from overthink.plain_games import first_spot, load_game, openspiel_loss
from overthink.resolving import think_resolving, think_resolving_every_move
from overthink.runs import EVEN_START, RUNS, Run
from overthink.score import loss_per_hand
from overthink.sweep import Group as Trainees
from overthink.sweep import first_regrets, levels_near, seeds_of, train
from overthink.tables import (
    BUDGET,
    RESULTS,
    WAYS,
    Group,
    game_words,
    load_group,
    number,
    save,
    table,
)
from overthink.tables import KINDS as KIND_WORDS
from overthink.thinking import think_every_move, think_simple_many
from scripts.check_solver import (
    Found,
    largest,
    leduc_cost,
    with_plain_python,
    with_python_leduc,
)
from scripts.check_solver import table as short_table
from scripts.locked_games import Verdicts, frozen_verdicts, limits
from scripts.predict import NAMES, SAFE, Load
from scripts.rounding import nudged

ROOT = Path(__file__).resolve().parent.parent
MAX_CORES = 4
CORES = min(MAX_CORES, int(os.environ.get("CORES", MAX_CORES)))
PLAIN_RUNS = {"goofspiel": ((2, 2), (4, 4)), "liars_dice": ((2, 2),)}  # passes and steps, few
SCORED_KINDS = ("simple", "resolving")  # that tests 6 and 9 are about
SCORED_PLACES = (3, 10, 19)  # training levels whose bots OpenSpiel scores: 4, 48, 1,024 passes
CLOSE_ENOUGH = 0.1  # the eight numbers may differ by this share of the way to the interval's end
SAME_LOSS = 1e-6  # how far OpenSpiel's loss may be from the saved one, as a share of it
LONGER_GAME = ("goofspiel", 5)
LONGER_PASSES = (64, 256, 1024)
LONGER_STEPS = (1024, 4096, 16384, 65536)
ALMOST_SAFE = 1.05  # what may be left of the harm after the most steps

Wanted = Mapping[tuple[str, str], Mapping[int, list[int]]]  # kind, timing -> level's place: budgets
Key = tuple[str, str, int, int]  # kind, timing, place of the training level, budget


class Repeat(NamedTuple):
    """One random start of the main test, all in the package's own Python."""

    trained: dict[int, float]  # place of the training level -> loss
    losses: dict[Key, float]
    costs: dict[Key, float]  # positions per hand


class Pair(NamedTuple):
    """One of the eight numbers, from both programs."""

    name: str
    timing: str
    fast: float
    low: float  # its 95% interval
    high: float
    python: float
    nudged: float  # Python again, after a rounding error in its starts

    @property
    def gap(self) -> float:
        """Between the programs, as a share of the way to the nearer end of the interval."""
        way = min(math.log(self.fast / self.low), math.log(self.high / self.fast))
        return abs(math.log(self.python / self.fast)) / way


class Gap(NamedTuple):
    """How far OpenSpiel is from one loss in a results file."""

    game: str
    kind: str  # of thinking, empty for a bot that does not think
    timing: str
    passes: int
    share: float  # of the loss


class Longer(NamedTuple):
    """One bot that thinks once with a safe kind, for longer and longer."""

    passes: int
    kind: str
    ratios: dict[int, float]  # steps -> loss with thinking divided by loss without


def deciding(kind: str, group: Group) -> dict[int, list[int]]:
    """The training levels and budgets that decide the tests, for one kind of thinking.

    Around the weak bot, break-even hands need every budget. Around the stopping point 1,024 steps
    are enough. Of resolving, test 9 only reads the weak bot's worth.
    """
    curves = group.typical
    weak = levels_near([x.trained for x in group.seeds], WEAK_SHARE * curves.random_play_loss)
    if kind != "simple":
        return {place: [BUDGET] for place in weak}
    found = {place: [b for b in curves.budgets if b < LONG_BUDGET] for place in weak}
    stops = stopping_level(BUDGET)(curves)
    if stops is not None:
        after = next(i for i, level in enumerate(curves.levels) if level >= stops)
        found = {**{place: [BUDGET] for place in (max(after - 1, 0), after)}, **found}
    return dict(sorted(found.items()))


def train_again(ranks: int, seed: int, levels: Sequence[int], shake: bool) -> list[Strategy]:
    """One random start's bots, one for each training level. A shake is one rounding error."""
    game = make_leduc(ranks)
    state, bots = solver.start_training(game, seed), []
    if shake:
        state = state._replace(regrets=nudged(state.regrets, np.random.default_rng(seed)))
    for level in levels:
        state = solver.train(game, state, level - state.passes)
        bots.append(solver.average_strategy(state))
    return bots


def think_again(
    ranks: int, bots: Sequence[Strategy], kind: str, timing: str, budgets: Sequence[int]
) -> list[dict[int, tuple[float, float]]]:
    """Each bot's loss, and its cost per hand, for every budget. All bots at once is far quicker
    than one after the other."""
    game = make_leduc(ranks)
    if timing == "once":
        think = think_simple_many if kind == "simple" else think_resolving
        played = think(game, bots, budgets)
    else:
        again = think_every_move if kind == "simple" else think_resolving_every_move
        played = {budget: again(game, bots, budget) for budget in budgets}
    return [
        {
            budget: (
                loss_per_hand(game, played[budget][i]),
                leduc_cost(game, bot, played[budget][i], kind, timing, budget),
            )
            for budget in budgets
        }
        for i, bot in enumerate(bots)
    ]


def repeat_all(
    pool: Executor,
    ranks: int,
    seeds: Sequence[int],
    levels: Sequence[int],
    wanted: Wanted,
    shake: bool = False,
) -> list[Repeat]:
    """Train every random start again, and repeat the thinking that is wanted."""
    levels = levels[: max(place for places in wanted.values() for place in places) + 1]
    bots = list(pool.map(train_again, repeat(ranks), seeds, repeat(levels), repeat(shake)))
    jobs = {}
    for (kind, timing), places in wanted.items():
        for place, budgets in places.items():
            there = [some[place] for some in bots]
            # one budget at a time shares the work better, but thinking once does all in one go
            for part in [budgets] if timing == "once" else [[budget] for budget in budgets]:
                job = pool.submit(think_again, ranks, there, kind, timing, part)
                jobs[job] = (kind, timing, place)
    game, found = make_leduc(ranks), [(where, job.result()) for job, where in jobs.items()]

    def gather(start: int, which: int) -> dict[Key, float]:
        """All losses (0) or all costs (1) of one random start."""
        return {
            (*where, budget): pair[which]
            for where, starts in found
            for budget, pair in starts[start].items()
        }

    return [
        Repeat(
            {i: loss_per_hand(game, bot) for i, bot in enumerate(some)},
            gather(start, 0),
            gather(start, 1),
        )
        for start, some in enumerate(bots)
    ]


def with_python(curves: Curves, again: Repeat, kind: str, timing: str) -> Curves:
    """The saved results, with every number that Python worked out again in its place."""

    def swap(rows: Sequence[Sequence[float | None]], found: Mapping[Key, float]) -> tuple:
        return tuple(
            tuple(
                found.get((kind, timing, place, budget), value)
                for budget, value in zip(curves.budgets, row, strict=True)
            )
            for place, row in enumerate(rows)
        )

    return curves._replace(
        trained=tuple(again.trained.get(i, loss) for i, loss in enumerate(curves.trained)),
        thinking=swap(curves.thinking, again.losses),
        positions_per_hand=swap(curves.positions_per_hand, again.costs),
    )


def load_saved(family: str, size: int, kind: str, timing: str) -> Group:
    """What the fast solver found, with full training passes."""
    return load_group(ROOT / RUNS, Run(f"{family}-{size}", "full", kind), timing)


def load_with(python: Mapping[tuple[str, str], Group]) -> Load:
    """Python's numbers for 20 ranks, and the saved ones for smaller decks."""

    def load(family: str, size: int, kind: str, timing: str) -> Group:
        if (family, size) == TARGET:
            return python[kind, timing]
        return load_saved(family, size, kind, timing)

    return load


def eight_numbers(groups: Mapping[tuple[str, str], Group]) -> dict:
    """What tests 6 and 9 read: [number, timing]."""
    found: dict[tuple[str, str], float | None] = {}
    for timing in TIMINGS:
        simple = three_numbers(list(groups["simple", timing].seeds))
        found |= {(name, timing): value for name, value in simple.items()}
        found[SAFE, timing] = safe_rate(list(groups["resolving", timing].seeds))
    return found


def furthest(groups: Mapping[tuple[str, str], Group], repeats: Sequence[Repeat]) -> dict:
    """The largest difference between single losses, and between single costs, as shares."""
    losses: list[float] = []
    costs: list[float] = []
    for (kind, timing), group in groups.items():
        for curves, again in zip(group.seeds, repeats, strict=True):
            losses += [abs(loss / curves.trained[i] - 1) for i, loss in again.trained.items()]
            for key in (key for key in again.losses if key[:2] == (kind, timing)):
                place, column = key[2], curves.budgets.index(key[3])
                loss, cost = (
                    curves.thinking[place][column],
                    curves.positions_per_hand[place][column],
                )
                losses.append(abs(again.losses[key] / (loss or np.nan) - 1))
                costs.append(abs(again.costs[key] / (cost or np.nan) - 1))
    return {"losses": largest(*losses), "costs": largest(*costs)}


def moved_by_nudge(plain: Sequence[Repeat], shaken: Sequence[Repeat]) -> float:
    """The largest change of a single loss in Python after the nudge, as a share."""
    return largest(
        *(
            abs(again.losses[key] / loss - 1)
            for one, again in zip(plain, shaken, strict=True)
            for key, loss in one.losses.items()
        )
    )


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


def think_longer(
    family: str, size: int, passes: int, kind: str, steps: Sequence[int] = LONGER_STEPS
) -> Longer:
    """Does the harm of a safe kind go away with more steps? The first random start."""
    game = FastGame(family, size)
    bot = game.train([passes], first_regrets(game, EVEN_START + 1))[0]
    losses = game.think(bot, kind, "once", steps).losses / game.loss(bot)
    return Longer(passes, kind, dict(zip(steps, losses.tolist(), strict=True)))


# Every check below also fails if a difference is not a number.
def check_limits(rows: Iterable[Found]) -> None:
    """Stop if a short run is further off than the plan allows for the open games."""
    for row in rows:
        if not abs(row.difference) <= proof.LIMITS[row.method]:
            raise ValueError(f"{row.family}-{row.size} disagrees: {row.method}")


def check_shares(gaps: Iterable[Gap]) -> None:
    for gap in gaps:
        if not gap.share <= SAME_LOSS:
            raise ValueError(f"OpenSpiel disagrees about {gap.game}: {gap}")


def check_pairs(pairs: Iterable[Pair]) -> None:
    for pair in pairs:
        if not pair.gap <= CLOSE_ENOUGH:
            raise ValueError(f"the two programs disagree about {pair.name} ({pair.timing}): {pair}")


def check_answers(fast: Verdicts, python: Verdicts) -> None:
    """The frozen code must say the same with Python's numbers."""
    for test, by_timing in fast.items():
        for timing, verdict in by_timing.items():
            if python[test][timing].answer != verdict.answer:
                raise ValueError(f"Python's numbers change the answer: test {test}, {timing}")


def check_longer(rows: Iterable[Longer]) -> None:
    for row in rows:
        if not row.ratios[max(row.ratios)] <= ALMOST_SAFE:
            raise ValueError(f"{row.kind} still hurts after its most steps: {row}")


def percent(share: float) -> str:
    return f"{100 * share:.2g}%"


def pairs_table(pairs: Sequence[Pair]) -> str:
    rows = [
        [
            NAMES[pair.name],
            WAYS[pair.timing],
            f"{pair.fast:.5g} ({number(pair.low)} to {number(pair.high)})",
            f"{pair.python:.5g}",
            f"{pair.nudged:.5g}",
            percent(pair.gap),
        ]
        for name in NAMES
        for pair in pairs
        if pair.name == name
    ]
    head = ["Number", "Thinking", "Fast solver", "Python", "Python, nudged", "Gap"]
    return table(head, rows)


def openspiel_table(gaps: Sequence[Gap]) -> str:
    """The real runs of the other two games."""
    rows = []
    for game, kind, timing in dict.fromkeys((gap.game, gap.kind, gap.timing) for gap in gaps):
        some = [gap for gap in gaps if (gap.game, gap.kind, gap.timing) == (game, kind, timing)]
        words = f"{KIND_WORDS[kind]}, {WAYS[timing]}" if kind else "none"
        passes = ", ".join(f"{gap.passes:,}" for gap in some)
        rows.append([game_words(game), words, passes, percent(largest(*(x.share for x in some)))])
    head = ["Game", "Thinking", "Bots with this many passes", "Largest difference in loss"]
    return table(head, rows)


def longer_table(rows: Sequence[Longer]) -> str:
    """Loss with thinking divided by loss without it, for more and more steps."""
    steps = list(rows[0].ratios)
    lines = [
        [f"{row.passes:,}", KIND_WORDS[row.kind], *(number(row.ratios[n]) for n in steps)]
        for row in rows
    ]
    return table(["Passes of training", "Kind", *(f"{n:,} steps" for n in steps)], lines)


def report(
    short: Sequence[Found],
    pairs: Sequence[Pair],
    worst: Mapping,
    others: Sequence[Gap],
    longer: Sequence[Longer],
) -> list[str]:
    check_limits(short)
    check_pairs(pairs)
    check_shares(others)
    check_longer(longer)
    rows = [{**one._asdict(), "game": f"{one.family}-{one.size}"} for one in short]
    return [
        "# Is the fast solver right on the locked games too?",
        f"Made by `scripts/check_locked.py` for solver version `{built_version()}`. Before the "
        "locked games were opened, only random and perfect play could be compared there "
        "([solver_checks.md](solver_checks.md)). These checks came afterwards. The script stops if "
        "two programs disagree by more than a small limit.",
        "**The eight numbers of tests 6 and 9.** The package's own Python shares no code with the "
        "fast solver. For all 20 random starts of Leduc with 20 ranks it repeated the training, "
        "and the thinking that these numbers are read from: every budget for the weak bot, and "
        f"{BUDGET:,} steps around the stopping point. **With Python's numbers, the frozen code "
        "gives the same answers to both tests.**",
        pairs_table(pairs),
        "The two programs round differently, and such errors grow in long runs "
        "([rounding.md](rounding.md)). So they agree closely, not exactly: single losses differ by "
        f"at most {percent(worst['losses'])}, costs by at most {percent(worst['costs'])}. To see "
        "what rounding alone can do, Python ran twice, the second time with starts nudged by about "
        f"one part in 10^15. Its single losses then moved by up to {percent(worst['nudge'])}. The "
        "last column is the gap between the programs, as a share of the way to the nearer end of "
        f"the 95% interval. The script stops above {CLOSE_ENOUGH:.0%}. My first limit was a guess, "
        "0.1% of each number. The first row missed it, so I looked for the cause, found rounding, "
        "and tied the limit to the interval instead.",
        "**Real bots of the other two games**, scored by OpenSpiel: the first random start, "
        f"{BUDGET:,} steps per plan. The difference is a share of the loss in the results files.",
        openspiel_table(others),
        f"**Safe thinking in {game_words('{}-{}'.format(*LONGER_GAME))}.** After {BUDGET:,} steps "
        "resolving makes strong bots clearly worse there. In theory a safe plan only does harm if "
        "it is not solved far enough. That is what happens here: the table shows the loss with "
        "thinking divided by the loss without it, for the first random start, thinking once. The "
        "better the bot, the more steps a safe plan needs.",
        longer_table(longer),
        "**Short runs.** For Liar's Dice and Goofspiel a plain solver walks OpenSpiel's own games "
        "one history at a time. It is slow, so these runs are much shorter than for the open "
        "games. Differences are in chips per hand, for costs a share of the cost.",
        short_table(rows),
    ]


def all_short_runs(pool: ProcessPoolExecutor, plan: Mapping) -> list:
    """The slow plain solver gets one job for each kind of thinking."""
    jobs = []
    for family, runs in reversed(PLAIN_RUNS.items()):  # the slowest first
        size = plan["games"][family]["locked"][0]
        jobs += [pool.submit(with_plain_python, family, size, runs, (kind,)) for kind in KINDS]
    return [*jobs, pool.submit(with_python_leduc, TARGET[1])]


def interval_of(name: str, timing: str) -> tuple[float, float]:
    """The 95% interval of one of the eight numbers, from the fast solver's results."""
    low, high = limits(load_saved, "{}-{}".format(*TARGET), name, timing)
    if low is None or high is None:
        raise ValueError(f"{name} ({timing}) has no interval to compare with")
    return low, high


def compare(groups: Mapping[tuple[str, str], Group], runs: Sequence[list[Repeat]]) -> list[Pair]:
    """The eight numbers from the fast solver, from Python, and from Python after a nudge."""
    python, shaken = (
        {
            key: Group([with_python(*both, *key) for both in zip(group.seeds, run, strict=True)])
            for key, group in groups.items()
        }
        for run in runs
    )
    prediction = read_prediction((ROOT / PREDICTION).read_text())
    check_answers(*(frozen_verdicts(load, prediction) for load in (load_saved, load_with(python))))
    fast, second, third = (eight_numbers(found) for found in (groups, python, shaken))
    return [
        Pair(name, way, fast[name, way], *ends, second[name, way], third[name, way])
        for name, way in fast
        for ends in [interval_of(name, way)]
    ]


def as_content(
    short: Sequence[Found],
    pairs: Sequence[Pair],
    worst: Mapping,
    others: Sequence[Gap],
    longer: Sequence[Longer],
) -> dict:
    """Everything the report says, for the results file."""
    return {
        "solver": built_version(),
        "eight_numbers": [pair._asdict() for pair in pairs],
        "largest_differences": worst,
        "openspiel": [gap._asdict() for gap in others],
        "longer": [row._asdict() for row in longer],
        "short": [one._asdict() for one in short],
    }


def from_content(content: Mapping) -> tuple:
    """The same, read back from the results file."""
    if content["solver"] != built_version():
        raise ValueError("these checks were made with another version of the solver")
    longer = [
        Longer(row["passes"], row["kind"], {int(n): ratio for n, ratio in row["ratios"].items()})
        for row in content["longer"]
    ]
    return (
        [Found(**row) for row in content["short"]],
        [Pair(**row) for row in content["eight_numbers"]],
        content["largest_differences"],
        [Gap(**row) for row in content["openspiel"]],
        longer,
    )


def measure() -> dict:
    """Run every check."""
    plan = json.loads((ROOT / "plan.json").read_text())
    family, ranks = TARGET
    groups = {
        (kind, timing): load_saved(family, ranks, kind, timing)
        for kind in SCORED_KINDS
        for timing in TIMINGS
    }
    wanted = {key: deciding(key[0], group) for key, group in groups.items()}
    others = [(f, n) for f, setup in plan["games"].items() for n in setup["locked"] if f != family]
    seeds = [seed for seed in seeds_of(plan, "full") if seed != EVEN_START]
    levels = plan["training"]["full"]["levels"]
    with ProcessPoolExecutor(CORES) as pool:
        short = all_short_runs(pool, plan)
        scored = [pool.submit(score_with_openspiel, *game, SCORED_PLACES) for game in others]
        thinks = [
            pool.submit(think_longer, *LONGER_GAME, passes, kind)
            for passes in LONGER_PASSES
            for kind in SAFER
        ]
        plain, shaken = (
            repeat_all(pool, ranks, seeds, levels, wanted, shake) for shake in (False, True)
        )
        # each job of the plain solver checks the training again, which gives the very same row
        found = list(dict.fromkeys(one for job in short for one in job.result()))
        gaps = [gap for job in scored for gap in job.result()]
        longer = [job.result() for job in thinks]
    worst = {**furthest(groups, plain), "nudge": moved_by_nudge(plain, shaken)}
    return as_content(found, compare(groups, [plain, shaken]), worst, gaps, longer)


def main() -> None:
    again = sys.argv[1:] == ["report"]
    content = json.loads((RESULTS / "locked_checks.json").read_text()) if again else measure()
    print(save("locked_checks", content, report(*from_content(content))))


if __name__ == "__main__":
    main()
