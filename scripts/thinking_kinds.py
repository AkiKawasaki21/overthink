"""Compares the five kinds of thinking on every game and budget. Full training passes.

Usage: ./run python scripts/thinking_kinds.py
Reads results/runs. Writes results/thinking_kinds.json and results/thinking_kinds.md.
"""

import json
from collections.abc import Mapping
from pathlib import Path

from overthink.measures import (
    LONG_BUDGET,
    STRONG_SHARE,
    WEAK_SHARE,
    Read,
    stopping_level,
    strong_ratio,
    weak_hands,
    worth_at,
)
from overthink.runs import RUNS, Run
from overthink.tables import (
    BUDGET,
    KINDS,
    SHAKY,
    WAYS,
    Group,
    every_game,
    game_words,
    load_group,
    measure,
    open_games,
    save,
    show,
    show_hands,
    show_stop,
    table,
)

ROOT = Path(__file__).resolve().parent.parent
SHOWN_BUDGETS = (1, 4, 16, 64, 256, 1024)
WORDS = {"stopping_point": show_stop, "break_even_hands": show_hands}  # why a number is missing
MEASURES: dict[str, tuple[str, Read]] = {
    "weak_worth": (
        "Weak bots: how much training is thinking worth? (1,024 steps)",
        worth_at(WEAK_SHARE, BUDGET),
    ),
    "strong_worth": (
        "Strong bots: how much training is thinking worth? (4,096 steps)",
        worth_at(STRONG_SHARE, LONG_BUDGET),
    ),
    "strong_ratio": (
        "Strong bots: loss with thinking divided by loss without it (1,024 steps)",
        strong_ratio(BUDGET),
    ),
    "stopping_point": (
        "Passes of training after which thinking stops helping (1,024 steps)",
        stopping_level(BUDGET),
    ),
    "break_even_hands": (
        "Weak bots: hands over which thinking is the cheaper choice (best budget)",
        weak_hands,
    ),
}


def read_group(group: Group, plan: Mapping) -> dict:
    """Every number about one game, kind of thinking and timing."""
    found: dict = {name: measure(group, read) for name, (_, read) in MEASURES.items()}
    found["words"] = {name: say(group) for name, say in WORDS.items()}
    found["weak_worth_by_budget"] = {
        budget: measure(group, worth_at(WEAK_SHARE, budget)) for budget in plan["budgets"]
    }
    return found


def read_all(plan: Mapping, runs: Path) -> dict:
    """[timing][kind][game]"""
    return {
        timing: {
            kind: {
                game: read_group(load_group(runs, Run(game, "full", kind), timing), plan)
                for game in every_game(plan)
            }
            for kind in KINDS
            if timing in plan["thinking"][kind]
        }
        for timing in WAYS
    }


def by_kind(found: Mapping, name: str, plan: Mapping) -> str:
    """One measure: a row for each game, a column for each kind of thinking."""

    def cell(numbers: Mapping) -> str:
        return numbers["words"].get(name) or show(numbers[name])

    rows = [
        [game_words(game, plan), *(cell(found[kind][game]) for kind in found)]
        for game in every_game(plan)
    ]
    return table(["Game", *(KINDS[kind] for kind in found)], rows)


def by_budget(numbers: Mapping, plan: Mapping) -> str:
    """Worth for the weak bot: a row for each scored game, a column for each budget."""
    shown = [budget for budget in SHOWN_BUDGETS if budget in plan["budgets"]]
    rows = [
        [game_words(game), *(show(numbers[game]["weak_worth_by_budget"][b]) for b in shown)]
        for game in open_games(plan, scored=True)
    ]
    return table(["Steps per plan", *(f"{budget:,}" for budget in shown)], rows)


def report(found: Mapping, plan: Mapping) -> list[str]:
    parts = [
        "# Five kinds of thinking",
        "Made by `scripts/thinking_kinds.py`. Full training passes, 20 random starts, 95% "
        "intervals in brackets. A weak bot loses 25% of what random play loses, a strong one "
        "0.1%. The plan scores the games with a star. The locked games were run last, after the "
        "prediction was on GitHub. The one-step update only exists for every move, and its steps "
        "are playouts for each legal move.",
    ]
    for name, (title, _) in MEASURES.items():
        parts.append(f"## {title}")
        if name == "stopping_point":
            parts.append(
                f"{SHAKY.strip()} means that the ratio crosses 1 more than once, so the interval "
                "is too narrow."
            )
        for timing, words in WAYS.items():
            parts += [f"**Thinking {words}**", by_kind(found[timing], name, plan)]
    parts.append("## Weak bots: worth for each number of steps, in the scored games")
    for timing, words in WAYS.items():
        for kind, numbers in found[timing].items():
            parts += [f"**{KINDS[kind].capitalize()}, {words}**", by_budget(numbers, plan)]
    return parts


def main() -> None:
    plan = json.loads((ROOT / "plan.json").read_text())
    found = read_all(plan, ROOT / RUNS)
    print(save("thinking_kinds", found, report(found, plan)))


if __name__ == "__main__":
    main()
