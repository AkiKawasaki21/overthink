"""Was the prediction right? Puts PREDICTION.md next to what the locked games really did.

Every judgement comes from the frozen code of the tests. Tests 6 and 9 are about Leduc with 20
ranks. The guesses for the other two locked games are reported, not scored. The other tests are
repeated on the locked games, as the plan promised (PLAN.md, section 6).

Usage: ./run python scripts/locked_games.py    (after `scripts/sweep.py locked`)
Reads PREDICTION.md and results/runs. Writes results/locked_games.json and results/locked_games.md.
"""

import json
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

import numpy as np

from overthink.answers import (
    BUDGET,
    CLOSE,
    FITS,
    LOCKED_QUESTIONS,
    LONG_JUMP_FROM,
    QUESTIONS,
    RULE_NUMBERS,
    SAFE_CLOSE,
    SIZES_FOR_A_TREND,
    TARGET,
    YES,
    Source,
    Verdict,
    _is_right,
    _off,
    read_prediction,
    rule_predicts,
    safe_rate_holds,
)
from overthink.locks import PREDICTION
from overthink.measures import Curves, Read, stopping_level, weak_hands, weak_worth
from overthink.runs import RUNS, Run
from overthink.tables import SHAKY, WAYS, Group, game_words, load_group, measure, save, table
from scripts.answers import TRENDS, evidence_table
from scripts.notes import new_starts_note
from scripts.predict import NAMES, SAFE, SHOWN, Load, said, values_of

ROOT = Path(__file__).resolve().parent.parent
MAIN_GAME = "{}-{}".format(*TARGET)
TOO_FEW = "too few sizes"
READS: dict[str, Read] = {  # as in the frozen code of tests 6 and 9
    "stopping_point": stopping_level(BUDGET),
    "worth": weak_worth(BUDGET),
    "break_even_hands": weak_hands,
    SAFE: weak_worth(BUDGET),
}
DRAWS = 1000  # of 20 random starts, to see how much of an answer was luck
Verdicts = Mapping[str, Mapping[str, Verdict]]  # [test][timing]
Repeated = Mapping[str, Mapping[str, Mapping[str, Verdict]]]  # [test][timing][family]


class Row(NamedTuple):
    """One predicted number for 20 ranks and the real one. None: the number does not exist."""

    name: str
    timing: str
    real: float | None
    low: float | None  # its 95% interval, if it has one
    high: float | None
    shown: str  # the same in words, or why there is none
    rule: float | None  # fitted on all open decks
    small: float | None  # fitted on 3 to 8 ranks only
    copies: dict[int, float | None]  # the value of a smaller deck
    right: bool  # by the rule of test 6, or of test 9 for the safe rate


class Guessed(NamedTuple):
    """One guess for another locked game and the real number."""

    game: str
    name: str
    timing: str
    real: float | None
    shown: str
    guess: float | None


class Luck(NamedTuple):
    """How often a test would say yes with other random starts."""

    test: str
    timing: str
    yes: float  # share of the draws
    weakest: str | None  # the number that is wrong most often, if any ever is


def off(guess: float | None, real: float | None) -> str:
    """By what factor a guess misses, and on which side."""
    if guess is None or real is None:
        found = "does not exist" if real is None else "exists"
        return f"{'right' if guess is real else 'wrong'}, it {found}"
    factor = f"{_off(guess, real):.2f}"
    if factor == "1.00":
        return factor
    return f"{factor} ({'too high' if guess > real else 'too low'})"


def is_close(guess: float | None, real: float | None, factor: float) -> bool:
    """Whether a guess is within a factor of the truth, or both do not exist."""
    if guess is None or real is None:
        return guess is real
    return _off(guess, real) <= factor


def in_words(load: Load, game: str, name: str, timing: str) -> str:
    """The real number with its interval, or why there is none."""
    return SHOWN[name](group_for(load, game, name, timing))


def group_for(load: Load, game: str, name: str, timing: str) -> Group:
    """The results that one number is read from."""
    family, size = game.rsplit("-", 1)
    return load(family, int(size), "resolving" if name == SAFE else "simple", timing)


