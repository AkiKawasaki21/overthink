"""Why does the usual start of CFR+ train worse poker bots than our random starts?

From the usual start every regret is zero, so in the first pass every hand plays the same even mix.
Our starts give every hand its own random mix in the first pass. In Leduc with 4 or more ranks they
train better bots, see results/usual_start.md. The author's second reviewer had an idea why: from
the usual start all hands of a spot move in step. A spot is one decision: what both players see.

Two tests of this idea, written down and pushed before they were run:

1. All hands of a spot share one random first mix. Then they are in step again, and much of what our
   starts gain must be gone. It holds in a deck if the whole 95% interval of the share that is gone
   lies above zero. (The reviewer saw this with 6, 10 and 14 ranks, in its own solver.)
2. The first pass is the usual one. After it, the regrets of every hand are multiplied by a random
   number of its own. What a hand plays next stays the same. Only how long it sticks to it changes,
   so the hands are no longer in step. This alone must train better bots than the usual start, and
   also better ones than a single random number for all hands of a spot. It holds in a deck if both
   whole intervals say so.

The idea holds if each test holds in at least 90% of the 13 decks with 4 or more ranks, as for the
guesses in GUESSES.md. It is the whole reason only if nothing is left of the gain in test 1.

Usage: ./run python scripts/in_step.py          all runs (4 cores, about a minute)
       ./run python scripts/in_step.py report   only rewrites the report
Writes results/in_step.json and results/in_step.md.
"""

import json
import math
import os
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path
from statistics import mean
from typing import NamedTuple

import numpy as np

from overthink.fast import built_version
from overthink.intervals import Interval, interval, on_log_scale
from overthink.leduc import Leduc, Strategy, make_leduc, round_shapes
from overthink.leduc_layout import to_fast
from overthink.runs import EVEN_START
from overthink.solver import TINY, normalise, start_training, train
from overthink.sweep import open_game, tidy
from overthink.tables import RESULTS, game_words, number, save, show, table
from scripts.other_training import decks
from scripts.usual_start import EXCEPTION, SETTLED

ROOT = Path(__file__).resolve().parent.parent
NAME = "in_step"
CORES = min(4, int(os.environ.get("CORES", 4)))
SEEDS = range(1, 21)  # the random starts of the plan
ENOUGH = 0.9  # share of the decks in which a test must hold
USUAL = "the usual start"
OWN_MIX, SHARED_MIX = "own mix", "one mix for a spot"
UNTOUCHED, OWN_AMOUNT = "usual first pass", "own amount"
SPOT_AMOUNT, ONE_AMOUNT = "one amount for a spot", "one amount for all"
MIXES, AMOUNTS = (OWN_MIX, SHARED_MIX), (OWN_AMOUNT, SPOT_AMOUNT, ONE_AMOUNT)
FIXED = (USUAL, UNTOUCHED)  # no luck in these, so one run is enough
Shape = tuple[int, ...]  # [move, ..., hand]
Runs = Mapping[int, Mapping[str, Sequence[float]]]  # [ranks][kind of start][random start]


class Deck(NamedTuple):
    """What a deck says. Every gain is the loss from the usual start, divided by the typical loss
    from this kind of start. Above 1, this kind of start trains better bots."""

    gain: dict[str, Interval]
    gone: Interval  # share of the gain of own mixes that is gone with a shared mix, on a log scale
    own_over_spot: Interval  # gain from own amounts, divided by that from amounts for a spot


def each(shapes: Strategy, make: Callable[[Shape], np.ndarray]) -> Strategy:
    """The same work for every block of decisions, in the order of `start_training`."""
    return Strategy(*(tuple(make(shape) for shape in some) for some in shapes))


@cache
def after_one_pass(ranks: int) -> Strategy:
    """The regrets after the first pass of the usual start."""
    leduc = make_leduc(ranks)
    return train(leduc, start_training(leduc), 1).regrets


def amounts(leduc: Leduc, kind: str, rng: np.random.Generator) -> Strategy:
    """One random number, 1 on average, for each hand, for each spot, or for the whole game."""
    alone = np.array(rng.exponential())

    def make(shape: Shape) -> np.ndarray:
        if kind == OWN_AMOUNT:
            return rng.exponential(size=(1, *shape[1:]))
        return rng.exponential(size=(1, *shape[1:-1], 1)) if kind == SPOT_AMOUNT else alone

    return each(round_shapes(leduc), make)


