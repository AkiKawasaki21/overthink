"""Do the answers carry over to sampled training and to small neural networks?

Judges both with the frozen code of the tests, on the open games they were run on. That is
reported, not scored. Full passes are judged on the same games too, for a fair comparison.

Usage: ./run python scripts/training_kinds.py
Reads results/runs. Writes results/training_kinds.json and results/training_kinds.md.
"""

import json
from collections.abc import Callable, Mapping
from pathlib import Path

import numpy as np

from overthink.answers import QUESTIONS, Source, Verdict, open_answers
from overthink.fast import FastGame
from overthink.intervals import Interval, typical
from overthink.measures import STRONG_SHARE, WEAK_SHARE, strong_ratio, weak_hands, worth_at
from overthink.remember import arithmetic_per_position
from overthink.runs import RUNS, Run
from overthink.tables import (
    BUDGET,
    KINDS,
    NOT_REACHED,
    WAYS,
    Group,
    game_words,
    load_group,
    measure,
    number,
    save,
    show,
    show_hands,
    table,
)

ROOT = Path(__file__).resolve().parent.parent
TRAININGS = {"full": "full passes", "sampled": "sampled passes", "network": "neural networks"}
OTHERS = ("sampled", "network")


def games_of(plan: Mapping, training: str) -> dict[str, list[int]]:
    """The open sizes of every game that a kind of training was run on."""
    return {
        family: [size for size in sizes if size in plan["games"][family]["open"]]
        for family, sizes in plan["training"][training]["sizes"].items()
    }


def plan_for(plan: Mapping, training: str) -> dict:
    """The plan, but judged on the games that one kind of training was run on."""
    sizes = games_of(plan, training)
    games = {family: {**setup, "scored": sizes[family]} for family, setup in plan["games"].items()}
    return {**plan, "games": games}


def source_of(runs: Path, training: str) -> Source:
    """Where the tests read one kind of training."""

    def source(family: str, size: int, thinking: str, timing: str):
        return load_group(runs, Run(f"{family}-{size}", training, thinking), timing).seeds

    return source


def judge(plan: Mapping, runs: Path, training: str) -> dict[str, dict[str, Verdict]]:
    """Every open question, on the games that sampled training and networks were run on."""
    judged, source = plan_for(plan, OTHERS[0]), source_of(runs, training)
    return {
        key: {timing: question.judge(judged, source, timing) for timing in question.timings}
        for key, question in QUESTIONS.items()
    }


def folders(plan: Mapping) -> list[str]:
    if games_of(plan, OTHERS[0]) != games_of(plan, OTHERS[1]):
        raise ValueError("both kinds of training should have been run on the same games")
    return [f"{family}-{n}" for family, sizes in games_of(plan, OTHERS[0]).items() for n in sizes]


def numbers(plan: Mapping, runs: Path) -> dict:
    """[training][game][timing][kind]: worth for weak bots, and the harm to strong ones."""
    return {
        training: {
            game: {
                timing: {
                    kind: {
                        "weak_worth": measure(group, worth_at(WEAK_SHARE, BUDGET)),
                        "strong_ratio": measure(group, strong_ratio(BUDGET)),
                        "strong_worth": measure(group, worth_at(STRONG_SHARE, BUDGET)),
                    }
                    for kind in KINDS
                    if timing in plan["thinking"][kind]
                    for group in [load_group(runs, Run(game, training, kind), timing)]
                }
                for timing in WAYS
            }
            for game in folders(plan)
        }
        for training in TRAININGS
    }


def reach(plan: Mapping, runs: Path) -> dict:
    """[training][game]: loss after the least and the most training, as a share of random play's."""

    def share(group: Group, level: int) -> Interval | None:
        return measure(group, lambda curves: curves.trained[level] / curves.random_play_loss)

    return {
        training: {
            game: [share(group, level) for level in (0, -1)]
            for game in folders(plan)
            for group in [load_group(runs, Run(game, training, "simple"), "once")]
        }
        for training in TRAININGS
    }


def arithmetic(plan: Mapping, runs: Path) -> dict:
    """How much more arithmetic a network does per position, and what that does to break-even
    hands for the weak bot with simple thinking once."""
    found = {}
    for game in folders(plan):
        run = Run(game, "network", "simple")
        content = json.loads((runs / run.path).read_text())
        family, size = game.rsplit("-", 1)
        per_position = np.array(content["arithmetic"]) / np.array(content["positions_visited"])
        network = typical(per_position[:, -1].tolist())
        thinking = arithmetic_per_position(FastGame(family, int(size)))
        group = load_group(runs, run, "once")
        hands, more = measure(group, weak_hands), network.centre / thinking
        found[game] = {
            "network": network,
            "thinking": thinking,
            "hands": hands,
            "words": show_hands(group),
            "hands_by_arithmetic": hands and Interval(*(value * more for value in hands)),
        }
    return found