def limits(load: Load, game: str, name: str, timing: str) -> tuple[float | None, float | None]:
    """The 95% interval of one number."""
    found = measure(group_for(load, game, name, timing), READS[name])
    return (found.low, found.high) if found else (None, None)


def main_test(load: Load, plan: Mapping, prediction: Mapping) -> list[Row]:
    """Every number that was predicted for 20 ranks, next to the truth and to simple copies."""
    family, size = TARGET
    copied = (LONG_JUMP_FROM[1], max(plan["games"][family]["open"]))
    rows = []
    for timing in WAYS:
        guess = prediction[MAIN_GAME][timing]
        values = values_of(load, family, [*copied, size], timing)
        for name in NAMES:
            real, copies = values[name][size], {n: values[name][n] for n in copied}
            words = in_words(load, MAIN_GAME, name, timing)
            ends = limits(load, MAIN_GAME, name, timing)
            if name == SAFE:
                rule, small = guess[SAFE], None
                right = is_close(rule, real, SAFE_CLOSE)
            else:
                rule, small = (guess[fit][name] for fit in FITS)
                right = _is_right(real, copies[LONG_JUMP_FROM[1]], rule, small)
            rows.append(Row(name, timing, real, *ends, words, rule, small, copies, right))
    return rows


def other_games(load: Load, plan: Mapping, prediction: Mapping) -> list[Guessed]:
    """The guesses for the two locked games that are not scored."""
    rows = []
    for family, setup in plan["games"].items():
        for size in setup["locked"]:
            game = f"{family}-{size}"
            if game == MAIN_GAME:
                continue
            for timing in WAYS:
                values = values_of(load, family, [size], timing)
                for name in NAMES:
                    words = in_words(load, game, name, timing)
                    guess = prediction[game][timing][name]
                    rows.append(Guessed(game, name, timing, values[name][size], words, guess))
    return rows


def source_of(load: Load) -> Source:
    def source(family: str, size: int, thinking: str, timing: str) -> list[Curves]:
        return list(load(family, size, thinking, timing).seeds)

    return source


def frozen_verdicts(load: Load, prediction: Mapping) -> dict[str, dict[str, Verdict]]:
    """Tests 6 and 9, exactly as the proof judges them."""
    source = source_of(load)
    return {
        "6": {timing: rule_predicts(source, timing, prediction) for timing in WAYS},
        "9": {timing: safe_rate_holds(source, timing, prediction) for timing in WAYS},
    }


def numbers_of(rows: Sequence[Row], test: str, timing: str) -> list[Row]:
    """The numbers that one test is about."""
    names = RULE_NUMBERS if test == "6" else (SAFE,)
    return [row for row in rows if row.timing == timing and row.name in names]


def check_agreement(rows: Sequence[Row], verdicts: Verdicts) -> None:
    """Stop if judging number by number does not add up to what the frozen tests say."""
    for test, by_timing in verdicts.items():
        for timing, verdict in by_timing.items():
            all_right = all(row.right for row in numbers_of(rows, test, timing))
            if all_right != (verdict.answer == YES):
                raise ValueError(f"test {test} ({timing}) does not agree with its numbers")


def other_starts(load: Load, rng: np.random.Generator) -> Source:
    """The same results, as if 20 other random starts had been drawn: with repeats."""

    def source(family: str, size: int, thinking: str, timing: str) -> list[Curves]:
        seeds = load(family, size, thinking, timing).seeds
        return [seeds[i] for i in rng.integers(0, len(seeds), len(seeds))]

    return source


def wrong_numbers(evidence: Mapping) -> list[str]:
    """Which of the three numbers of test 6 were wrong, from what the frozen test found."""
    guess, copied = evidence["predicted"], evidence["copied from 8 ranks"]
    return [
        name
        for name, real in evidence["truth"].items()
        if not _is_right(real, copied[name], *(guess[fit][name] for fit in FITS))
    ]


