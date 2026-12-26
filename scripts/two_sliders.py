"""Which bot loses less, at every position of two sliders? The data behind the demo page.

One bot plays what it learned. The other has the same training, and thinks before every move. The
deck is the one where long thinking hurts weak bots the most, so the page shows the effect at its
strongest, and says so. The sliders start where that harm is: a bot that has just become a weak
bot, and the longest thinking.

Usage: ./run python scripts/two_sliders.py
Reads results/runs and results/one_hand.json. Writes results/two_sliders.json and .md.
"""

import json
from collections.abc import Mapping, Sequence
from pathlib import Path

from overthink.intervals import Interval
from overthink.measures import LONG_BUDGET, Curves, Read
from overthink.patterns import MANY_STEPS
from overthink.runs import RUNS, Run
from overthink.tables import RESULTS, Group, load_group, measure, number, save, show, table

ROOT = Path(__file__).resolve().parent.parent
KINDS = {"simple": "Simple thinking", "resolving": "Safe thinking (resolving)"}
TIMING = "every_move"
THINKER, PLAYER, CLOSE = "thinker", "player", "close"  # who loses less, or too close to call
MARKS = {THINKER: "thinking wins", PLAYER: "thinking loses", CLOSE: "too close"}


def ratio_at(place: int, steps: int) -> Read:
    """Loss with thinking divided by loss without it, after one amount of training."""

    def read(curves: Curves) -> float | None:
        loss = curves.thinking[place][curves.budgets.index(steps)]
        return None if loss is None else loss / curves.trained[place]

    return read


def winner(ratio: Interval) -> str:
    """Who loses less. Only if the whole 95% interval agrees."""
    if ratio.high < 1:
        return THINKER
    return PLAYER if ratio.low > 1 else CLOSE


def one_kind(group: Group, steps: Sequence[int]) -> dict[str, list]:
    typical = group.typical
    losses, ratios = [], []
    for place, level in enumerate(typical.levels):
        found = [measure(group, ratio_at(place, budget)) for budget in steps]
        there = [one for one in found if one is not None]
        if len(there) != len(steps):  # a gap would move every later number to another setting
            raise ValueError(f"a result is missing after {level} passes")
        ratios.append(there)
        losses.append([typical.thinking[place][typical.budgets.index(budget)] for budget in steps])
    return {
        "loss": losses,
        "ratio": [[one._asdict() for one in row] for row in ratios],
        "winner": [[winner(one) for one in row] for row in ratios],
    }


def collect(hand: Mapping) -> dict:
    game = f"leduc-{hand['ranks']}"
    groups = {kind: load_group(ROOT / RUNS, Run(game, "full", kind), TIMING) for kind in KINDS}
    typical = groups["simple"].typical
    steps = [budget for budget in typical.budgets if budget != LONG_BUDGET]
    return {
        "ranks": hand["ranks"],
        "starts": len(groups["simple"].seeds),
        "training": list(typical.levels),
        "steps": steps,
        "trained": list(typical.trained),
        "kinds": {kind: one_kind(group, steps) for kind, group in groups.items()},
        "begin": {"training": hand["passes"], "steps": MANY_STEPS},
    }


def cell(ratio: Mapping, who: str) -> str:
    return f"{show(Interval(**ratio))}, {MARKS[who]}"


def kind_table(found: Mapping, kind: str) -> str:
    one = found["kinds"][kind]
    rows = [
        [f"{level:,}", number(loss), *(cell(r, w) for r, w in zip(ratios, who, strict=True))]
        for level, loss, ratios, who in zip(
            found["training"], found["trained"], one["ratio"], one["winner"], strict=True
        )
    ]
    heads = [f"{steps:,} step{'s' if steps > 1 else ''}" for steps in found["steps"]]
    return table(["Passes", "Loss", *heads], rows)


def report(found: Mapping) -> list[str]:
    begin = found["begin"]
    row, column = found["training"].index(begin["training"]), found["steps"].index(begin["steps"])
    plain, thinking = found["trained"][row], found["kinds"]["simple"]["loss"][row][column]
    best = min(found["kinds"]["simple"]["loss"][row])
    if found["kinds"]["simple"]["winner"][row][column] != PLAYER or best >= plain:
        raise ValueError("the sliders no longer begin where long thinking hurts")
    return [
        "# Which bot loses less?",
        f"Made by `scripts/two_sliders.py` for the demo page. Leduc with {found['ranks']} ranks, "
        f"the deck where long thinking hurts weak bots the most. Averages over {found['starts']} "
        "random starts. Both bots have the same training. One of them also thinks before every "
        "move. The cells show its loss divided by the loss of the other, with the 95% interval. "
        "A bot wins only if the whole interval agrees.",
        f"The sliders begin at {begin['training']} passes and {begin['steps']:,} steps. There the "
        f"bot loses {100 * plain:.0f} chips in 100 hands without thinking, and "
        f"{100 * thinking:.0f} with it. With the best number of steps it is {100 * best:.0f}.",
        *(
            part
            for kind, words in KINDS.items()
            for part in (f"## {words}", kind_table(found, kind))
        ),
    ]


def main() -> int:
    found = collect(json.loads((RESULTS / "one_hand.json").read_text()))
    print(save("two_sliders", found, report(found)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