def answers_table(verdicts: Mapping[str, Mapping], timing: str) -> str:
    rows = [
        [key, question.words, *(made[key][timing].answer for made in verdicts.values())]
        for key, question in QUESTIONS.items()
        if timing in question.timings
    ]
    return table(["#", "Question", *verdicts], rows)


def numbers_table(found: Mapping, name: str, timing: str) -> str:
    kinds = [kind for kind in KINDS if kind in next(iter(found["full"].values()))[timing]]
    rows = [
        [game_words(game), words, *(show(found[key][game][timing][k][name]) for k in kinds)]
        for game in found["full"]
        for key, words in TRAININGS.items()
    ]
    return table(["Game", "Training", *(KINDS[kind] for kind in kinds)], rows)


def reach_table(ends: Mapping) -> str:
    def cell(pair: list[Interval | None]) -> str:
        ends = (NOT_REACHED if x is None else "{:.2%} ({:.2%} to {:.2%})".format(*x) for x in pair)
        return ", then ".join(ends)

    rows = [
        [game_words(game), *(cell(ends[training][game]) for training in TRAININGS)]
        for game in ends["full"]
    ]
    return table(["Game", *TRAININGS.values()], rows)


def arithmetic_table(work: Mapping) -> str:
    head = [
        "Game",
        "Arithmetic per position, network",
        "The same, thinking",
        "Break-even hands, by positions",
        "By arithmetic",
    ]
    rows = [
        [
            game_words(game),
            show(row["network"]),
            number(row["thinking"]),
            row["words"],
            show(row["hands_by_arithmetic"]) if row["hands"] else "",
        ]
        for game, row in work.items()
    ]
    return table(head, rows)


def both_ways(make: Callable[[str], str]) -> list[str]:
    """The same table for both ways of thinking."""
    return [part for way, words in WAYS.items() for part in (f"**Thinking {words}**", make(way))]


def report(verdicts: Mapping, found: Mapping, ends: Mapping, work: Mapping) -> list[str]:
    return [
        "# Do the answers carry over to other kinds of training?",
        "Made by `scripts/training_kinds.py`. The tests are scored on full passes only. Here the "
        "same frozen code judges sampled training (20 seeds) and small neural networks (10 "
        "seeds) on the games they were run on. The second column judges full passes on those "
        "same games.",
        *both_ways(lambda way: answers_table(verdicts, way)),
        "## How far each kind of training got",
        "Loss after the least and the most training, as a share of what random play loses. A "
        "weak bot is at 25%, a strong one at 0.1%.",
        reach_table(ends),
        "## Weak bots: how much training is thinking worth? (1,024 steps)",
        *both_ways(lambda way: numbers_table(found, "weak_worth", way)),
        "## Strong bots: loss with thinking divided by loss without it (1,024 steps)",
        *both_ways(lambda way: numbers_table(found, "strong_ratio", way)),
        "## Networks: positions against arithmetic",
        "A network does far more arithmetic for each position than CFR+ does. Counted in "
        "arithmetic, its training costs more, so thinking pays for more hands. Weak bots, simple "
        "thinking once.",
        arithmetic_table(work),
    ]


def main() -> None:
    plan, runs = json.loads((ROOT / "plan.json").read_text()), ROOT / RUNS
    verdicts = {
        "full passes, scored games": open_answers(plan, runs),
        **{f"{words}, these games": judge(plan, runs, key) for key, words in TRAININGS.items()},
    }
    found, ends, work = numbers(plan, runs), reach(plan, runs), arithmetic(plan, runs)
    content = {
        "answers": {
            column: {key: {t: v.answer for t, v in by.items()} for key, by in made.items()}
            for column, made in verdicts.items()
        },
        "evidence": {
            column: {key: {t: v.evidence for t, v in by.items()} for key, by in made.items()}
            for column, made in verdicts.items()
        },
        "numbers": found,
        "reach": ends,
        "arithmetic": work,
    }
    print(save("training_kinds", content, report(verdicts, found, ends, work)))


if __name__ == "__main__":
    main()
