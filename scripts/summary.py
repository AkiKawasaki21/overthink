"""The results on half a page, for the README.

Usage: ./run python scripts/summary.py    (after answers.py, locked_games.py, thinking_kinds.py and
                                           side_questions.py)
Reads those four reports. Writes results/summary.json and results/summary.md.
"""

import json
from collections.abc import Iterable, Mapping
from pathlib import Path

from overthink.answers import BUDGET, LOCKED_QUESTIONS, LONG_BUDGET, YES
from overthink.tables import KINDS, RESULTS, SHAKY, WAYS, every_game, number, save, table
from scripts.answers import WORDS
from scripts.locked_games import Row, copies_words, numbers_of, surely_right
from scripts.notes import new_starts_note

ROOT = Path(__file__).resolve().parent.parent
COLUMNS = {
    "weak_worth": "Weak bots: worth, times the training",
    "break_even_hands": "Weak bots: break-even hands",
    "strong_ratio": "Strong bots: loss with thinking ÷ loss without",
}
HELPS = "Strong bots: thinking for longer helps in"
NEVER = "never"
SURE = 0.95  # a yes that fewer redraws of the random starts repeat gets a mark


def read(name: str) -> dict:
    return json.loads((RESULTS / f"{name}.json").read_text())


def span(centres: Iterable[float | None]) -> str:
    """The lowest and the highest middle value. None means that thinking never pays."""
    found = list(centres)
    real = sorted(value for value in found if value is not None)
    low = NEVER if len(real) < len(found) else number(real[0])
    return f"{low} to {number(real[-1])}" if real else NEVER


def helps(found: Iterable[Mapping]) -> str:
    """In how many games the whole interval of a strong bot's worth is above 1."""
    worths = [game["strong_worth"] for game in found]
    return f"{sum(worth is not None and worth[1] > 1 for worth in worths)} of {len(worths)}"


def spans(kinds: Mapping, games: list[str]) -> list[list[str]]:
    """For each kind and way of thinking, the range over these games."""
    rows = []
    for kind, words in KINDS.items():
        for timing, way in WAYS.items():
            if kind in kinds[timing]:
                found = [kinds[timing][kind][game] for game in games]
                centres = ([x[name] and x[name][0] for x in found] for name in COLUMNS)
                row = [words.capitalize(), way, *map(span, centres), helps(found)]
                rows.append(row)
    return rows


def says_yes(answers: Mapping, locked: Mapping, key: str, timing: str) -> list[bool]:
    """What each game, family or predicted number that a question is about says on its own."""
    if key in LOCKED_QUESTIONS:
        rows = [Row(**row) for row in locked["numbers"]]
        return [row.right for row in numbers_of(rows, key, timing)]
    return [answer == YES for answer in answers["game_by_game"][key][timing].values()]


def lucky(answers: Mapping, locked: Mapping) -> dict[tuple[str, str], float]:
    """Each yes that other random starts would often turn into a no, and how often it stays."""
    return {
        (luck["test"], luck["timing"]): luck["yes"]
        for luck in locked["luck"]
        if luck["yes"] < SURE and answers["answers"][luck["test"]][luck["timing"]]["answer"] == YES
    }


def answers_table(answers: Mapping, locked: Mapping) -> str:
    """Every question, with how many of its parts say yes on their own."""
    rows = []
    for key, words in WORDS.items():
        cells = []
        for timing in WAYS:
            if timing not in answers["answers"][key]:
                cells.append("")
                continue
            alone = says_yes(answers, locked, key, timing)
            answer = answers["answers"][key][timing]["answer"]
            mark = SHAKY if (key, timing) in lucky(answers, locked) else ""
            cells.append(f"**{answer}** ({sum(alone)} of {len(alone)}){mark}")
        rows.append([key, words, *cells])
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


def doubts(answers: Mapping, locked: Mapping) -> list[str]:
    """One sentence for each yes that needed some luck."""
    rows = [Row(**row) for row in locked["numbers"]]
    parts = []
    for (key, timing), share in lucky(answers, locked).items():
        strict = all(surely_right(numbers_of(rows, key, timing)))
        end = (
            ""
            if strict
            else (
                " If the whole 95% interval had to be close to the prediction, and not just its "
                "middle, it would be a no."
            )
        )
        parts.append(
            f"{SHAKY.strip()} Question {key}, thinking {WAYS[timing]}: this yes needed some luck. "
            f"With the random starts drawn again, it is a yes in {share:.1%} of the draws.{end} "
            "See [locked_games.md](locked_games.md)."
        )
    return parts


def report(
    answers: Mapping, kinds: Mapping, side: Mapping, locked: Mapping, plan: Mapping
) -> list[str]:
    best = best_stored(side)
    if best >= 1:
        raise ValueError("the last sentence of this report is no longer true")
    games = every_game(plan)
    return [
        "# The results in short",
        "Made by `scripts/summary.py` from [answers.md](answers.md), "
        "[locked_games.md](locked_games.md), [thinking_kinds.md](thinking_kinds.md) and "
        "[side_questions.md](side_questions.md), which have every number with its 95% interval.",
        "**The answers.** In brackets: how many games say yes on their own. For 2 and 4 that is "
        "how many families, for 6 and 9 how many of the predicted numbers were right. The plan "
        "asks for all of them.",
        answers_table(answers, locked),
        *doubts(answers, locked),
        new_starts_note(),
        copies_words(
            locked["copies_right"],
            len(locked["numbers"]),
            max(int(deck) for deck in locked["numbers"][0]["copies"]),
        ),
        f"**What each kind of thinking does**, from the lowest to the highest of all {len(games)} "
        f"games, the locked ones too. {BUDGET:,} steps per plan, the best budget for break-even "
        f"hands, and {LONG_BUDGET:,} steps in the last column. It counts the games where thinking "
        "clearly makes strong bots better: worth above 1, with the whole 95% interval.",
        table(["Kind", "Thinking", *COLUMNS.values(), HELPS], spans(kinds, games)),
        "A bot in such a small game could also remember every plan. With simple thinking or "
        f"resolving, the matching extra training then costs at most {number(best)} of what the "
        "plans cost, so training is the cheaper way in every game.",
    ]


def main() -> None:
    plan = json.loads((ROOT / "plan.json").read_text())
    answers, kinds, side = read("answers"), read("thinking_kinds"), read("side_questions")
    parts = report(answers, kinds, side, read("locked_games"), plan)
    content = {"spans": spans(kinds, every_game(plan)), "stored": best_stored(side)}
    print(save("summary", content, parts))


if __name__ == "__main__":
    main()
