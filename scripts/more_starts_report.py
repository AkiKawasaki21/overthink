"""One number, measured again with 200 new random starts: where simple thinking once stops helping.

The nine answers stay as the plan scored them. This shows what the new starts say about the one
answer that leans on this number: question 6, thinking once.

Usage: ./run python scripts/more_starts_report.py    (after scripts/more_starts.py)
Reads PREDICTION.md, results/more_starts, results/runs and results/new_decks/runs.
Writes results/more_starts.json and results/more_starts.md.
"""

import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

import numpy as np

from overthink.answers import (
    BUDGET,
    CLOSE,
    FITS,
    LONG_JUMP_FROM,
    TARGET,
    YES,
    _is_right,
    read_prediction,
    rule_predicts,
)
from overthink.guesses import NEW_DECKS, curves_in
from overthink.intervals import Interval
from overthink.locks import PREDICTION
from overthink.measures import Curves, crossings_of, stopping_level
from overthink.more_starts import FOLDER, KIND, SEEDS, TIMING, deck_path, load_deck
from overthink.new_decks import RUNS as NEW_RUNS
from overthink.runs import RUNS, Run, load_curves
from overthink.tables import Group, game_words, measure, number, save, show, show_stop, table
from scripts.locked_games import off

ROOT = Path(__file__).resolve().parent.parent
STOP = "stopping_point"
DRAWS, FEW = 1000, 20  # draws, and how many starts the plan used
COVER_DRAWS = 200  # draws to see how often an interval holds the truth. Each needs many averages
PROMISED = 0.95  # how often it should
SHOWN_LEVELS = (32, 48, 64, 96, 128, 192, 256, 384)
GRID = np.arange(40, 240, 0.1)  # passes at which the frozen rule is asked
COIN_TOSS = (0.3, 0.7)  # a share of yes that may be called one
# From the author's second reviewer, whose own solver ran other random starts. Its code is not here.
SECOND_SOLVER, SECOND_STARTS = Interval(102.0, 88.9, 117.0), 105

Rule = Callable[[float], str]  # what question 6 says if this were the real stopping point


class Coverage(NamedTuple):
    """How good the interval from FEW starts is, if the value from all new starts is the truth."""

    holds: float  # share of the draws whose interval holds the truth
    several: float  # share of the draws where the ratio crosses 1 more than once


class Truth(NamedTuple):
    """One way to measure the real number for 20 ranks, and what question 6 then says."""

    words: str
    found: Interval
    answer: str


def at_one_budget(curves: Curves) -> Curves:
    """A planned curve cut down to the one budget that the new starts have."""
    place = curves.budgets.index(BUDGET)
    return curves._replace(
        budgets=(BUDGET,),
        thinking=tuple((row[place],) for row in curves.thinking),
        positions_per_hand=tuple((None,) for _ in curves.levels),
    )


def planned(ranks: int) -> Group:
    """The 20 starts of the plan, or of the new decks."""
    runs = ROOT / (NEW_RUNS if ranks in NEW_DECKS else RUNS)
    seeds = load_curves(runs, Run(f"leduc-{ranks}", "full", KIND), TIMING)
    return Group([at_one_budget(curves) for curves in seeds])


def new(ranks: int) -> Group:
    return Group(load_deck(ROOT / FOLDER, ranks))


def pooled(ranks: int) -> Group:
    return Group([*planned(ranks).seeds, *new(ranks).seeds])


def stop_of(group: Group) -> Interval:
    found = measure(group, stopping_level(BUDGET))
    if found is None:
        raise ValueError("thinking once should stop helping somewhere")
    return found


def decks_with_more_starts() -> list[int]:
    sizes = json.loads((ROOT / "plan.json").read_text())["games"]["leduc"]
    decks = {*sizes["open"], *sizes["locked"], *NEW_DECKS}
    return sorted(ranks for ranks in decks if deck_path(ROOT / FOLDER, ranks).exists())


def stops_table(decks: Sequence[int], prediction: str) -> str:
    curve = curves_in(prediction)[STOP, TIMING]
    rows = [
        [
            game_words(f"leduc-{ranks}"),
            *(show_stop(group(ranks)) for group in (planned, new, pooled)),
            number(curve(ranks)),
        ]
        for ranks in decks
    ]
    heads = [f"{FEW} starts", f"{len(SEEDS)} new starts", f"All {len(SEEDS) + FEW}"]
    return table(["Game", *heads, f"Curve in {PREDICTION}"], rows)