def begin(ranks: int, kind: str, seed: int) -> np.ndarray:
    """The regrets that training begins with, for the fast solver."""
    leduc, rng = make_leduc(ranks), np.random.default_rng(seed)
    if kind in MIXES:
        shared = kind == SHARED_MIX

        def mix(shape: Shape) -> np.ndarray:
            drawn = rng.exponential(size=(*shape[:-1], 1) if shared else shape)
            return np.broadcast_to(TINY * drawn, shape)

        return to_fast(leduc, each(round_shapes(leduc), mix))
    regrets = after_one_pass(ranks)
    if kind != UNTOUCHED:
        factors = amounts(leduc, kind, rng)
        pairs = (zip(a, b, strict=True) for a, b in zip(regrets, factors, strict=True))
        regrets = Strategy(*(tuple(one * other for one, other in some) for some in pairs))
    return to_fast(leduc, regrets)


def sizes() -> list[int]:
    """Decks where the usual start trains worse bots."""
    return [int(deck.removeprefix("leduc-")) for deck in decks() if deck != EXCEPTION]


def levels() -> list[int]:
    """Passes of training of the plan, from the point where the starts are compared."""
    plan = json.loads((ROOT / "plan.json").read_text())
    return [level for level in plan["training"]["full"]["levels"] if level >= SETTLED]


def losses(ranks: int, first: np.ndarray | None) -> list[float]:
    game = open_game("leduc", ranks)
    return [float(game.loss(bot)) for bot in game.train(levels(), first)]


def typical(some: Iterable[float]) -> float:
    """The average on a log scale."""
    return math.exp(mean(map(math.log, some)))


def run_start(ranks: int, seed: int) -> dict[str, float]:
    """For each kind of start: the loss without thinking, averaged over the levels of training."""
    kinds = FIXED if seed == EVEN_START else (*MIXES, *AMOUNTS)
    return {
        kind: typical(losses(ranks, None if kind == USUAL else begin(ranks, kind, seed)))
        for kind in kinds
    }


def gains(plain: float, some: Sequence[float]) -> list[float]:
    """For each random start: how much better its bots are, on a log scale."""
    return [math.log(plain / loss) for loss in some]


def share_gone(own: Sequence[float], shared: Sequence[float]) -> Interval:
    """The share of the gain from own mixes that is gone with a shared mix."""
    pairs = list(zip(own, shared, strict=True))
    return interval(pairs, lambda some: 1 - mean(b for _, b in some) / mean(a for a, _ in some))


def average(some: Sequence[float]) -> Interval:
    return on_log_scale(interval(some, mean))


def deck_of(runs: Mapping[str, Sequence[float]]) -> Deck:
    """Random amounts begin after one usual pass, so they are compared with the usual start when it
    is stopped and restarted there."""
    found = {
        kind: gains(runs[USUAL if kind in MIXES else UNTOUCHED][0], runs[kind])
        for kind in (*MIXES, *AMOUNTS)
    }
    apart = [a - b for a, b in zip(found[OWN_AMOUNT], found[SPOT_AMOUNT], strict=True)]
    return Deck(
        {kind: average(some) for kind, some in found.items()},
        share_gone(found[OWN_MIX], found[SHARED_MIX]),
        average(apart),
    )


def first_test(deck: Deck) -> bool:
    return deck.gone.low > 0


def second_test(deck: Deck) -> bool:
    return deck.gain[OWN_AMOUNT].low > 1 and deck.own_over_spot.low > 1


def holds(right: int, asked: int) -> bool:
    return right >= ENOUGH * asked


def openers(ranks: int) -> int:
    """How many hands open with a raise in the second pass of the usual start. The others check."""
    _check, raises = normalise(after_one_pass(ranks).round1[0])
    if set(np.unique(raises)) - {0.0, 1.0}:
        raise ValueError("some hand mixes, so hands cannot be counted")
    return int(raises.sum())


def check(found: Mapping[int, Deck]) -> None:
    """Stops if a sentence of the report is no longer true."""
    decks_of_all = found.values()
    claims = {
        "our starts train better bots in every deck": all(
            deck.gain[OWN_MIX].low > 1 for deck in decks_of_all
        ),
        "sharing a mix costs part of the gain in every deck": all(map(first_test, decks_of_all)),
        "but never all of it": all(
            deck.gone.high < 1 and deck.gain[SHARED_MIX].low > 1 for deck in decks_of_all
        ),
        "random amounts bring nothing in any deck": all(
            deck.gain[kind].centre < 1 for deck in decks_of_all for kind in AMOUNTS
        ),
        "only few hands raise in the second pass": all(openers(n) <= n / 8 for n in found),
    }
    if wrong := [words for words, true in claims.items() if not true]:
        raise ValueError(f"the numbers no longer say that {'; that '.join(wrong)}")


def span(values: Sequence[float], words: Callable[[float], str] = number) -> str:
    return f"{words(min(values))} to {words(max(values))}"


def percent(share: float) -> str:
    return f"{share:.0%}"