def redrawn(load: Load, prediction: Mapping, draws: int = DRAWS) -> list[Luck]:
    """How often tests 6 and 9 would say yes with other random starts."""
    rng, found = np.random.default_rng(1), []
    for timing in WAYS:
        source, wrong, yes = other_starts(load, rng), Counter[str](), Counter[str]()
        for _ in range(draws):
            six = rule_predicts(source, timing, prediction)
            yes["6"] += six.answer == YES
            yes["9"] += safe_rate_holds(source, timing, prediction).answer == YES
            wrong.update(wrong_numbers(six.evidence))
        weakest = wrong.most_common(1)[0][0] if wrong else None
        found.append(Luck("6", timing, yes["6"] / draws, weakest))
        found.append(Luck("9", timing, yes["9"] / draws, None))
    return found


def luck_words(lucks: Sequence[Luck]) -> str:
    """The same in a sentence for each way of thinking."""
    words = []
    for timing, way in WAYS.items():
        six, nine = (x for test in "69" for x in lucks if (x.test, x.timing) == (test, timing))
        weak = (
            f" The number that fails most often: {lower(NAMES[six.weakest])}."
            if six.weakest
            else ""
        )
        words.append(
            f"Thinking {way}, test 6 then says yes in {six.yes:.1%} of the draws and test 9 in "
            f"{nine.yes:.1%}.{weak}"
        )
    return " ".join(words)


def lower(words: str) -> str:
    return words[0].lower() + words[1:]


def with_locked(plan: Mapping, test: str) -> dict:
    """The plan, but scored on the locked games. Tests about trends need several sizes, so they get
    the locked one on top of the scored ones."""
    games = {
        family: {
            **setup,
            "scored": [*(setup["scored"] if test in TRENDS else []), *setup["locked"]],
        }
        for family, setup in plan["games"].items()
    }
    return {**plan, "games": games}


def repeated(plan: Mapping, source: Source) -> dict[str, dict[str, dict[str, Verdict]]]:
    """Tests 1 to 5, 7 and 8 on each locked game alone."""
    found: dict[str, dict[str, dict[str, Verdict]]] = {}
    for test, question in QUESTIONS.items():
        games = with_locked(plan, test)["games"]
        parts = {
            family: {**plan, "games": {family: setup}}
            for family, setup in games.items()
            if test not in TRENDS or len(setup["scored"]) >= SIZES_FOR_A_TREND
        }
        found[test] = {
            timing: {family: question.judge(part, source, timing) for family, part in parts.items()}
            for timing in question.timings
        }
    return found


def behind(plan: Mapping, source: Source) -> dict[str, dict[str, Verdict]]:
    """The same, judged on all locked games at once. Its evidence has every number."""
    return {
        test: {
            timing: question.judge(with_locked(plan, test), source, timing)
            for timing in question.timings
        }
        for test, question in QUESTIONS.items()
    }


def verdict_table(rows: Sequence[Row], verdicts: Verdicts) -> str:
    """Tests 6 and 9, with how many of their numbers were right."""
    lines = []
    for test, by_timing in verdicts.items():
        cells = []
        for timing in WAYS:
            some = numbers_of(rows, test, timing)
            count = f"({sum(row.right for row in some)} of {len(some)})"
            cells.append(f"**{by_timing[timing].answer}** {count}")
        lines.append([test, LOCKED_QUESTIONS[test], *cells])
    return table(["#", "Question", *(f"Thinking {way}" for way in WAYS.values())], lines)


def truth_table(rows: Sequence[Row]) -> str:
    """The prediction, the truth, and whether that counts as right."""
    lines = [
        [
            NAMES[row.name],
            WAYS[row.timing],
            said(row.rule),
            row.shown,
            off(row.rule, row.real),
            f"**{'yes' if row.right else 'no'}**",
        ]
        for name in NAMES
        for row in rows
        if row.name == name
    ]
    head = ["Number", "Thinking", "Predicted", "The truth", "Off by a factor of", "Right?"]
    return table(head, lines)