def frozen_evidence(prediction: Mapping) -> Mapping:
    """What the frozen code finds for question 6, thinking once."""

    def source(family: str, size: int, thinking: str, timing: str) -> list[Curves]:
        return load_curves(ROOT / RUNS, Run(f"{family}-{size}", "full", thinking), timing)

    verdict = rule_predicts(source, TIMING, prediction)
    if verdict.answer != YES:
        raise ValueError("the frozen code should say yes to question 6 for thinking once")
    return verdict.evidence


def rule_for(evidence: Mapping) -> Rule:
    """The frozen rule of question 6, as a function of the real stopping point alone."""
    guess, copied = evidence["predicted"], evidence["copied from 8 ranks"]

    def answer(value: float) -> str:
        truth = {**evidence["truth"], STOP: value}
        right = [
            _is_right(real, copied[name], *(guess[fit][name] for fit in FITS))
            for name, real in truth.items()
        ]
        return YES if all(right) else "no"

    return answer


def yes_range(rule: Rule) -> tuple[float, float]:
    """Between which values of the real number the rule says yes."""
    yes = np.array([rule(float(value)) == YES for value in GRID])
    inside = GRID[yes]
    first, last = int(np.argmax(yes)), len(yes) - 1 - int(np.argmax(yes[::-1]))
    if not len(inside) or not yes[first : last + 1].all() or first == 0 or last == len(yes) - 1:
        raise ValueError("the rule does not say yes in one range that the grid covers")
    return float(inside[0]), float(inside[-1])


def truth_table(truths: Sequence[Truth], evidence: Mapping) -> str:
    guess, copied = evidence["predicted"], evidence["copied from 8 ranks"][STOP]
    rules = {
        f"Curve from all decks: {number(guess['all_sizes'][STOP])}": guess["all_sizes"][STOP],
        f"Curve from small decks: {number(guess['small_sizes'][STOP])}": guess["small_sizes"][STOP],
        f"Copy of {LONG_JUMP_FROM[1]} ranks: {number(copied)}": copied,
    }
    rows = [
        [
            one.words,
            show(one.found),
            *(off(value, one.found.centre) for value in rules.values()),
            f"**{one.answer}**",
        ]
        for one in truths
    ]
    return table(["The truth from", "Passes", *rules, "Question 6, thinking once"], rows)


def share_of_yes(group: Group, rule: Rule, size: int, repeats: bool) -> float:
    """How often other random starts would lead to a yes. Draws `size` of these again and again."""
    rng, yes = np.random.default_rng(1), 0
    read = stopping_level(BUDGET)
    for _ in range(DRAWS):
        chosen = sorted(int(i) for i in rng.choice(len(group.seeds), size, replace=repeats))
        value = read(Group([group.seeds[i] for i in chosen]).typical)
        yes += value is not None and rule(value) == YES
    return yes / DRAWS


def coverage(group: Group) -> Coverage:
    """Draws FEW of these starts again and again, and asks each draw for its own interval."""
    rng, truth, read = np.random.default_rng(1), stop_of(group).centre, stopping_level(BUDGET)
    holds = several = 0
    for _ in range(COVER_DRAWS):
        chosen = sorted(int(i) for i in rng.choice(len(group.seeds), FEW, replace=False))
        few = Group([group.seeds[i] for i in chosen])
        found = measure(few, read)
        holds += found is not None and found.low <= truth <= found.high
        several += crossings_of(few.typical, BUDGET) > 1
    return Coverage(holds / COVER_DRAWS, several / COVER_DRAWS)


def coverage_part(found: Mapping[int, Coverage]) -> list[str]:
    worst = min(found, key=lambda ranks: found[ranks].holds)
    rows = [
        [game_words(f"leduc-{ranks}"), f"{one.holds:.0%}", f"{one.several:.0%}"]
        for ranks, one in found.items()
    ]
    return [
        f"## Can we trust an interval from {FEW} starts?",
        f"I drew {FEW} of the {len(SEEDS)} new starts {COVER_DRAWS} times, and made an interval "
        f"from each draw. It should hold the value from all {len(SEEDS)} starts in about "
        f"{PROMISED:.0%} of the draws. **With {worst} ranks it does so in only "
        f"{found[worst].holds:.0%}.** So for this number the intervals from {FEW} starts are too "
        "narrow in some decks. A ratio that crosses 1 more than once is not the main reason: the "
        "last column shows how often that happens.",
        table(["Game", "The interval holds the value", "Crosses 1 more than once"], rows),
    ]


