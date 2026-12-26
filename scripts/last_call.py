"""Where does the harm of long thinking sit? Weak Leduc bots keep some of their trained answers.

Usage: ./run python scripts/last_call.py          the nine known decks (a few minutes, 4 cores)
       ./run python scripts/last_call.py guess    writes GUESS_D.md, before the new decks are run
       ./run python scripts/last_call.py all      the five new decks too, once GUESS_D.md is pushed
       ./run python scripts/last_call.py report   only rewrites the report
Writes results/last_call.json and results/last_call.md.
"""

import json
import os
import sys
import time
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from overthink.fast import built_version
from overthink.guesses import HOLDS, NEW_DECKS
from overthink.last_call import (
    GUESS,
    KEPT,
    LAST_CALL,
    STEPS,
    Losses,
    groups,
    harm_is_gone,
    run_start,
    weak_bot,
)
from overthink.patterns import MANY_STEPS
from overthink.sweep import tidy
from overthink.tables import RESULTS, game_words, save, show, table

ROOT = Path(__file__).resolve().parent.parent
CORES = min(4, int(os.environ.get("CORES", 4)))
SEEDS = range(1, 21)  # the random starts of the plan
FEW = STEPS[0]
SAVED = RESULTS / "last_call.json"

Decks = Mapping[int, Sequence[Losses]]


def known_decks() -> list[int]:
    sizes = json.loads((ROOT / "plan.json").read_text())["games"]["leduc"]
    return [*sizes["open"], *sizes["locked"]]


def read_saved() -> dict[int, list[Losses]]:
    """Decks that this solver already ran."""
    if not SAVED.exists():
        return {}
    content = json.loads(SAVED.read_text())
    if content["solver"] != built_version():
        return {}
    return {int(n): [Losses(*start) for start in starts] for n, starts in content["runs"].items()}


def run_decks(wanted: Sequence[int], done: Decks) -> dict[int, list[Losses]]:
    began, found = time.perf_counter(), {n: list(starts) for n, starts in done.items()}
    with ProcessPoolExecutor(CORES) as pool:
        for ranks in wanted:
            if ranks not in found:
                found[ranks] = list(pool.map(run_start, [ranks] * len(SEEDS), SEEDS))
                print(f"[{time.perf_counter() - began:5.0f}s] {ranks} ranks", flush=True)
    return dict(sorted(found.items()))


def ratios_table(ratios: Mapping[int, Mapping], decks: Sequence[int]) -> str:
    """How a weak bot does, for each place where it keeps its trained answer."""
    columns = [(where, steps) for steps in STEPS for where in (tuple(KEPT)[:2])]
    columns += [(where, MANY_STEPS) for where in tuple(KEPT)[2:]]
    heads = [f"{steps:,} steps, keeps: {where}" for where, steps in columns]
    rows = [
        [game_words(f"leduc-{n}"), *(show(ratios[n][where][steps]) for where, steps in columns)]
        for n in decks
    ]
    return table(["Game", *heads], rows)


def count_words(ratios: Mapping[int, Mapping], decks: Sequence[int]) -> str:
    gone = sum(harm_is_gone(ratios[n]) for n in decks)
    wholly = sum(ratios[n][LAST_CALL][MANY_STEPS].high < 1 for n in decks)
    hurt = sum(ratios[n]["nowhere"][MANY_STEPS].centre > 1 for n in decks)
    return (
        f"With {MANY_STEPS:,} steps, thinking makes a weak bot worse in {hurt} of {len(decks)} "
        f"decks. If the bot keeps its trained answer at its last fold or call, thinking makes it "
        f"better in {gone} of {len(decks)}, and in {wholly} with the whole 95% interval."
    )


