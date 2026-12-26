"""Is the last fold or call really to blame, or is it thinking again there? And for strong bots?

results/last_call.md says: with simple thinking before every move and 1,024 steps, weak bots are
worse off than without thinking, unless they keep their trained answer at the last fold or call. A
strict reviewer asked for two more comparisons, and here they are:
- The bot thinks once, at the start of round two.
- The bot thinks before every move, but at its last fold or call it does not think again. There it
  follows the plan from the start of round two.
The same is asked for strong bots. Nobody predicted anything about this, so it describes and does
not test.

Usage: ./run python scripts/last_call_control.py          all fourteen decks (4 cores, half an hour)
       ./run python scripts/last_call_control.py report   only rewrites the report
Writes results/last_call_control.json and results/last_call_control.md.
"""

import json
import os
import sys
import time
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

from overthink.fast import built_version
from overthink.guesses import NEW_DECKS
from overthink.intervals import Interval
from overthink.last_call import KEPT, LAST_CALL, LEVELS, keep_old, require_guess
from overthink.leduc import make_leduc
from overthink.leduc_layout import from_fast, to_fast
from overthink.measures import STRONG_SHARE, WEAK_SHARE, Curves, Read, bot_at, ratio
from overthink.patterns import MANY_STEPS
from overthink.sweep import first_regrets, open_game, tidy
from overthink.tables import RESULTS, Group, game_words, measure, number, save, show, table
from scripts.last_call import known_decks

NAME = "last_call_control"
CORES = min(4, int(os.environ.get("CORES", 4)))
SEEDS = range(1, 21)  # the random starts of the plan
RAISED = (2, 3, 4, 5)  # places in round two where the bot answers a raise, see ROUND_TREE

NESTED = "thinks before every move"
TRAINED_LAST = "the same, but its last fold or call is the trained one"
PLANNED_LAST = "the same, but its last fold or call is from the plan at the start of round two"
TRAINED_RAISED = "the same, but every answer to a raise is the trained one"
ONCE = "thinks once, at the start of round two"
WAYS_TO_PLAY = (NESTED, TRAINED_LAST, PLANNED_LAST, TRAINED_RAISED, ONCE)


class Kind(NamedTuple):
    """Weak or strong bots."""

    share: float  # of what random play loses
    levels: tuple[int, ...]  # passes of training. Every such bot lies between two of these


KINDS = {
    "weak": Kind(WEAK_SHARE, LEVELS),
    "strong": Kind(STRONG_SHARE, (96, 128, 192, 256, 384, 512, 768)),
}

Start = dict[str, list[float]]  # losses at each level: "trained", and for every way to play
Runs = dict[int, dict[str, list[Start]]]  # [ranks][weak or strong]
Ratios = Mapping[str, Interval | None]


def run_start(ranks: int, seed: int, levels: Sequence[int]) -> Start:
    """Train one bot, let it think, and score every way to play at each level of training."""
    require_guess(ranks)
    game, leduc = open_game("leduc", ranks), make_leduc(ranks)
    found: Start = {"trained": [], **{way: [] for way in WAYS_TO_PLAY}}
    for flat in game.train(list(levels), first_regrets(game, seed)):
        old = from_fast(leduc, flat)
        nested, once = (
            from_fast(leduc, game.think(flat, "simple", timing, [MANY_STEPS]).strategies[0])
            for timing in ("every_move", "once")
        )
        bots = {
            NESTED: nested,
            TRAINED_LAST: keep_old(old, nested, KEPT[LAST_CALL]),
            PLANNED_LAST: keep_old(once, nested, KEPT[LAST_CALL]),
            TRAINED_RAISED: keep_old(old, nested, RAISED),
            ONCE: once,
        }
        found["trained"].append(float(game.loss(flat)))
        for way, bot in bots.items():
            found[way].append(float(game.loss(to_fast(leduc, bot))))
    return found


def group(ranks: int, kind: str, starts: Sequence[Start], way: str) -> Group:
    """The results in the form that the plan's measures read."""
    game, levels = open_game("leduc", ranks), KINDS[kind].levels
    random_play = float(game.loss(game.random_play()))
    return Group(
        [
            Curves(
                levels=levels,
                budgets=(MANY_STEPS,),
                random_play_loss=random_play,
                trained=tuple(start["trained"]),
                thinking=tuple((loss,) for loss in start[way]),
                positions_per_level=2.0 * game.positions,
                positions_per_hand=((None,),) * len(levels),
            )
            for start in starts
        ]
    )