def copies_table(rows: Sequence[Row]) -> str:
    """The prediction from small decks, and what simply copying a deck would have said."""
    decks = list(rows[0].copies)
    lines = []
    for name in NAMES:
        for row in rows:
            if row.name != name:
                continue
            small = ["", ""] if name == SAFE else [said(row.small), off(row.small, row.real)]
            copies = [x for n in decks for x in (said(row.copies[n]), off(row.copies[n], row.real))]
            lines.append([NAMES[name], WAYS[row.timing], *small, *copies])
    head = ["Number", "Thinking", "From small decks", "Off by"]
    return table([*head, *(x for n in decks for x in (f"Copy of {n} ranks", "Off by"))], lines)


def guesses_table(rows: Sequence[Guessed], game: str) -> str:
    lines = [
        [NAMES[name], WAYS[row.timing], said(row.guess), row.shown, off(row.guess, row.real)]
        for name in NAMES
        for row in rows
        if (row.game, row.name) == (game, name)
    ]
    return table(["Number", "Thinking", "Guess", "The truth", "Off by a factor of"], lines)


def repeated_table(plan: Mapping, found: Repeated) -> str:
    """The answer for each locked game alone."""
    games = {f: f"{f}-{size}" for f, setup in plan["games"].items() for size in setup["locked"]}
    lines = [
        [
            test,
            QUESTIONS[test].words,
            WAYS[timing],
            *(by_family[f].answer if f in by_family else TOO_FEW for f in games),
        ]
        for test, by_timing in found.items()
        for timing, by_family in by_timing.items()
    ]
    return table(["#", "Question", "Thinking", *map(game_words, games.values())], lines)


def closer(rows: Sequence[Row]) -> tuple[int, int]:
    """For how many numbers copying the biggest open deck beats the rule, and out of how many."""
    biggest = max(rows[0].copies)
    pairs = [(row.rule, row.copies[biggest], row.real) for row in rows]
    real = [(_off(a, c), _off(b, c)) for a, b, c in pairs if a and b and c]
    return sum(copy < rule for rule, copy in real), len(real)


def copies_right(rows: Sequence[Row]) -> int:
    """How many numbers would be right if the biggest open deck had simply been copied."""
    biggest = max(rows[0].copies)
    return sum(
        is_close(row.copies[biggest], row.real, SAFE_CLOSE if row.name == SAFE else CLOSE)
        for row in rows
    )


def copies_words(right: int, total: int, deck: int) -> str:
    return (
        f"**Simply copying {deck} ranks would get {right} of the {total} numbers right**, by the "
        f"same factors of {CLOSE} and {SAFE_CLOSE}. The rule gets all {total}. So most of these "
        "numbers are easy to guess from a neighbouring deck."
    )


def inside(rows: Sequence[Row]) -> tuple[int, int]:
    """How many predictions lie inside the 95% interval of the truth, and out of how many."""
    pairs = [(row.rule, row.low, row.high) for row in rows]
    there = [low <= rule <= high for rule, low, high in pairs if rule and low and high]
    return sum(there), len(there)


def inside_words(rows: Sequence[Row]) -> str:
    good, total = inside(rows)
    return (
        f"Right does not mean exact: {total - good} of {total} predictions lie outside the 95% "
        "interval of the truth."
    )


def surely_right(rows: Sequence[Row]) -> list[bool]:
    """For each number: is it right, and is its whole 95% interval within the factor too?"""
    return [
        row.right
        and all(
            is_close(row.rule, end, SAFE_CLOSE if row.name == SAFE else CLOSE)
            for end in (row.low, row.high)
        )
        for row in rows
    ]


def stricter_words(rows: Sequence[Row]) -> str:
    """What the answers would be if the whole interval had to be within the factor."""
    sure = surely_right(rows)
    lost = {
        f"test {'9' if row.name == SAFE else '6'} would be a no for thinking {WAYS[row.timing]}"
        for row, fine in zip(rows, sure, strict=True)
        if not fine
    }
    end = " and ".join(sorted(lost)) or "no answer would change"
    return (
        "**A stricter reading.** The plan does not say whether the middle value or the whole 95% "
        "interval must be within the factor. The frozen code takes the middle value. With the "
        f"whole interval, {sum(sure)} of {len(rows)} numbers would be right, and {end}."
    )