def report(runs: Runs) -> tuple[dict, list[str]]:
    found = {ranks: deck_of(some) for ranks, some in runs.items()}
    check(found)
    right = [sum(map(test, found.values())) for test in (first_test, second_test)]
    restart = [some[USUAL][0] / some[UNTOUCHED][0] for some in runs.values()]
    raisers = [openers(ranks) for ranks in found]
    clearly = [average(gains(one[USUAL][0], one[OWN_AMOUNT])).low > 1 for one in runs.values()]
    harm = [deck.gain[OWN_AMOUNT].high < 1 for deck in found.values()]
    rows = [
        [
            game_words(f"leduc-{ranks}"),
            *(show(deck.gain[kind]) for kind in MIXES),
            "{} ({} to {})".format(*map(percent, deck.gone)),
            *(show(deck.gain[kind]) for kind in AMOUNTS),
        ]
        for ranks, deck in found.items()
    ]
    heads = [
        "Deck",
        "Every hand its own mix (our starts)",
        "One mix for all hands of a spot",
        "Share of the gain that is gone",
        "Usual first pass, then an own amount for every hand",
        "One amount for all hands of a spot",
        "One amount for the whole game",
    ]
    gone, own = [deck.gone.centre for deck in found.values()], OWN_AMOUNT
    parts = [
        "# Why does the usual start train worse poker bots?",
        f"Made by `scripts/{NAME}.py`. CFR+ usually begins with the same even mix for every hand. "
        "Our starts give every hand its own random mix. That decides only the first pass, but in "
        "Leduc with 4 or more ranks our bots stay better for as long as we trained. The table says "
        "how many times as much the usual start loses, without thinking, on average over "
        f"{SETTLED} to {levels()[-1]:,} passes. {len(SEEDS)} random starts, 95% intervals in "
        "brackets.",
        "**The idea, from the author's second Claude:** from the usual start all hands of a spot "
        f"move in step. Look at its second pass: at most {max(raisers)} hands open with a raise, "
        "and all others check. I wrote down two tests before I ran them. The idea needed both, so "
        "it is **only partly right**.",
        f"1. **One random mix for all hands of a spot: right in {right[0]} of {len(found)} "
        f"decks.** {span(gone, percent)} of the gain is gone then. So much of the gain comes from "
        "hands that begin differently from each other. But not all of it.",
        f"2. **Random amounts after a usual first pass: right in {right[1]} of {len(found)} "
        "decks.** Here the regrets of every hand are multiplied by a random number of its own. "
        "That changes how long a hand sticks to its choice, but not what it plays next. It does "
        f"not help. In {sum(harm)} decks it clearly does a little harm: without these numbers, "
        f"the same start loses only {span([deck.gain[own].centre for deck in found.values()])} "
        "times as much. Even next to the plain usual start, which has one pass less, they clearly "
        f"help in only {sum(clearly)} decks.",
        "So a part of the reason stays open.",
        table(heads, rows),
        "The last three columns compare with the usual start when it is stopped after its first "
        f"pass and goes on from there. That alone changes its loss by a factor of {span(restart)}, "
        "because it adds one pass.",
    ]
    content = {
        "solver": built_version(),
        "right": {"shared_mix": right[0], "own_amount": right[1], "asked": len(found)},
        "holds": holds(right[0], len(found)) and holds(right[1], len(found)),
        "openers": {f"leduc-{ranks}": openers(ranks) for ranks in found},
        "decks": {
            f"leduc-{ranks}": {
                "gain": {kind: one._asdict() for kind, one in deck.gain.items()},
                "gone": deck.gone._asdict(),
                "own_over_spot": deck.own_over_spot._asdict(),
            }
            for ranks, deck in found.items()
        },
        "runs": {str(ranks): tidy(dict(some)) for ranks, some in runs.items()},
    }
    return content, parts


def read_saved() -> Runs:
    content = json.loads((RESULTS / f"{NAME}.json").read_text())
    if content["solver"] != built_version():
        raise ValueError("another solver made the saved runs")
    return {int(ranks): some for ranks, some in content["runs"].items()}


def run_all() -> Runs:
    tasks = [(ranks, seed) for ranks in sizes() for seed in (EVEN_START, *SEEDS)]
    with ProcessPoolExecutor(CORES) as pool:
        starts = dict(zip(tasks, pool.map(run_start, *zip(*tasks, strict=True)), strict=True))
    return {
        ranks: {
            kind: [starts[ranks, seed][kind] for seed in ([EVEN_START] if kind in FIXED else SEEDS)]
            for kind in (*FIXED, *MIXES, *AMOUNTS)
        }
        for ranks in sizes()
    }


def main() -> int:
    words = sys.argv[1:]
    if words not in ([], ["report"]):
        print(__doc__)
        return 2
    print(save(NAME, *report(read_saved() if words else run_all())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
