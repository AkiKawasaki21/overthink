"""Answers the plan's nine questions.

Usage: ./run python scripts/answers.py
Reads PREDICTION.md and results/runs. Writes results/answers.json and results/answers.md.
"""

import json
from collections.abc import Mapping, Sequence
from pathlib import Path

from overthink.answers import (
    LOCKED_QUESTIONS,
    QUESTIONS,
    SIZES_FOR_A_TREND,
    YES,
    Source,
    Verdict,
    all_answers,
)
from overthink.locks import PREDICTION
from overthink.measures import Curves
from overthink.runs import RUNS, Run
from overthink.tables import GAMES, WAYS, game_words, load_group, save, show, table
from scripts.notes import new_starts_note

ROOT = Path(__file__).resolve().parent.parent
RULE_QUESTION = "6"  # its yes for thinking once needs a note
WORDS = dict(sorted({**{k: q.words for k, q in QUESTIONS.items()}, **LOCKED_QUESTIONS}.items()))
MARKS = {
    "1": "worth above 1.25 in every game",
    "2": "a downward trend in both games: the whole interval below 1",
    "3": "ratio above 1.10 in every game, after 1,024 and after 4,096 steps",
    "4": "a downward trend in both games: the whole interval below 1",
    "5": "ratio below 1.05 in every game, for both kinds",
    "6": "all three numbers for 20 ranks within a factor of 1.25, and learned from small decks",
    "7": "worth above 1.10 for weak bots and above 1 for strong ones, in every game",
    "8": "at most 1.10 times the loss of thinking once, in every game",
    "9": "the worth of resolving with 20 ranks within a factor of 1.10",
}
TRENDS = ("2", "4")  # these compare sizes, so they are about a whole game family


def parts_of(plan: Mapping, key: str) -> dict[str, dict]:
    """The plan cut down to one scored game, or to one family for the questions about trends."""
    parts = {}
    for family, setup in plan["games"].items():
        if key in TRENDS:
            if len(setup["scored"]) >= SIZES_FOR_A_TREND:
                parts[GAMES[family][0]] = {**plan, "games": {family: setup}}
            continue
        for size in setup["scored"]:
            only = {**setup, "scored": [size]}
            parts[game_words(f"{family}-{size}")] = {**plan, "games": {family: only}}
    return parts


def game_by_game(plan: Mapping, source: Source) -> dict[str, dict[str, dict[str, str]]]:
    """[question][timing][game]: what the frozen code says about each game alone."""
    return {
        key: {
            timing: {
                name: question.judge(part, source, timing).answer
                for name, part in parts_of(plan, key).items()
            }
            for timing in question.timings
        }
        for key, question in QUESTIONS.items()
    }


def split_table(alone: Mapping[str, Mapping[str, Mapping[str, str]]]) -> str:
    """How many games say yes, and which ones do not."""
    rows = []
    for key, by_timing in alone.items():
        for timing, by_game in by_timing.items():
            yes = sum(answer == YES for answer in by_game.values())
            others = [f"{name} ({a})" for name, a in by_game.items() if a != YES]
            count = f"{yes} of {len(by_game)}"
            rows.append([key, WAYS[timing], count, "; ".join(others) or "none"])
    return table(["#", "Thinking", "Say yes", "The others"], rows)


def words(value) -> str:
    """One piece of evidence, as the report writes it."""
    if isinstance(value, list):
        return ", ".join(game_words(game) for game in value) or "none"
    if isinstance(value, int | str):
        return str(value)
    return show(value)


def flat(evidence: Mapping, before: str = "") -> dict[str, object]:
    """Nested evidence as one list of lines."""
    lines: dict[str, object] = {}
    for key, value in evidence.items():
        name = f"{before}{key}"
        if isinstance(value, Mapping):
            lines |= flat(value, f"{name}: ")
        else:
            lines[name] = value
    return lines


def summary(found: Mapping[str, Mapping[str, Verdict]]) -> str:
    rows = [
        [
            key,
            WORDS[key],
            *(f"**{verdicts[way].answer}**" if way in verdicts else "" for way in WAYS),
            MARKS[key],
        ]
        for key, verdicts in found.items()
    ]
    return table(["#", "Question", "Thinking once", "Thinking every move", "Yes means"], rows)


def evidence_table(verdicts: Mapping[str, Verdict]) -> str:
    """The numbers behind one question, one column per way of thinking."""
    columns = {way: flat(verdict.evidence) for way, verdict in verdicts.items()}
    names = dict.fromkeys(name for column in columns.values() for name in column)
    rows = [
        [name, *(words(column[name]) if name in column else "" for column in columns.values())]
        for name in names
    ]
    return table(["", *(f"Thinking {WAYS[way]}" for way in columns)], rows)


def report(found: Mapping[str, Mapping[str, Verdict]], alone: Mapping) -> list[str]:
    parts = [
        "# The nine answers",
        "Made by `scripts/answers.py` with the frozen code in `overthink/answers.py`. Full "
        "training passes, 20 random starts, 95% intervals in brackets. Tests 6 and 9 compare the "
        "prediction with Leduc with 20 ranks, which stayed locked until the prediction was on "
        "GitHub. The other tests are about the open games. A weak bot loses 25% of what random "
        "play loses, a strong one 0.1%. Crossings count how often the raw ratio crosses 1. More "
        "than one means that the interval of that stopping point is too narrow.",
        summary(found),
        new_starts_note(),
        "**One game that says no makes the whole answer no.** Here is the same frozen code on one "
        "game at a time. Questions 2 and 4 compare sizes, so they look at a whole family.",
        split_table(alone),
    ]
    for key, verdicts in found.items():
        locked = "Every number is in [locked_games.md](locked_games.md)."
        behind = locked if key in LOCKED_QUESTIONS else evidence_table(verdicts)
        parts += [f"## {key}. {WORDS[key]}", behind]
        if key == RULE_QUESTION:
            parts.append(new_starts_note())
    return parts


def main() -> None:
    plan = json.loads((ROOT / "plan.json").read_text())
    found = all_answers(plan, ROOT / RUNS, (ROOT / PREDICTION).read_text())

    def source(family: str, size: int, thinking: str, timing: str) -> Sequence[Curves]:
        return load_group(ROOT / RUNS, Run(f"{family}-{size}", "full", thinking), timing).seeds

    alone = game_by_game(plan, source)  # type: ignore[arg-type]
    content = {
        "answers": {
            key: {way: verdict._asdict() for way, verdict in verdicts.items()}
            for key, verdicts in found.items()
        },
        "game_by_game": alone,
    }
    print(save("answers", content, report(found, alone)))


if __name__ == "__main__":
    main()
