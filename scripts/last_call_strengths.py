"""For which bots does the last fold or call decide whether long thinking helps?

results/last_call.md asks this for weak bots, which lose 25% of what random play loses. A strict
reviewer of the paper found in the same runs that the answer changes for better bots, and asked for
it. So this looks at nine strengths. The bots with up to 16 passes of training are those of
results/last_call.json. Better bots need more passes, and those runs are new. Nobody predicted
anything here, so it describes and does not test.

Usage: ./run python scripts/last_call_strengths.py          all fourteen decks (4 cores, 20 minutes)
       ./run python scripts/last_call_strengths.py report   only rewrites the report
Writes results/last_call_strengths.json and results/last_call_strengths.md.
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
from overthink.last_call import KEPT, LAST_CALL, LEVELS, STEPS, Losses, keep_old, require_guess
from overthink.leduc import make_leduc
from overthink.leduc_layout import from_fast, to_fast
from overthink.measures import Curves
from overthink.patterns import MANY_STEPS
from overthink.sweep import first_regrets, open_game, tidy
from overthink.tables import RESULTS, Group, game_words, measure, number, save, show, table
from scripts.last_call import known_decks
from scripts.strengths import SHARES, ratio_at

NAME = "last_call_strengths"
CORES = min(4, int(os.environ.get("CORES", 4)))
SEEDS = range(1, 21)  # the random starts of the plan
MORE_LEVELS = (24, 32, 48, 64, 96, 128)  # passes of training, after those of results/last_call.json
EVERYWHERE = "nowhere"  # the bot keeps its trained answer nowhere, so it thinks everywhere
WAYS_TO_PLAY = (EVERYWHERE, LAST_CALL)

Start = dict[str, list[float]]  # losses at each of the levels: "trained", and for each way to play
Runs = dict[int, list[Start]]  # [ranks][random start]
Ratios = Mapping[float, Mapping[str, Interval | None]]  # [strength][way to play]


def run_start(ranks: int, seed: int) -> Start:
    """Train one bot, let it think before every move, and score both ways to play."""
    require_guess(ranks)
    game, leduc = open_game("leduc", ranks), make_leduc(ranks)
    found: Start = {"trained": [], **{way: [] for way in WAYS_TO_PLAY}}
    for flat in game.train(list(MORE_LEVELS), first_regrets(game, seed)):
        old = from_fast(leduc, flat)
        new = from_fast(leduc, game.think(flat, "simple", "every_move", [MANY_STEPS]).strategies[0])
        found["trained"].append(float(game.loss(flat)))
        for way in WAYS_TO_PLAY:
            found[way].append(float(game.loss(to_fast(leduc, keep_old(old, new, KEPT[way])))))
    return found


def joined(ranks: int, few: Sequence[Losses], more: Sequence[Start], way: str) -> Group:
    """Both sets of runs of one deck as one: the same bots, with few passes and then with more."""
    game, place = open_game("leduc", ranks), STEPS.index(MANY_STEPS)
    random_play = float(game.loss(game.random_play()))
    levels = (*LEVELS, *MORE_LEVELS)
    return Group(
        [
            Curves(
                levels=levels,
                budgets=(MANY_STEPS,),
                random_play_loss=random_play,
                trained=(*early.trained, *late["trained"]),
                thinking=tuple(
                    (loss,) for loss in (*(row[place] for row in early.thinking[way]), *late[way])
                ),
                positions_per_level=2.0 * game.positions,
                positions_per_hand=((None,),) * len(levels),
            )
            for early, late in zip(few, more, strict=True)
        ]
    )


def ratios_of(ranks: int, few: Sequence[Losses], more: Sequence[Start]) -> Ratios:
    groups = {way: joined(ranks, few, more, way) for way in WAYS_TO_PLAY}
    return {
        share: {way: measure(group, ratio_at(share, MANY_STEPS)) for way, group in groups.items()}
        for share in SHARES
    }


def helped(ratios: Mapping[int, Ratios], share: float, way: str) -> int:
    """Decks in which bots of this strength lose less with long thinking than without."""
    cells = [row[share][way] for row in ratios.values()]
    if None in cells:
        raise ValueError(f"no bot at {share:.0%} in some deck")
    return sum(cell.centre < 1 for cell in cells if cell is not None)


def report(few: Mapping[int, Sequence[Losses]], more: Runs) -> tuple[dict, list[str]]:
    ratios = {ranks: ratios_of(ranks, few[ranks], starts) for ranks, starts in more.items()}
    counts = {share: {way: helped(ratios, share, way) for way in WAYS_TO_PLAY} for share in SHARES}

    def span(share: float, way: str) -> str:
        middles = sorted(cell.centre for row in ratios.values() if (cell := row[share][way]))
        return f"{number(middles[0])} to {number(middles[-1])}"

    rows = [
        [
            f"{share:.0%}",
            *(f"{counts[share][way]} of {len(ratios)}" for way in WAYS_TO_PLAY),
            *(span(share, way) for way in WAYS_TO_PLAY),
        ]
        for share in SHARES
    ]
    heads = [
        "Strength",
        "Long thinking helps in",
        "The same, if the last fold or call is the trained one",
        "Loss with thinking ÷ loss without",
        "The same, if the last fold or call is the trained one",
    ]
    kept = [
        [game_words(f"leduc-{n}"), *(show(row[share][LAST_CALL]) for share in SHARES)]
        for n, row in ratios.items()
    ]
    parts = [
        "# For which bots does the last fold or call decide?",
        f"Made by `scripts/{NAME}.py`. Leduc, simple thinking before every move with "
        f"{MANY_STEPS:,} steps, {len(SEEDS)} random starts, 95% intervals in brackets. A bot's "
        "strength is what it loses, as a share of what random play loses. A weak bot is at 25%. "
        "Below 1 thinking helps. Nobody predicted this, so it describes and does not test. It adds "
        "to [last_call.md](last_call.md) and [strengths.md](strengths.md).",
        table(heads, rows),
        "So one answer is enough to turn harm into help only for weak bots. For better bots other "
        "decisions do harm too.",
        "## Loss with thinking, divided by the loss without, if the last fold or call is the "
        "trained one",
        table(["Deck", *(f"{share:.0%}" for share in SHARES)], kept),
    ]
    content = {
        "solver": built_version(),
        "counts": {str(share): row for share, row in counts.items()},
        "ratios": {
            f"leduc-{n}": {
                str(share): {way: cell and cell._asdict() for way, cell in ways.items()}
                for share, ways in row.items()
            }
            for n, row in ratios.items()
        },
        "runs": {str(n): [tidy(start) for start in starts] for n, starts in more.items()},
    }
    return content, parts


def few_passes() -> dict[int, list[Losses]]:
    """The runs of results/last_call.json."""
    runs = json.loads((RESULTS / "last_call.json").read_text())["runs"]
    return {int(ranks): [Losses(*start) for start in starts] for ranks, starts in runs.items()}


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
                found[ranks] = list(pool.map(run_start, [ranks] * len(SEEDS), SEEDS))
                print(f"[{time.perf_counter() - began:5.0f}s] {ranks} ranks", flush=True)
                save(NAME, *report(few_passes(), dict(sorted(found.items()))))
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
    print(save(NAME, *report(few_passes(), runs)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