def ratios(curves: Curves) -> dict[int, float]:
    """Loss with thinking divided by loss without it, at some training levels."""
    found = {}
    for level in SHOWN_LEVELS:
        place = curves.levels.index(level)
        after = curves.thinking[place][0]
        if after is None:
            raise ValueError(f"no loss with thinking after {level} passes")
        found[level] = after / curves.trained[place]
    return found


def ratios_table(decks: Sequence[int]) -> str:
    rows = [
        [game_words(f"leduc-{n}"), *(f"{x:.3f}" for x in ratios(pooled(n).typical).values())]
        for n in decks
    ]
    return table(["Game", *(f"{level} passes" for level in SHOWN_LEVELS)], rows)


def coin_toss_words(fresh: Interval, limits: tuple[float, float], share: float) -> str:
    """How thin the yes is. Refuses to call it a coin toss if it is not one."""
    low, high = limits
    if not COIN_TOSS[0] <= share <= COIN_TOSS[1] or not fresh.low < low < fresh.high:
        raise ValueError("this is not close to a coin toss: write other words")
    side = "above" if fresh.centre > low else "below"
    return (
        f"**This yes is close to a coin toss.** The frozen rule says yes if the number lies "
        f"between {number(low)} and {number(high)}. The new starts put it at "
        f"{number(fresh.centre)}, just {side} that limit, and their interval lies on both sides of "
        f"it. If the {len(SEEDS)} new starts are drawn again, with repeats, the rule says yes in "
        f"{share:.1%} of {DRAWS:,} draws. The answer stays, because the plan scored it that way."
    )


def report() -> tuple[dict, list[str]]:
    text, decks = (ROOT / PREDICTION).read_text(), decks_with_more_starts()
    evidence, target = frozen_evidence(read_prediction(text)), TARGET[1]
    rule = rule_for(evidence)
    limits = yes_range(rule)
    measured = {
        f"The plan's {FEW} starts": stop_of(planned(target)),
        f"{len(SEEDS)} new starts": stop_of(new(target)),
        f"All {len(SEEDS) + FEW} starts": stop_of(pooled(target)),
        f"The second reviewer's own solver, {SECOND_STARTS} other starts": SECOND_SOLVER,
    }
    truths = [Truth(words, found, rule(found.centre)) for words, found in measured.items()]
    fresh = truths[1].found
    again = share_of_yes(new(target), rule, len(SEEDS), repeats=True)
    few = share_of_yes(pooled(target), rule, FEW, repeats=False)
    covers = {ranks: coverage(new(ranks)) for ranks in decks}
    parts = [
        "# One number, measured again with 200 new random starts",
        "Made by `scripts/more_starts_report.py`. After how many passes of training does simple "
        f"thinking once stop helping, with {BUDGET:,} steps? The plan used {FEW} random starts "
        f"for each deck, seeds 1 to {FEW}. These are {len(SEEDS)} others, seeds {SEEDS[0]} to "
        f"{SEEDS[-1]}. 95% intervals in brackets. None of the nine answers changes.",
        stops_table(decks, text),
        f"## What question 6 says for thinking once ({game_words(f'leduc-{target}')})",
        truth_table(truths, evidence),
        coin_toss_words(fresh, limits, again),
        f"Below {number(limits[0])}, copying {LONG_JUMP_FROM[1]} ranks is good enough (within "
        f"{CLOSE}), and the curve from small decks no longer is. The curve from all decks is close "
        "in every row of the table.",
        f"With only {FEW} starts, drawn from all {len(SEEDS) + FEW}, the rule says yes in "
        f"{few:.1%} of the draws. In all draws only this number changes. The other two numbers of "
        "question 6 stay as they were.",
        *coverage_part(covers),
        "## Why this number is so hard to measure",
        "Loss with thinking divided by loss without it, for all starts together. The number is "
        "where this crosses 1. It crosses slowly, so a small change in the curve moves it far.",
        ratios_table(decks),
    ]
    content = {
        "stops": {
            f"leduc-{n}": {
                name: stop_of(group(n))._asdict()
                for name, group in (("planned", planned), ("new", new), ("all", pooled))
            }
            for n in decks
        },
        "question_6_once": [
            {"words": one.words, "found": one.found._asdict(), "answer": one.answer}
            for one in truths
        ],
        "yes_range": limits,
        "share_of_yes": {"new_drawn_again": again, f"{FEW}_of_all": few},
        "coverage": {f"leduc-{n}": one._asdict() for n, one in covers.items()},
        "ratios": {f"leduc-{n}": ratios(pooled(n).typical) for n in decks},
    }
    return content, parts


def main() -> int:
    print(save("more_starts", *report()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
