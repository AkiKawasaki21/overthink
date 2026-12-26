"""The plan's side questions (PLAN.md, section 6). Reported, not scored.

- What does safety cost? How much of simple thinking's worth do the safe kinds keep?
- Where does safe thinking start to raise the loss, and does more thinking move that point?
- Does thinking backfire because there is too little of it, or because of a wrong belief?
- What if a bot in a tiny game remembers every plan it ever made?
- What does planning again cost with safe thinking? Like question 8, but for every game, and for
  strong bots after 1,024 steps too.
Why the backfire fades in bigger decks has its own script, why_fade.py.

Usage: ./run python scripts/side_questions.py
Reads results/runs. Writes results/side_questions.json and results/side_questions.md.
"""

import json
from collections.abc import Callable, Mapping
from functools import partial
from pathlib import Path

from overthink.intervals import Interval
from overthink.measures import (
    LONG_BUDGET,
    STRONG_SHARE,
    WEAK_SHARE,
    planning_again,
    stopping_level,
    strong_ratio,
    weak_hands,
    worth_at,
)
from overthink.remember import cost_of_all_plans
from overthink.runs import RUNS, Run
from overthink.tables import (
    BUDGET,
    KINDS,
    SHAKY,
    WAYS,
    Group,
    best_stored_value,
    every_game,
    game_words,
    load_group,
    measure,
    number,
    save,
    share_kept,
    show,
    show_hands,
    show_stop,
    table,
)

ROOT = Path(__file__).resolve().parent.parent
SAFE = ("resolving", "max_margin", "resolving_with_prior")
STOPPING_BUDGETS = (256, 512, 1024)
CAUSE_BUDGETS = (256, BUDGET, LONG_BUDGET)
STORED = ("simple", "resolving")
NO_SHARE = "no share"
AGAIN = {  # which bots, and how many steps for each plan
    f"Weak bots, {BUDGET:,} steps": (WEAK_SHARE, BUDGET),
    f"Strong bots, {BUDGET:,} steps": (STRONG_SHARE, BUDGET),
    f"Strong bots, {LONG_BUDGET:,} steps": (STRONG_SHARE, LONG_BUDGET),
}

Load = Callable[[str, str, str], Group]  # game, kind of thinking, timing


def safety(load: Load, game: str, timing: str) -> dict:
    """Worth for the weak bot with each kind, and the share of simple's that is left.

    A share only means something if simple thinking is clearly worth extra training.
    """
    simple = load(game, "simple", timing)
    read = worth_at(WEAK_SHARE, BUDGET)
    worth = {kind: measure(load(game, kind, timing), read) for kind in ("simple", *SAFE)}
    clear = worth["simple"] is not None and worth["simple"].low > 1
    return {
        "worth": worth,
        "kept": {k: share_kept(simple, load(game, k, timing)) if clear else None for k in SAFE},
    }


def safe_stops(load: Load, game: str, timing: str) -> dict:
    """The training after which resolving starts to raise the loss, for each budget."""
    group = load(game, "resolving", timing)
    return {
        "passes": {b: measure(group, stopping_level(b)) for b in STOPPING_BUDGETS},
        "words": [show_stop(group, b) for b in STOPPING_BUDGETS],
    }


def causes(load: Load, game: str, timing: str) -> dict:
    """What more thinking does to the harm for strong bots."""
    return {
        kind: {b: measure(load(game, kind, timing), strong_ratio(b)) for b in CAUSE_BUDGETS}
        for kind in STORED
    }


def stored(load: Load, game: str, timing: str) -> dict:
    """Break-even hands, next to a bot that remembers every plan."""
    family, size = game.rsplit("-", 1)
    found = {}
    for kind in STORED:
        group = load(game, kind, timing)
        cost = partial(cost_of_all_plans, family, int(size), kind, timing)
        worth, hands = measure(group, worth_at(WEAK_SHARE, BUDGET)), measure(group, weak_hands)
        once = measure(group, best_stored_value(cost))
        found[kind] = {
            "worth": worth,
            "hands": hands,
            "stored": once,
            "words": [show(worth), show_hands(group), show(once) if hands else ""],
        }
    return found


def again(load: Load, game: str) -> dict[str, Interval | None]:
    """With resolving: loss when planning before every move, divided by loss when planning once."""
    once, every = (load(game, "resolving", timing).seeds for timing in WAYS)
    return {words: planning_again(once, every, *bot) for words, bot in AGAIN.items()}


QUESTIONS = {"safety": safety, "safe_stops": safe_stops, "causes": causes, "stored": stored}


def by_game(rows: Mapping, head: list[str], cells: Callable[[Mapping], list[str]], plan) -> str:
    """One row for each game."""
    return table(
        ["Game", *head], [[game_words(game, plan), *cells(found)] for game, found in rows.items()]
    )


