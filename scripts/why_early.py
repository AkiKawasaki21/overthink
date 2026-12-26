"""Do the new decks stop early for the reason that results/bluffs.md gives for 16 ranks?

With simple thinking, once per hand, 16 ranks stopped helping much earlier than its neighbours.
results/bluffs.md found a reason after the fact: when round one was a raise, a re-raise and a call,
the thinking bot folds too often in round two, and a perfect opponent bluffs there. Then five new
decks were run, and some of them stop early too. This makes the same check on them.

Written down before the first run: if the reason is right, then in every deck that stops before 96
passes, thinking makes bots with 96 passes worse, and it no longer does if they keep their old plan
at that one spot. In the decks that stop later, that spot changes less.

Usage: ./run python scripts/why_early.py           computes everything (a minute or two)
       ./run python scripts/why_early.py report    only rewrites the report
Reads results/bluffs.json and results/more_starts.json. Writes results/why_early.json and .md.
"""

import json
import sys
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

from overthink.guesses import NEW_DECKS
from overthink.intervals import Interval
from overthink.tables import RESULTS, save, show, table
from scripts.bluffs import CORES, NEXT_TO_IT, PASSES, ROOT, in_a_row, read, run_deck

NAME = "why_early"
BOT = "same"  # bots with 96 passes of training


class Deck(NamedTuple):
    """One deck: where thinking once stops helping, and what the one spot changes."""

    ranks: int
    stop: Interval  # passes of training
    thinks: Interval  # loss with thinking, divided by loss without
    kept: Interval  # the same, but with the old plan after a raise and a re-raise
    bluffed: Interval  # %, perfect opponent
    itself: Interval  # %, trained bot
    folds: Interval  # %, how often the thinking bot folds when such a hand raises again
    folds_itself: Interval  # %, the same without thinking

    @property
    def early(self) -> bool:
        return self.stop.centre < PASSES

    @property
    def as_expected(self) -> bool:
        """Early decks only: thinking hurts, and not if the bot keeps its old plan at that spot."""
        return self.kept.centre < 1 < self.thinks.centre

    @property
    def spot(self) -> float:
        """How much of the loss that one spot makes."""
        return self.thinks.centre / self.kept.centre


def collect(decks: Sequence[Mapping], stops: Mapping) -> list[Deck]:
    """The decks from 10 ranks up whose stopping point was measured with 200 new starts."""
    found = []
    for deck in sorted(decks, key=lambda deck: deck["ranks"]):
        name = f"leduc-{deck['ranks']}"
        if deck["ranks"] >= NEXT_TO_IT and name in stops:
            names = (
                "thinks",
                "old_after_reraise",
                "bluffed",
                "bluffs_itself",
                "folds_thinking",
                "folds_without",
            )
            values = [read(deck, BOT, name) for name in names]
            found.append(Deck(deck["ranks"], Interval(**stops[name]["new"]), *values))
    return found


def verdict(decks: Sequence[Deck]) -> str:
    """What the expectation in the first lines of this file came to."""
    early, late = ([deck for deck in decks if deck.early is side] for side in (True, False))
    right = [deck for deck in early if deck.as_expected]
    least, most = min(deck.spot for deck in early), max(deck.spot for deck in late)
    if len(right) == len(early) and least > most:
        return "**The reason holds in every deck that stops early.**"
    words = in_a_row([str(deck.ranks) for deck in right]) if right else "none of them"
    return (
        f"**The reason holds only in part.** Of the {len(early)} decks that stop early, "
        f"{len(right)} behave as expected ({words}). The spot changes the loss by a factor of "
        f"{least:.2f} at least in the early decks and {most:.2f} at most in the others."
    )


def report(decks: Sequence[Deck]) -> list[str]:
    early = [str(deck.ranks) for deck in decks if deck.early]
    rows = [
        [
            f"{deck.ranks} ranks",
            show(deck.stop),
            show(deck.thinks),
            show(deck.kept),
            f"{show(deck.bluffed)}",
            f"{show(deck.itself)}",
            f"{show(deck.folds)}",
            f"{show(deck.folds_itself)}",
        ]
        for deck in decks
    ]
    heads = [
        "Deck",
        "Passes after which thinking once stops helping",
        "Loss with thinking ÷ loss without",
        "The same, with the old plan at that spot",
        "Bluffs of a perfect opponent, %",
        "Bluffs of the trained bot, %",
        "Folds of the thinking bot, %",
        "Folds of the trained bot, %",
    ]
    return [
        "# Do the new decks stop early for the same reason as 16 ranks?",
        "Made by `scripts/why_early.py`. Leduc, simple thinking, once per hand, 1,024 steps, bots "
        f"with {PASSES} passes of training, 20 random starts, 95% intervals in brackets. The first "
        "column of numbers comes from 200 new random starts ([more_starts.md](more_starts.md)). A "
        "side question, asked after the new decks were in: it changes no answer and no guess.",
        f"**Not one odd deck, but a stretch.** With {in_a_row(early)} ranks, thinking once stops "
        f"helping before {PASSES} passes. [bluffs.md](bluffs.md) had looked at 16 ranks alone and "
        "blamed one spot: round two, after a raise, a re-raise and a call. There the thinking bot "
        "folds too often, and a perfect opponent bluffs.",
        verdict(decks),
        table(heads, rows),
        "Bluffs: how often the weakest quarter of the hands raises in round one and then calls a "
        "re-raise. Folds: how often the bot gives up when such a hand raises again in round two.",
    ]


def main() -> int:
    saved = RESULTS / f"{NAME}.json"
    if sys.argv[1:] == ["report"]:
        fresh = json.loads(saved.read_text())["decks"]
    else:
        plan = json.loads((ROOT / "plan.json").read_text())
        with ProcessPoolExecutor(CORES) as pool:  # the slowest deck first
            found = pool.map(run_deck, [plan] * len(NEW_DECKS), sorted(NEW_DECKS, reverse=True))
            fresh = sorted(found, key=lambda deck: deck["ranks"])
    known = json.loads((RESULTS / "bluffs.json").read_text())["decks"]
    stops = json.loads((RESULTS / "more_starts.json").read_text())["stops"]
    decks = collect([*known, *fresh], stops)
    print(save(NAME, {"decks": fresh}, report(decks)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
