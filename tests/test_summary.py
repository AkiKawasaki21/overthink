"""Checks of the answers report and the half-page summary, on made-up results."""

import pytest

from overthink.answers import LOCKED_QUESTIONS, RULE_NUMBERS, SIZES_FOR_A_TREND, Verdict
from overthink.measures import Curves
from overthink.tables import every_game
from scripts import answers, summary
from scripts.predict import SAFE
from tests.made_up import PLAN, RANDOM_PLAY

LEVELS = tuple(4**k for k in range(8))
BUDGETS = (1024, 4096)


def curves(gain: float, seed: int, size: int) -> Curves:
    """A training curve that follows a clean power law. Thinking multiplies the loss by `gain`."""
    trained = tuple(RANDOM_PLAY * (1 + 0.01 * seed) / (1 + level) for level in LEVELS)
    return Curves(
        levels=LEVELS,
        budgets=BUDGETS,
        trained=trained,
        thinking=tuple(tuple(gain * loss for _ in BUDGETS) for loss in trained),
        positions_per_hand=tuple(tuple(float(b) for b in BUDGETS) for _ in LEVELS),
        positions_per_level=100.0 * size**3,
        random_play_loss=RANDOM_PLAY,
    )


def source(family, size, thinking, timing):
    """Thinking helps everywhere, but in Goofspiel it only makes things worse."""
    gain = 1.5 if family == "goofspiel" else 0.5
    return [curves(gain, seed, size) for seed in range(4)]


def test_each_game_is_judged_alone_and_trends_by_family():
    alone = answers.parts_of(PLAN, "1")
    assert len(alone) == sum(len(setup["scored"]) for setup in PLAN["games"].values())
    assert alone["Goofspiel, 4 cards"]["games"]["goofspiel"]["scored"] == [4]
    for key in answers.TRENDS:
        families = answers.parts_of(PLAN, key)
        assert set(families) == {"Leduc", "Liar's Dice"}
        assert all(
            len(setup["scored"]) >= SIZES_FOR_A_TREND
            for part in families.values()
            for setup in part["games"].values()
        )


def test_the_split_names_the_games_that_do_not_say_yes():
    alone = answers.game_by_game(PLAN, source)
    assert alone["1"]["once"]["Leduc, 4 ranks"] == "yes"
    assert alone["1"]["once"]["Goofspiel, 4 cards"] == "no"
    row = next(line for line in answers.split_table(alone).splitlines() if line.startswith("| 1 "))
    assert "6 of 7" in row and "Goofspiel, 4 cards (no)" in row and "Leduc" not in row


def test_a_range_says_when_thinking_never_pays():
    assert summary.span([2.0, 1.0]) == "1.00 to 2.00"
    assert summary.span([None, 2.0, 1.0]) == "never to 2.00"
    assert summary.span([None]) == "never"


def test_the_answers_report_covers_the_locked_questions():
    found = {key: {"once": Verdict("no", {"truth": 1.5})} for key in answers.WORDS}
    text = "\n".join(answers.report(found, answers.game_by_game(PLAN, source)))
    assert list(answers.WORDS) == [str(number) for number in range(1, 10)] == list(answers.MARKS)
    for words in LOCKED_QUESTIONS.values():
        assert words in text
    assert text.count("(locked_games.md)") == len(LOCKED_QUESTIONS)


def small_reports(stored: float) -> tuple[dict, dict, dict, dict]:
    judged = answers.game_by_game(PLAN, source)
    found = {
        "answers": {
            key: {timing: {"answer": "no"} for timing in by_timing}
            for key, by_timing in judged.items()
        },
        "game_by_game": judged,
    }
    found["answers"] |= {
        key: {timing: {"answer": "no"} for timing in answers.WAYS} for key in LOCKED_QUESTIONS
    }
    number = {"real": 1.0, "low": 0.9, "high": 1.1, "shown": "1.00"}
    number |= {"rule": 1.0, "small": 1.0, "copies": {"8": 1.0, "16": 1.0}}
    locked = {
        "copies_right": 2,
        "numbers": [
            {**number, "name": name, "timing": timing, "right": name == "worth"}
            for name in (*RULE_NUMBERS, SAFE)
            for timing in answers.WAYS
        ],
        "luck": [
            {"test": test, "timing": timing, "yes": 0.701, "weakest": None}
            for timing in answers.WAYS
            for test in LOCKED_QUESTIONS
        ],
    }
    row = {"weak_worth": [1.5, 1.4, 1.6], "break_even_hands": None, "strong_ratio": [0.9, 0.8, 1]}
    row |= {"strong_worth": [1.2, 1.1, 1.3]}
    games = dict.fromkeys(every_game(PLAN), row)
    games["leduc-3"] = {**row, "strong_worth": None}
    games["goofspiel-5"] = {**row, "strong_ratio": [2.0, 1.8, 2.2], "strong_worth": [1.1, 0.9, 1.3]}
    kinds = {"once": {"simple": games}, "every_move": {}}
    side = {"stored": {"once": {"leduc-3": {"simple": {"stored": [stored, 0.1, 0.9]}}}}}
    return found, kinds, side, locked


def test_the_summary_counts_the_games_and_shows_the_ranges():
    text = "\n".join(summary.report(*small_reports(stored=0.4), PLAN))
    assert "**no** (6 of 7)" in text
    six = next(line for line in text.splitlines() if line.startswith("| 6 "))
    assert six.count("**no** (1 of 3)") == 2  # of the three numbers, one was right
    assert "†" not in text  # a no needs no luck
    assert "highest of all 11 games" in text  # the locked ones too, and one of them is worse
    assert "| Simple | once | 1.50 to 1.50 | never | 0.900 to 2.00 | 9 of 11 |" in text
    assert "costs at most 0.400 of what the plans cost" in text


def test_a_yes_that_needed_luck_is_marked():
    found, kinds, side, locked = small_reports(stored=0.4)
    found["answers"]["6"] = {timing: {"answer": "yes"} for timing in answers.WAYS}
    luck = [{**row, "yes": 0.701 if row["timing"] == "once" else 0.99} for row in locked["luck"]]
    numbers = [{**row, "right": True, "low": 0.7} for row in locked["numbers"]]
    locked = {"numbers": numbers, "luck": luck, "copies_right": 2}
    text = "\n".join(summary.report(found, kinds, side, locked, PLAN))
    six = next(line for line in text.splitlines() if line.startswith("| 6 "))
    assert "| **yes** (3 of 3) † | **yes** (3 of 3) |" in six
    assert "† Question 6, thinking once: this yes needed some luck" in text
    assert "yes in 70.1% of the draws" in text and "it would be a no" in text


def test_the_summary_refuses_a_sentence_that_is_no_longer_true():
    with pytest.raises(ValueError, match="no longer true"):
        summary.report(*small_reports(stored=1.2), PLAN)
