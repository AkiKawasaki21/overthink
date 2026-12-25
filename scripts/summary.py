"""The results of the open games on half a page, for the README.

Usage: ./run python scripts/summary.py    (after answers.py, thinking_kinds.py, side_questions.py)
Reads those three reports. Writes results/summary.json and results/summary.md.
"""

import json
from collections.abc import Iterable, Mapping
from pathlib import Path

from overthink.answers import QUESTIONS, YES
from overthink.tables import KINDS, RESULTS, WAYS, number, open_games, save, table

ROOT = Path(__file__).resolve().parent.parent
COLUMNS = {
    "weak_worth": "Weak bots: worth, times the training",
    "break_even_hands": "Weak bots: break-even hands",
    "strong_ratio": "Strong bots: loss with thinking ÷ loss without",
}
NEVER = "never"


def read(name: str) -> dict:
    return json.loads((RESULTS / f"{name}.json").read_text())


def span(centres: Iterable[float | None]) -> str:
    """The lowest and the highest middle value. None means that thinking never pays."""
    found = list(centres)
    real = sorted(value for value in found if value is not None)
    low = NEVER if len(real) < len(found) else number(real[0])
    return f"{low} to {number(real[-1])}" if real else NEVER


def spans(kinds: Mapping, games: list[str]) -> list[list[str]]:
    """For each kind and way of thinking, the range over the scored games."""
    rows = []
    for kind, words in KINDS.items():
        for timing, way in WAYS.items():
            if kind in kinds[timing]:
                found = [kinds[timing][kind][game] for game in games]
                centres = ([x[name] and x[name][0] for x in found] for name in COLUMNS)
                rows.append([words.capitalize(), way, *map(span, centres)])
    return rows


def answers_table(answers: Mapping) -> str:
    """Every open question, with how many games say yes on their own."""
    rows = []
    for key, question in QUESTIONS.items():
        cells = []
        for timing in WAYS:
            if timing not in answers["answers"][key]:
                cells.append("")
                continue
            alone = answers["game_by_game"][key][timing].values()
            yes = sum(answer == YES for answer in alone)
            answer = answers["answers"][key][timing]["answer"]
            cells.append(f"**{answer}** ({yes} of {len(alone)})")
        rows.append([key, question.words, *cells])
    return table(["#", "Question", *(f"Thinking {way}" for way in WAYS.values())], rows)


def best_stored(side: Mapping) -> float:
    """The best case for a bot that remembers every plan, over all games and both kinds."""
    values = [
        numbers["stored"][0]
        for games in side["stored"].values()
        for kinds in games.values()
        for numbers in kinds.values()
        if numbers["stored"]
    ]
    return max(values)


def report(answers: Mapping, kinds: Mapping, side: Mapping, plan: Mapping) -> list[str]:
    best = best_stored(side)
    if best >= 1:
        raise ValueError("the last sentence of this report is no longer true")
    games = open_games(plan, scored=True)
    return [
        "# The open games in short",
        "Made by `scripts/summary.py` from [answers.md](answers.md), "
        "[thinking_kinds.md](thinking_kinds.md) and [side_questions.md](side_questions.md), "
        "which have every number with its 95% interval.",
        "**The answers.** In brackets: how many games (or, for 2 and 4, families) say yes on "
        "their own. The plan asks for all of them.",
        answers_table(answers),
        f"**What each kind of thinking does**, from the lowest to the highest of the {len(games)} "
        "scored games. 1,024 steps per plan, and the best budget for break-even hands.",
        table(["Kind", "Thinking", *COLUMNS.values()], spans(kinds, games)),
        "A bot in such a small game could also remember every plan. With simple thinking or "
        f"resolving, the matching extra training then costs at most {number(best)} of what the "
        "plans cost, so training is the cheaper way in every open game.",
    ]


def main() -> None:
    plan = json.loads((ROOT / "plan.json").read_text())
    answers, kinds, side = read("answers"), read("thinking_kinds"), read("side_questions")
    parts = report(answers, kinds, side, plan)
    content = {"spans": spans(kinds, open_games(plan, scored=True)), "stored": best_stored(side)}
    print(save("summary", content, parts))


if __name__ == "__main__":
    main()
