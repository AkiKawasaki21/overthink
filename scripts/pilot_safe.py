"""Checks a second reviewer's numbers for safe thinking (the resolving gadget).

Another Claude, in a separate chat, wrote its own solver and reported these. This script
measures the same things with this repo's code, on the same four decks. It also measures one
timing we tried and dropped, where the second player plans while it waits.

Usage: ./run python scripts/pilot_safe.py            computes everything (10 minutes or more)
       ./run python scripts/pilot_safe.py report     only rewrites the report
Writes results/pilot_safe.json and results/pilot_safe.md.
"""

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

from overthink.deck_runs import Way, run_all
from overthink.intervals import Interval
from overthink.measures import (
    STRONG_SHARE,
    WEAK_SHARE,
    Curves,
    measured,
    planning_again,
    stopping_level,
    worth_at,
)
from overthink.runs import read_curves

RESULTS = Path(__file__).resolve().parent.parent / "results"
DECKS = [3, 5, 8, 13]
LONG_DECK = 13  # where the reviewer compared 512 with 1,024 steps
LEVELS = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024]
SEEDS = list(range(11))  # seed 0 is the even start, reported but never averaged
HALF, FULL = 512, 1024
WAYS = {
    "simple-once": Way((FULL,)),
    "simple-every": Way((FULL,), every_move=True),
    "safe-once": Way((HALF, FULL), safe=True),
    "safe-every": Way((FULL,), every_move=True, safe=True),
}
HALF_WAYS = {"safe-every-half": Way((HALF,), every_move=True, safe=True)}
DROPPED_WAYS = {"safe-waiting": Way((FULL,), every_move=True, safe=True, while_waiting=True)}
DROPPED_LEVELS = [level for level in LEVELS if level <= 24]  # enough to read a weak bot's worth
SLACK = 0.005  # the reviewer's numbers are rounded to two decimals


class Row(NamedTuple):
    """One measure on every deck, next to the reviewer's lowest and highest middle value."""

    words: str
    read: Callable[[int], Interval | None]
    theirs: tuple[float, float]
    digits: int = 2
    slack: float = SLACK


def reader(content: dict) -> Callable[[int, str], list[Curves]]:
    return lambda ranks, way: read_curves(content[f"{ranks}-{way}"], way)


def rows(content: dict) -> list[Row]:
    """What is measured, how, the reviewer's range over the four decks, digits and slack."""
    get = reader(content)

    def worth(way: str, strength: float) -> Callable[[int], Interval | None]:
        return lambda ranks: measured(get(ranks, way), worth_at(strength, FULL))

    def again(kind: str, strength: float) -> Callable[[int], Interval | None]:
        return lambda ranks: planning_again(
            get(ranks, f"{kind}-once"), get(ranks, f"{kind}-every"), strength, FULL
        )

    def stops(way: str) -> Callable[[int], Interval | None]:
        return lambda ranks: measured(get(ranks, way), stopping_level(FULL))

    return [
        Row("Safe, once: worth for a weak bot", worth("safe-once", WEAK_SHARE), (1.17, 1.24)),
        Row("Safe, once: worth for a strong bot", worth("safe-once", STRONG_SHARE), (1.06, 1.22)),
        Row(
            "Safe, every move: worth for a weak bot", worth("safe-every", WEAK_SHARE), (1.19, 1.24)
        ),
        Row(
            "Safe, every move: worth for a strong bot",
            worth("safe-every", STRONG_SHARE),
            (1.08, 1.22),
        ),
        Row("Safe: loss every move / once, weak bot", again("safe", WEAK_SHARE), (0.95, 0.97)),
        Row("Safe: loss every move / once, strong bot", again("safe", STRONG_SHARE), (0.96, 1.00)),
        Row(
            "Simple: loss every move / once, weak bot",
            again("simple", WEAK_SHARE),
            (2.1, 3.3),
            1,
            0.05,
        ),
        Row(
            "Simple: loss every move / once, strong bot",
            again("simple", STRONG_SHARE),
            (11, 164),
            0,
            0.5,
        ),
        Row("Safe, once: raises the loss after (passes)", stops("safe-once"), (550, 850), 0, 5),
        Row(
            "Safe, every move: raises the loss after (passes)",
            stops("safe-every"),
            (550, 850),
            0,
            5,
        ),
    ]


