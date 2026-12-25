"""Two checks that shaped the plan. Run before PLAN.md was approved.

1. Does it matter when the bot thinks: once, when round two begins, or before every move?
2. How far does one arbitrary choice, the very first strategy in training, move the answers?

Usage: ./run python scripts/pilot.py            computes everything (a few minutes)
       ./run python scripts/pilot.py report     only rewrites the report
Writes results/pilot.json and results/pilot.md.
"""

import json
import sys
from pathlib import Path

from overthink.deck_runs import Way, run_all
from overthink.measures import (
    Curves,
    Read,
    measured,
    stopping_level,
    strong_ratio,
    weak_hands,
    weak_worth,
)
from overthink.runs import read_curves
from overthink.thinking import CARRIED, TRAINED

RESULTS = Path(__file__).resolve().parent.parent / "results"
DECKS = [3, 5, 8, 13]
LEVELS = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384]
BUDGETS = [2**k for k in range(11)]  # 1 to 1,024 steps
SHARED_BUDGET = 512  # used to compare the three ways of thinking
SEEDS = list(range(11))  # seed 0 is the even start of the quick test
ONCE = "once"
HOW = {
    CARRIED: Way((SHARED_BUDGET,), every_move=True, beliefs=CARRIED),
    TRAINED: Way((SHARED_BUDGET,), every_move=True, beliefs=TRAINED),
    ONCE: Way(tuple(BUDGETS)),
}
WAYS = {
    ONCE: "once, when round two begins",
    CARRIED: "before every move, trusting its own last plan",
    TRAINED: "before every move, trusting the trained strategy",
}


def curves(content: dict, ranks: int, way: str) -> list[Curves]:
    return read_curves(content[f"{ranks}-{way}"], way)


def even_start(content: dict, ranks: int) -> Curves:
    """The quick test's own start, which the averages leave out."""
    only = {**content[f"{ranks}-{ONCE}"], "seeds": [None, *SEEDS[1:]]}
    return read_curves(only, ONCE)[0]


def spread(seeds: list[Curves], read: Read, digits: int) -> str:
    """The typical value over the random starts, with its 95% interval."""
    found = measured(seeds, read)
    if found is None:
        return "not reached"
    return f"{found.centre:.{digits}f} ({found.low:.{digits}f} to {found.high:.{digits}f})"


def timing_table(content: dict) -> str:
    lines = [
        "| Ranks | The bot thinks... | Stops helping at (passes) | Worth for a weak bot "
        "| Loss ratio for a strong bot |",
        "|---|---|---|---|---|",
    ]
    for ranks in DECKS:
        for way, words in WAYS.items():
            seeds = curves(content, ranks, way)
            cells = [
                spread(seeds, stopping_level(SHARED_BUDGET), 0),
                spread(seeds, weak_worth(SHARED_BUDGET), 2),
                spread(seeds, strong_ratio(SHARED_BUDGET), 1),
            ]
            lines.append(f"| {ranks} | {words} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def start_table(content: dict) -> str:
    lines = [
        "| Ranks | Measure | Even start | Lowest and highest random start "
        "| Typical (95% interval) |",
        "|---|---|---|---|---|",
    ]
    measures: list[tuple[str, Read, int]] = [
        ("Stops helping at (passes)", stopping_level(BUDGETS[-1]), 0),
        ("Worth for a weak bot", weak_worth(BUDGETS[-1]), 2),
        ("Break-even hands for a weak bot", weak_hands, 0),
    ]
    for ranks in DECKS:
        seeds = curves(content, ranks, ONCE)
        for words, read, digits in measures:
            each = [value for value in map(read, seeds) if value is not None]
            even = read(even_start(content, ranks))
            ends = f"{min(each):.{digits}f} to {max(each):.{digits}f}"
            lines.append(
                f"| {ranks} | {words} | {even:.{digits}f} | {ends} "
                f"| {spread(seeds, read, digits)} |"
            )
    return "\n".join(lines)


def report(content: dict) -> str:
    """The findings, in plain words."""
    parts = [
        "# Two checks that shaped the plan",
        f"Made by `scripts/pilot.py`. Leduc, simple thinking, {len(SEEDS) - 1} random starts per "
        "deck, averaged as PLAN.md says. Intervals are 95%. A weak bot loses a quarter of what "
        "random play loses. A strong bot loses a thousandth of it.",
        "## 1. When the bot thinks",
        f"Every solve takes {SHARED_BUDGET} steps. A loss ratio above 1 means thinking hurts, "
        "and worth below 1 means the same.",
        timing_table(content),
        "## 2. How far the first strategy moves the answers",
        "CFR+ must begin somewhere. The brief's quick test began with even play. Here the bot "
        f"thinks once, for {BUDGETS[-1]:,} steps. Break-even hands use the best-value budget.",
        start_table(content),
    ]
    return "\n\n".join(parts) + "\n"


def main() -> None:
    saved = RESULTS / "pilot.json"
    if sys.argv[1:] != ["report"]:
        saved.write_text(json.dumps(run_all(DECKS, HOW, LEVELS, SEEDS), allow_nan=False))
    text = report(json.loads(saved.read_text()))
    (RESULTS / "pilot.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