def guess_words(runs: Decks) -> str:
    """The text of GUESS_D.md."""
    ratios = {n: weak_bot(groups(n, starts)) for n, starts in runs.items()}
    decks = f"{', '.join(map(str, NEW_DECKS[:-1]))} and {NEW_DECKS[-1]}"
    parts = [
        "# One more guess for the five new decks",
        f"Made by `scripts/last_call.py`, and pushed before anyone trained or thought on Leduc "
        f"with {decks} ranks. After that neither this file nor its rule "
        "(`overthink/last_call.py`) may change. The author asked for the three guesses in "
        "[GUESSES.md](GUESSES.md). This one is an extra from the coding agent. It is counted on "
        "its own, and none of the nine answers depends on it.",
        "**What I saw.** The bot thinks before every move, with the simple kind. "
        f"{count_words(ratios, list(runs))} Every number is in "
        "[results/last_call.md](results/last_call.md).",
        "**Why that could be.** After many steps the opponent in the bot's head plays almost "
        "perfectly. It raises again just often enough that folding and calling are equally good. "
        "So the new plan may as well always fold, and it often does. A perfect opponent then "
        "raises with everything. After a few steps the opponent in the bot's head still makes "
        "mistakes, and calling looks better.",
        "## (d) The harm sits in the last fold or call",
        f"**Right**, for one deck: a weak bot thinks for {MANY_STEPS:,} steps before every move, "
        "but keeps its trained answer at its last fold or call, after it raised and was raised "
        "again. Then it loses less than without thinking (middle value of "
        f"{len(SEEDS)} random starts). That makes {len(NEW_DECKS)} decks.",
        f"The guess holds if it is right in at least {HOLDS:.0%} of the decks, so in all of them. "
        "I also report how often the whole 95% interval agrees.",
    ]
    return "\n\n".join(parts) + "\n"


def report(runs: Decks) -> tuple[dict, list[str]]:
    ratios = {n: weak_bot(groups(n, starts)) for n, starts in runs.items()}
    known = [n for n in runs if n not in NEW_DECKS]
    new = [n for n in runs if n in NEW_DECKS]
    parts = [
        "# Why do many steps of simple thinking hurt weak bots?",
        "Made by `scripts/last_call.py`. The bot thinks before every move. The numbers are its "
        "loss divided by its loss without thinking, so below 1 thinking helps. Each column keeps "
        "the trained answer at one kind of decision in round two and uses the new plan everywhere "
        f'else. "Last fold or call": the bot raised, and was raised again. {len(SEEDS)} random '
        "starts, 95% intervals in brackets.",
        "## The nine known decks",
        "I looked at these first, after seeing the results. So here this is an explanation that "
        "fits, not a test.",
        ratios_table(ratios, known),
        count_words(ratios, known),
    ]
    if new:
        parts += [
            "## The five new decks: guess (d)",
            f"[{GUESS}](../{GUESS}) was on GitHub before anyone ran these.",
            ratios_table(ratios, new),
            count_words(ratios, new),
            "## This decision is not the whole story",
            "A strict AI reviewer asked for two more bots. One takes its last fold or call from "
            "its first plan of the round and does nearly as well, so thinking *again* does the "
            "harm there. The other thinks only once per hand, and it does better still. For strong "
            "bots this one decision explains much less. See "
            "[last_call_control.md](last_call_control.md).",
        ]
    content = {
        "solver": built_version(),
        "ratios": {
            f"leduc-{n}": {
                where: {str(steps): cell and cell._asdict() for steps, cell in row.items()}
                for where, row in deck.items()
            }
            for n, deck in ratios.items()
        },
        "guess_d_right": {f"leduc-{n}": harm_is_gone(ratios[n]) for n in new},
        "runs": {n: [tidy(list(start)) for start in starts] for n, starts in runs.items()},
    }
    return content, parts


def main() -> int:
    words = sys.argv[1:]
    if words not in ([], ["guess"], ["all"], ["report"]):
        print(__doc__)
        return 2
    runs = read_saved()
    if words == ["guess"]:
        if set(runs) != set(known_decks()):
            print(f"{GUESS} may only be written with the nine known decks and no new one.")
            return 1
        (ROOT / GUESS).write_text(guess_words(runs))
        print((ROOT / GUESS).read_text())
        return 0
    if words != ["report"]:
        wanted = [*known_decks(), *(NEW_DECKS if words == ["all"] else ())]
        runs = run_decks(wanted, runs)
    elif not runs:  # an empty report would replace the saved runs
        raise ValueError("no saved runs of this solver")
    print(save("last_call", *report(runs)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