def show(found: Interval | None, digits: int) -> str:
    if found is None:
        return "not reached"
    return f"{found.centre:.{digits}f} ({found.low:.{digits}f} to {found.high:.{digits}f})"


def agrees(found: Interval | None, row: Row) -> bool:
    """Whether our 95% interval reaches the reviewer's range. Both used other random starts."""
    low, high = row.theirs[0] - row.slack, row.theirs[1] + row.slack
    return found is not None and found.low <= high and found.high >= low


def comparison(content: dict) -> tuple[list[str], list[str], int]:
    """A table of our numbers next to the reviewer's, the cells that miss, and how many there
    are in all."""
    lines = [
        "| Measure | " + " | ".join(f"{r} ranks" for r in DECKS) + " | Reviewer, all decks |",
        "|---" * (len(DECKS) + 2) + "|",
    ]
    misses, total = [], 0
    for row in rows(content):
        cells = []
        for ranks in DECKS:
            found = row.read(ranks)
            cells.append(show(found, row.digits))
            total += 1
            if not agrees(found, row):
                misses.append(f"{row.words}, {ranks} ranks: {cells[-1]}")
        low, high = (f"{value:.{row.digits}f}" for value in row.theirs)
        lines.append(f"| {row.words} | {' | '.join(cells)} | {low} to {high} |")
    return lines, misses, total


def dropped(content: dict) -> str:
    """Worth for a weak bot with the timing we tried and dropped, over the four decks."""
    get = reader(content)
    found = [measured(get(r, "safe-waiting"), worth_at(WEAK_SHARE, FULL)) for r in DECKS]
    middles = sorted(x.centre for x in found if x is not None)
    return f"{middles[0]:.2f} to {middles[-1]:.2f}"


def shorter(content: dict) -> list[str]:
    """Where safe thinking starts to raise the loss with 13 ranks, after 512 and 1,024 steps."""
    get = reader(content)
    lines = ["| Steps per plan | Once | Every move | Reviewer |", "|---|---|---|---|"]
    for steps, every, theirs in ((HALF, "safe-every-half", 350), (FULL, "safe-every", 600)):
        cells = [
            show(measured(get(LONG_DECK, way), stopping_level(steps)), 0)
            for way in ("safe-once", every)
        ]
        lines.append(f"| {steps:,} | {cells[0]} | {cells[1]} | about {theirs} |")
    return lines


def report(content: dict) -> str:
    """The comparison, in plain words."""
    table, misses, total = comparison(content)
    verdict = (
        f"In {total - len(misses)} of {total} cells our interval reaches the reviewer's range."
    )
    if misses:
        verdict += " The rest: " + "; ".join(misses) + "."
    parts = [
        "# Safe thinking: our numbers next to a second reviewer's",
        f"Made by `scripts/pilot_safe.py`. Leduc, full passes, {len(SEEDS) - 1} random starts per "
        f"deck, {FULL:,} steps per plan. Safe thinking is the resolving gadget. A bot that thinks "
        "every move plans only on its own turn. Ours show the 95% interval in brackets. The "
        "reviewer is another Claude with its own solver and other random starts, and its ranges "
        "are middle values without intervals. A weak bot loses 25% of what random play loses, a "
        "strong bot 0.1%.",
        "\n".join(table),
        verdict,
        f"## Too little thinking, with {LONG_DECK} ranks",
        "Passes of training after which safe thinking starts to raise the loss.",
        "\n".join(shorter(content)),
        "## A timing we tried and dropped",
        "If the second player also makes a safe plan at the start of the round, while it waits, "
        f"thinking every move is worth {dropped(content)} for a weak bot over the four decks. "
        "We dropped it because the question is about thinking before each move.",
    ]
    return "\n\n".join(parts) + "\n"


def main() -> None:
    saved = RESULTS / "pilot_safe.json"
    if sys.argv[1:] != ["report"]:
        content = run_all(DECKS, WAYS, LEVELS, SEEDS)
        content |= run_all([LONG_DECK], HALF_WAYS, LEVELS, SEEDS)
        content |= run_all(DECKS, DROPPED_WAYS, DROPPED_LEVELS, SEEDS)
        saved.write_text(json.dumps(content, allow_nan=False))
    text = report(json.loads(saved.read_text()))
    (RESULTS / "pilot_safe.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