def report(
    verdicts: Verdicts,
    rows: Sequence[Row],
    lucks: Sequence[Luck],
    others: Sequence[Guessed],
    again: Repeated,
    evidence: Verdicts,
    plan: Mapping,
) -> list[str]:
    check_agreement(rows, verdicts)
    wins, total = closer(rows)
    parts = [
        "# The locked games: was the prediction right?",
        f"Made by `scripts/locked_games.py`. [{PREDICTION}](../{PREDICTION}) was on GitHub before "
        "anyone trained or thought on these games. Full training passes, 20 random starts, 95% "
        "intervals in brackets. In brackets after an answer: how many of its numbers were right.",
        verdict_table(rows, verdicts),
        new_starts_note(),
        f"## {game_words(MAIN_GAME)}: every predicted number",
        f'"Right" is what the plan asks for. For test 6, the first three numbers: within a factor '
        f"of {CLOSE}, and the prediction from small decks must beat copying the "
        f"{LONG_JUMP_FROM[1]}-rank value, or be within {CLOSE} if copying is too. For test 9, the "
        f"worth of resolving: within a factor of {SAFE_CLOSE}. {SHAKY.strip()} means that the "
        "ratio crosses 1 more than once, so the interval is too narrow.",
        truth_table(rows),
        inside_words(rows),
        stricter_words(rows),
        "**How much of this was luck?** The truth is also measured, with 20 random starts. So I "
        f"drew the starts again {DRAWS:,} times, with repeats, and asked the same frozen code. "
        f"{luck_words(lucks)} This check was not in the plan.",
        "**The other set of predictions, and simple copies.** From 16 to 20 ranks is a small step, "
        f"so the value of 16 ranks is a fair rival. Copying {max(rows[0].copies)} ranks is closer "
        f"than the rule for {wins} of {total} numbers.",
        copies_table(rows),
        copies_words(copies_right(rows), len(rows), max(rows[0].copies)),
        "## The other two locked games",
        "Guesses, reported and not scored. For Goofspiel they simply copy the 4-card values.",
    ]
    for game in dict.fromkeys(row.game for row in others):
        close = [is_close(row.guess, row.real, CLOSE) for row in others if row.game == game]
        count = f"{sum(close)} of {len(close)} guesses are within a factor of {CLOSE}"
        words = f"**{game_words(game)}.** {count}, or right that the number does not exist."
        parts += [words, guesses_table(others, game)]
    parts += [
        "## The other tests, repeated on the locked games",
        "Reported, not scored: these games were not part of those tests. Questions 2 and 4 are "
        "about trends, so there the locked size joins the scored ones.",
        repeated_table(plan, again),
        "## The numbers behind them",
    ]
    for test, by_timing in evidence.items():
        parts += [f"**{test}. {QUESTIONS[test].words}**", evidence_table(by_timing)]
    return parts


def main() -> None:
    plan = json.loads((ROOT / "plan.json").read_text())
    prediction = read_prediction((ROOT / PREDICTION).read_text())

    def load(family: str, size: int, kind: str, timing: str) -> Group:
        return load_group(ROOT / RUNS, Run(f"{family}-{size}", "full", kind), timing)

    verdicts = frozen_verdicts(load, prediction)
    rows, others = main_test(load, plan, prediction), other_games(load, plan, prediction)
    again, evidence = repeated(plan, source_of(load)), behind(plan, source_of(load))
    lucks = redrawn(load, prediction)
    content = {
        "tests": {t: {way: v._asdict() for way, v in by.items()} for t, by in verdicts.items()},
        "numbers": [row._asdict() for row in rows],
        "copies_right": copies_right(rows),
        "luck": [luck._asdict() for luck in lucks],
        "guesses": [row._asdict() for row in others],
        "repeated": {
            t: {way: {f: v.answer for f, v in by.items()} for way, by in ways.items()}
            for t, ways in again.items()
        },
        "evidence": {t: {way: v.evidence for way, v in by.items()} for t, by in evidence.items()},
    }
    parts = report(verdicts, rows, lucks, others, again, evidence, plan)
    print(save("locked_games", content, parts))


if __name__ == "__main__":
    main()
