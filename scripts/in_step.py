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

Usage: ./run python scripts/in_step.py    (about a minute)
Writes results/in_step.json and results/in_step.md.
"""

import json
import math
from collections.abc import Callable, Mapping, Sequence
from functools import cache
from pathlib import Path
from statistics import mean
from typing import NamedTuple

import numpy as np

from overthink.intervals import Interval, interval, on_log_scale
from overthink.leduc import Leduc, Strategy, make_leduc, round_shapes
from overthink.leduc_layout import to_fast
from overthink.solver import TINY, start_training, train
from overthink.sweep import open_game
from overthink.tables import game_words, number, save, show, table
from scripts.other_training import decks
from scripts.usual_start import EXCEPTION, SETTLED

ROOT = Path(__file__).resolve().parent.parent
NAME = "in_step"
SEEDS = range(1, 21)  # the random starts of the plan
ENOUGH = 0.9  # share of the decks in which a test must hold
OWN_MIX, SHARED_MIX = "own mix", "one mix for a spot"
UNTOUCHED, OWN_AMOUNT = "usual first pass", "own amount"
SPOT_AMOUNT, ONE_AMOUNT = "one amount for a spot", "one amount for all"
MIXES, AMOUNTS = (OWN_MIX, SHARED_MIX), (OWN_AMOUNT, SPOT_AMOUNT, ONE_AMOUNT)
Shape = tuple[int, ...]  # [move, ..., hand]


class Deck(NamedTuple):
    """How much better our starts are, for each kind of start: the loss from the usual start
    divided by their typical loss, on average over the levels of training."""

    advantage: dict[str, Interval]
    gone: Interval  # share of the advantage of own mixes that a shared mix loses
    own_over_spot: Interval  # advantage of own amounts, divided by that of amounts for a spot
    restart: float  # the usual start, divided by itself when stopped after its first pass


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
    alone = rng.exponential()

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


def middle(some: Sequence[float]) -> float:
    """The average on a log scale, over the levels of training."""
    return mean(map(math.log, some))


def gone(own: Sequence[float], shared: Sequence[float]) -> Interval:
    """The share of the gain that is lost. Each item is one random start, on a log scale."""
    pairs = list(zip(own, shared, strict=True))
    return interval(pairs, lambda some: 1 - mean(b for _, b in some) / mean(a for a, _ in some))


def run_deck(ranks: int) -> Deck:
    usual = middle(losses(ranks, None))
    again = middle(losses(ranks, begin(ranks, UNTOUCHED, 0)))
    gains = {
        kind: [
            (usual if kind in MIXES else again) - middle(losses(ranks, begin(ranks, kind, seed)))
            for seed in SEEDS
        ]
        for kind in (*MIXES, *AMOUNTS)
    }
    apart = [a - b for a, b in zip(gains[OWN_AMOUNT], gains[SPOT_AMOUNT], strict=True)]
    return Deck(
        {kind: on_log_scale(interval(some, mean)) for kind, some in gains.items()},
        gone(gains[OWN_MIX], gains[SHARED_MIX]),
        on_log_scale(interval(apart, mean)),
        math.exp(usual - again),
    )


def first_test(deck: Deck) -> bool:
    return deck.gone.low > 0


def second_test(deck: Deck) -> bool:
    return deck.advantage[OWN_AMOUNT].low > 1 and deck.own_over_spot.low > 1


def holds(right: int, asked: int) -> bool:
    return right >= ENOUGH * asked


def report(found: Mapping[int, Deck]) -> list[str]:
    rows = [
        [
            game_words(f"leduc-{ranks}"),
            *(show(deck.advantage[kind]) for kind in MIXES),
            show(deck.gone),
            *(show(deck.advantage[kind]) for kind in AMOUNTS),
            number(deck.restart),
        ]
        for ranks, deck in found.items()
    ]
    heads = ["Deck", *MIXES, "share of the gain that is gone", *AMOUNTS, "restart"]
    return ["# Why does the usual start train worse poker bots?", table(heads, rows)]


def main() -> int:
    found = {ranks: run_deck(ranks) for ranks in sizes()}
    content = {f"leduc-{ranks}": deck._asdict() for ranks, deck in found.items()}
    print(save(NAME, content, report(found)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
