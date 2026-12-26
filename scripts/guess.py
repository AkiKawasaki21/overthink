"""Writes GUESSES.md: three guesses for five decks that nobody has run yet.

It reads only PREDICTION.md and the report on the nine known decks. Push the file before you run
the new decks (scripts/new_decks.py refuses otherwise), and never edit it afterwards.

Usage: ./run python scripts/guess.py
Reads PREDICTION.md and results/patterns.json. Writes GUESSES.md.
"""

import json
import re
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from overthink.answers import BUDGET, CLOSE, SAFE_CLOSE
from overthink.guesses import (
    GUESSES,
    HOLDS,
    NAMES,
    NEW_DECKS,
    RIVALS,
    TIMINGS,
    block,
    curve_words,
    numbers_from,
)
from overthink.locks import PREDICTION
from overthink.measures import WEAK_SHARE
from overthink.more_starts import SEEDS
from overthink.new_decks import FOLDER
from overthink.patterns import (
    FEW_STEPS,
    MANY_STEPS,
    RATE,
    RATE_STEPS,
    RATE_WITHIN,
    near_the_rate,
)
from overthink.tables import WAYS, number, table

ROOT = Path(__file__).resolve().parent.parent
RISKY_STEPS = 16  # where the rate of big decks is closest to its limit
BIG_DECKS = (13, 16, 20)


def listed(items: Sequence[object], word: str = "and") -> str:
    return f"{', '.join(map(str, items[:-1]))} {word} {items[-1]}"


def weakest_words(prediction: str) -> str:
    """What PREDICTION.md itself says about its least trusted curve."""
    found = re.search(r"With 16 ranks the curve says .*?, a factor of ([\d.]+)\.", prediction)
    if not found:
        raise ValueError(f"{PREDICTION} does not say where its first curve fits worst")
    return (
        f"With 16 ranks its curve is off by a factor of {found[1]}, as {PREDICTION} says, although "
        "that truth came from only 20 random starts."
    )


def numbers_table(numbers: Mapping, words: Mapping[tuple[str, str], str]) -> str:
    rows = [
        [
            NAMES[name],
            WAYS[timing],
            words[name, timing],
            *(number(numbers["a"][f"leduc-{ranks}"][timing][name]) for ranks in NEW_DECKS),
        ]
        for name in NAMES
        for timing in TIMINGS
    ]
    return table(["Number", "Thinking", "Curve", *(f"{n} ranks" for n in NEW_DECKS)], rows)


def rate_words(known: Mapping) -> str:
    """How the second guess did in the decks we already have."""
    poker = {name: row for name, row in known["passes_per_step"].items() if "leduc" in name}
    middles = [rate["middle"] for row in poker.values() for rate in row.values()]
    near = sum(near_the_rate(middle) for middle in middles)
    risky = [poker[f"leduc-{n} once"][str(RISKY_STEPS)]["middle"] for n in BIG_DECKS]
    return (
        f"In the nine known poker decks {near} of {len(middles)} rates were that close. The risk "
        f"I see: thinking once with {RISKY_STEPS} steps. With {listed(BIG_DECKS)} ranks that rate "
        f"was {listed([number(value) for value in risky])}, just above the lower limit."
    )


def hurt_words(known: Mapping) -> str:
    poker = [holds for game, holds in known["more_steps_hurt"].items() if "leduc" in game]
    return f"In the nine known poker decks this was right in {sum(poker)} of {len(poker)}."


def report(prediction: str, known: Mapping) -> str:
    numbers, decks = numbers_from(prediction), listed(NEW_DECKS)
    asked = len(NEW_DECKS) * len(NAMES) * len(TIMINGS)
    rates = len(NEW_DECKS) * len(TIMINGS) * len(RATE_STEPS)
    low, high = number(RATE / RATE_WITHIN), number(RATE * RATE_WITHIN)
    parts = [
        "# Three guesses for five new decks",
        f"Made by `scripts/guess.py`, and pushed before anyone trained or thought on Leduc with "
        f"{decks} ranks. After that neither this file nor the code that judges it may change (the "
        "list `RULES` in `overthink/guesses.py`). The answers to the nine questions of the plan "
        "([PLAN.md](PLAN.md)) do not depend on it.",
        "These decks lie between decks that we already know. So this tests whether the patterns "
        "are more than luck and noise. It does not test them on another game.",
        "**Words.** Training is counted in passes over the whole game, thinking in steps of "
        "solving the rest of the hand. Simple thinking guesses the opponent's cards and has no "
        "safety promise. Resolving is a safe kind: solved fully, it cannot make the bot worse. "
        "The bot thinks once, when round two begins, or before every move of its own in round "
        f"two. A weak bot loses {WEAK_SHARE:.0%} of what random play loses. Worth 1.5 means that "
        "thinking is as good as 1.5 times the training. Break-even hands: play fewer hands than "
        f"this and thinking is the cheaper way. If no number of steps is named, it is {BUDGET:,}.",
        "The guesses as numbers, for the code:",
        f"```json\n{block(numbers)}\n```",
        f"## (a) The curves in {PREDICTION} also hold here",
        numbers_table(numbers, curve_words(prediction)),
        f"**Right:** the middle value of the truth is within a factor of {CLOSE}, or of "
        f"{SAFE_CLOSE} for the worth of resolving, as in the plan. The training after which simple "
        f"thinking once stops helping is measured with {len(SEEDS)} new random starts, everything "
        f"else with 20. A number that does not exist counts as wrong. That makes {asked} numbers.",
        f"I trust the first row least. {weakest_words(prediction)} As a rival I also count what "
        "copying the nearest smaller deck of the plan gets right: "
        f"{listed([f'{old} ranks for {new}' for new, old in RIVALS.items()])}. The rival's first "
        f"row also comes from {len(SEEDS)} new starts.",
        f"## (b) Resolving stops helping after about {RATE} passes of training per step",
        f"For {RATE_STEPS[0]} to {RATE_STEPS[-1]:,} steps, thinking once and every move: the "
        "passes of training after which resolving stops helping, divided by the number of steps.",
        f"**Right:** the middle value is within a factor of {RATE_WITHIN} of {RATE}, so from {low} "
        f"to {high}. If there is no such point, the rate counts as wrong. That makes {rates} "
        f"rates. {rate_words(known)}",
        "## (c) With simple thinking before every move, a few steps are best and many hurt",
        f"**Right**, for one deck: a weak bot does best with {listed(FEW_STEPS, 'or')} steps, and "
        f"with {MANY_STEPS:,} steps it loses more than without thinking. "
        f"That makes {len(NEW_DECKS)} decks. {hurt_words(known)}",
        "## How they are counted",
        f"A guess holds if at least {HOLDS:.0%} of its parts are right. For (c) that means every "
        "deck. I count middle values, as the plan does for questions 6 and 9, and also report how "
        "many parts are right with their whole 95% interval. For (c) that interval is about the "
        f"loss with {MANY_STEPS:,} steps. Which number of steps is best has none. If (b) and (c) "
        "hold, they become the main figures of the paper.",
    ]
    return "\n\n".join(parts) + "\n"


def main() -> int:
    if (ROOT / FOLDER).exists():
        print(f"The new decks were already run, so {GUESSES} must stay as it is.")
        return 1
    known = json.loads((ROOT / "results/patterns.json").read_text())
    text = report((ROOT / PREDICTION).read_text(), known)
    (ROOT / GUESSES).write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
