"""Does the last fold or call also carry the harm for strong bots?

scripts/last_call.py asks this for weak bots, and guess (d) is about them. Here it is asked for
bots that lose only 0.1% of what random play loses. Nobody predicted anything about these, so it is
a description and not a test.

Usage: ./run python scripts/strong_last_call.py          all fourteen decks (4 cores)
       ./run python scripts/strong_last_call.py report   only rewrites the report
Writes results/strong_last_call.json and results/strong_last_call.md.
"""

import json
import os
import sys
import time
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor

from overthink.fast import built_version
from overthink.guesses import NEW_DECKS
from overthink.intervals import Interval
from overthink.last_call import KEPT, LAST_CALL, keep_old, require_guess
from overthink.leduc import make_leduc
from overthink.leduc_layout import from_fast, to_fast
from overthink.measures import STRONG_SHARE, Curves, Read, bot_at, ratio
from overthink.patterns import MANY_STEPS
from overthink.sweep import first_regrets, open_game, tidy
from overthink.tables import RESULTS, Group, game_words, measure, number, save, show, table
from scripts.last_call import known_decks

NAME = "strong_last_call"
CORES = min(4, int(os.environ.get("CORES", 4)))
SEEDS = range(1, 21)  # the random starts of the plan
LEVELS = (96, 128, 192, 256, 384, 512, 768)  # passes. Every strong bot is between two of these
ANSWERS = "every answer to a raise"
PLACES = {**KEPT, ANSWERS: (2, 3, 4, 5)}  # where the bot keeps its trained answer


Start = dict[str, list[float]]  # losses at each level: "trained", and for every place kept
Ratios = Mapping[str, Interval | None]


def run_start(ranks: int, seed: int, levels: Sequence[int] = LEVELS) -> Start:
    """Train one bot, let it think before every move, and score it with some old answers kept."""
    require_guess(ranks)
    game, leduc = open_game("leduc", ranks), make_leduc(ranks)
    found: Start = {"trained": [], **{where: [] for where in PLACES}}
    for flat in game.train(list(levels), first_regrets(game, seed)):
        old = from_fast(leduc, flat)
        plan = game.think(flat, "simple", "every_move", [MANY_STEPS]).strategies[0]
        new = from_fast(leduc, plan)
        found["trained"].append(float(game.loss(flat)))
        for where, places in PLACES.items():
            found[where].append(float(game.loss(to_fast(leduc, keep_old(old, new, places)))))
    return found


def group(ranks: int, starts: Sequence[Start], where: str) -> Group:
    """The results in the form that the plan's measures read."""
    game = open_game("leduc", ranks)
    random_play = float(game.loss(game.random_play()))
    return Group(
        [
            Curves(
                levels=LEVELS,
                budgets=(MANY_STEPS,),
                random_play_loss=random_play,
                trained=tuple(start["trained"]),
                thinking=tuple((loss,) for loss in start[where]),
                positions_per_level=2.0 * game.positions,
                positions_per_hand=((None,),) * len(LEVELS),
            )
            for start in starts
        ]
    )


def strong_ratio() -> Read:
    """A strong bot's loss with thinking, divided by its loss without."""

    def read(curves: Curves) -> float | None:
        bot = bot_at(curves, STRONG_SHARE)
        return ratio(bot, MANY_STEPS) if bot else None

    return read


def ratios_of(ranks: int, starts: Sequence[Start]) -> Ratios:
    return {where: measure(group(ranks, starts, where), strong_ratio()) for where in PLACES}


def report(runs: Mapping[int, Sequence[Start]]) -> tuple[dict, list[str]]:
    ratios = {ranks: ratios_of(ranks, starts) for ranks, starts in runs.items()}
    rows = [
        [game_words(f"leduc-{ranks}"), *(show(row[where]) for where in PLACES)]
        for ranks, row in ratios.items()
    ]
    middles = {
        where: sorted(cell.centre for row in ratios.values() if (cell := row[where]) is not None)
        for where in PLACES
    }
    spans = {
        where: f"{number(some[0])} to {number(some[-1])}" if some else "nothing"
        for where, some in middles.items()
    }
    parts = [
        "# Does the last fold or call also carry the harm for strong bots?",
        f"Made by `scripts/{NAME}.py`. Leduc. Simple thinking before every move with "
        f"{MANY_STEPS:,} steps, for bots that lose {STRONG_SHARE:.1%} of what random play loses. "
        "The numbers are the bot's loss divided by its loss without thinking. Each column keeps "
        "the trained answer at one kind of decision in round two and uses the new plan everywhere "
        f"else, as in [last_call.md](last_call.md). {len(SEEDS)} random starts, 95% intervals in "
        "brackets. Nobody predicted this, so it describes and does not test.",
        table(["Game", *(f"Keeps: {where}" for where in PLACES)], rows),
        f"**No single decision is to blame here.** Long thinking makes strong bots lose "
        f"{spans['nowhere']} times as much. If they keep their trained answer at the last fold or "
        f"call, it is still {spans[LAST_CALL]} times. If they keep it at every answer to a raise, "
        f"it is {spans[ANSWERS]} times.",
    ]
    content = {
        "solver": built_version(),
        "ratios": {
            f"leduc-{ranks}": {where: cell and cell._asdict() for where, cell in row.items()}
            for ranks, row in ratios.items()
        },
        "runs": {str(ranks): [tidy(start) for start in starts] for ranks, starts in runs.items()},
    }
    return content, parts


def read_saved() -> dict[int, list[Start]]:
    """Decks that this solver already ran."""
    path = RESULTS / f"{NAME}.json"
    if not path.exists():
        return {}
    content = json.loads(path.read_text())
    if content["solver"] != built_version():
        return {}
    return {int(ranks): starts for ranks, starts in content["runs"].items()}


def run_decks(runs: Mapping[int, list[Start]]) -> dict[int, list[Start]]:
    began, found = time.perf_counter(), dict(runs)
    with ProcessPoolExecutor(CORES) as pool:
        for ranks in sorted([*known_decks(), *NEW_DECKS]):
            if ranks not in found:
                found[ranks] = list(pool.map(run_start, [ranks] * len(SEEDS), SEEDS))
                print(f"[{time.perf_counter() - began:5.0f}s] {ranks} ranks", flush=True)
                save(NAME, *report(dict(sorted(found.items()))))  # this drive may disconnect
    return dict(sorted(found.items()))


def main() -> int:
    words = sys.argv[1:]
    if words not in ([], ["report"]):
        print(__doc__)
        return 2
    runs = read_saved()
    if words == ["report"]:
        if not runs:
            raise ValueError("no saved runs of this solver")
    else:
        runs = run_decks(runs)
    print(save(NAME, *report(runs)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