def share(kept: Interval | None) -> str:
    return NO_SHARE if kept is None else "{:.0%} ({:.0%} to {:.0%})".format(*kept)


def safety_table(rows: Mapping, plan: Mapping) -> str:
    return table(
        ["Game", "Simple", *(f"{KINDS[kind].capitalize()}, share kept" for kind in SAFE)],
        [
            [
                game_words(game, plan),
                show(found["worth"]["simple"]),
                *(f"{show(found['worth'][k])}, {share(found['kept'][k])}" for k in SAFE),
            ]
            for game, found in rows.items()
        ],
    )


def worst_again(rows: Mapping[str, Mapping[str, Interval | None]]) -> str:
    """The game where planning again costs most, for each column."""
    parts = []
    for words in next(iter(rows.values())):
        real = [(ratio.centre, game) for game, x in rows.items() if (ratio := x[words])]
        if not real:
            raise ValueError(f"nothing to compare: {words}")
        cost, game = max(real)
        parts.append(f"{words[0].lower()}{words[1:]}: {number(cost)} in {game_words(game)}")
    return f"The highest middle value for {'; for '.join(parts)}."


def report(found: Mapping, plan: Mapping) -> list[str]:
    steps = [f"{budget:,} steps" for budget in STOPPING_BUDGETS]
    kinds = [f"{KINDS[k].capitalize()}, {b:,} steps" for k in STORED for b in CAUSE_BUDGETS]
    twice = [
        f"{KINDS[k].capitalize()}: {what}"
        for k in STORED
        for what in ("worth", "break-even hands", "if it remembers everything")
    ]
    parts = [
        "# The side questions",
        "Made by `scripts/side_questions.py`. Reported, not scored. Full training passes, 20 "
        "random starts, 95% intervals in brackets. The plan scores the games with a star. The "
        "locked games were run last, after the prediction was on GitHub.",
        "## What does safety cost?",
        "Worth for weak bots after 1,024 steps. The share is how much of the *extra* training "
        "that simple thinking is worth the safe kind keeps. There is no share where simple "
        "thinking is not clearly worth extra training (its interval reaches 1).",
        safety_table(found["safety"]["once"], plan),
        "**Thinking every move**",
        safety_table(found["safety"]["every_move"], plan),
        "## Where does safe thinking start to raise the loss?",
        "Passes of training after which resolving no longer helps. If more steps move that "
        "point, the cause is too little thinking, not the method. "
        f"{SHAKY.strip()} means that the ratio crosses 1 more than once, so the interval is too "
        "narrow.",
    ]
    for timing, words in WAYS.items():
        rows = found["safe_stops"][timing]
        parts += [f"**Thinking {words}**", by_game(rows, steps, lambda x: x["words"], plan)]
    parts += [
        "## Too little thinking, or a wrong belief?",
        "Strong bots: loss with thinking divided by loss without it. Harm from too little "
        "thinking should shrink with more steps. Harm from a wrong belief should not.",
    ]
    for timing, words in WAYS.items():
        rows = found["causes"][timing]
        parts += [
            f"**Thinking {words}**",
            by_game(rows, kinds, lambda x: [show(v) for k in STORED for v in x[k].values()], plan),
        ]
    parts += [
        "## What if the bot remembers everything?",
        "Break-even hands suppose that the bot forgets its plans after each hand. A bot in a "
        "tiny game could keep them and pay for every plan only once. The last column of each kind "
        "is then the matching extra training divided by the cost of all plans, for the budget "
        "that looks best. Below 1, training is the cheaper way. Weak bots.",
    ]
    for timing, words in WAYS.items():
        rows = found["stored"][timing]
        parts += [
            f"**Thinking {words}**",
            by_game(rows, twice, lambda x: [v for k in STORED for v in x[k]["words"]], plan),
        ]
    parts += [
        "## What does planning again cost when it is safe?",
        "Resolving: loss when planning before every move, divided by loss when planning once. "
        "Question 8 allows 1.10, and asks about the first and the last column. "
        + worst_again(found["again"]),
        by_game(found["again"], list(AGAIN), lambda x: [show(v) for v in x.values()], plan),
    ]
    parts.append(
        "Why the backfire fades in bigger decks: see [why_fade.md](why_fade.md). Why 16 ranks "
        "breaks the pattern: see [bluffs.md](bluffs.md)."
    )
    return parts


def main() -> None:
    plan = json.loads((ROOT / "plan.json").read_text())

    def load(game: str, kind: str, timing: str) -> Group:
        return load_group(ROOT / RUNS, Run(game, "full", kind), timing)

    found: dict[str, dict] = {
        name: {t: {game: work(load, game, t) for game in every_game(plan)} for t in WAYS}
        for name, work in QUESTIONS.items()
    }
    found["again"] = {game: again(load, game) for game in every_game(plan)}
    print(save("side_questions", found, report(found, plan)))


if __name__ == "__main__":
    main()