def ratio_at(share: float) -> Read:
    """A bot's loss with thinking, divided by its loss without."""

    def read(curves: Curves) -> float | None:
        bot = bot_at(curves, share)
        return ratio(bot, MANY_STEPS) if bot else None

    return read


def ratios_of(ranks: int, kind: str, starts: Sequence[Start]) -> Ratios:
    read = ratio_at(KINDS[kind].share)
    return {way: measure(group(ranks, kind, starts, way), read) for way in WAYS_TO_PLAY}


def span(ratios: Mapping[int, Ratios], way: str) -> str:
    """From the lowest to the highest middle value of all decks."""
    cells = [row[way] for row in ratios.values()]
    middles = sorted(cell.centre for cell in cells if cell is not None)
    if len(middles) < len(cells):
        raise ValueError(f"a deck has no value: {way}")
    return f"{number(middles[0])} to {number(middles[-1])}"


def part(kind: str, ratios: Mapping[int, Ratios]) -> list[str]:
    """The table for weak or for strong bots, and what it says."""
    rows = [
        [game_words(f"leduc-{ranks}"), *(show(row[way]) for way in WAYS_TO_PLAY)]
        for ranks, row in ratios.items()
    ]
    return [
        f"## {kind.capitalize()} bots",
        f"They lose {KINDS[kind].share:.1%} of what random play loses. Thinking before every move "
        f"makes that {span(ratios, NESTED)} times as much. With the trained answer at the last "
        f"fold or call it is {span(ratios, TRAINED_LAST)} times, and with the answer from the plan "
        f"at the start of round two {span(ratios, PLANNED_LAST)} times. Thinking once: "
        f"{span(ratios, ONCE)} times.",
        table(["Game", *WAYS_TO_PLAY], rows),
    ]


def report(runs: Runs) -> tuple[dict, list[str]]:
    ratios = {
        kind: {ranks: ratios_of(ranks, kind, starts[kind]) for ranks, starts in runs.items()}
        for kind in KINDS
    }
    parts = [
        "# Is the last fold or call to blame, or thinking again there?",
        f"Made by `scripts/{NAME}.py`. Leduc, simple thinking with {MANY_STEPS:,} steps. The "
        "numbers are the bot's loss divided by its loss without thinking, so below 1 thinking "
        'helps. "Last fold or call": the bot raised in round two, and was raised again. '
        f"{len(SEEDS)} random starts, 95% intervals in brackets. Nobody predicted this, so it "
        "describes and does not test. It adds to [last_call.md](last_call.md).",
        *(words for kind in KINDS for words in part(kind, ratios[kind])),
    ]
    content = {
        "solver": built_version(),
        "ratios": {
            kind: {
                f"leduc-{ranks}": {way: cell and cell._asdict() for way, cell in row.items()}
                for ranks, row in decks.items()
            }
            for kind, decks in ratios.items()
        },
        "runs": {
            str(ranks): {kind: [tidy(start) for start in some] for kind, some in starts.items()}
            for ranks, starts in runs.items()
        },
    }
    return content, parts


def read_saved() -> Runs:
    """Decks that this solver already ran."""
    path = RESULTS / f"{NAME}.json"
    if not path.exists():
        return {}
    content = json.loads(path.read_text())
    if content["solver"] != built_version():
        return {}
    return {int(ranks): starts for ranks, starts in content["runs"].items()}


def run_decks(runs: Runs) -> Runs:
    began, found = time.perf_counter(), dict(runs)
    with ProcessPoolExecutor(CORES) as pool:
        for ranks in sorted([*known_decks(), *NEW_DECKS]):
            if ranks not in found:
                jobs = {
                    kind: [pool.submit(run_start, ranks, seed, bots.levels) for seed in SEEDS]
                    for kind, bots in KINDS.items()
                }
                found[ranks] = {kind: [job.result() for job in some] for kind, some in jobs.items()}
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
