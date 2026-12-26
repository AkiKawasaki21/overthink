"""Checks of how the counted guesses are shown."""

import json

import pytest

from overthink import guesses, judge
from overthink.intervals import Interval
from overthink.locks import ROOT
from overthink.runs import RUNS
from overthink.tables import show
from scripts import score_guesses
from tests.test_judge import GAME, PREDICTION, RIVALS


@pytest.fixture(scope="module")
def shown():
    """The whole report, as if 20 ranks were the only new deck."""
    load = score_guesses.loader(ROOT / RUNS)
    curves = guesses.curves_in(PREDICTION)
    by_timing = {
        way: {name: curves[name, way](20) for name in guesses.NAMES} for way in guesses.TIMINGS
    }
    found = judge.first_guess(
        {"a": {GAME: by_timing}}, load, lambda game: load(game, "simple", "once"), load, RIVALS
    )
    parts = found, judge.second_guess(load, [GAME]), judge.third_guess(load, [GAME])
    return (
        score_guesses.content_of(*parts, load),
        "\n\n".join(score_guesses.report(*parts, load)),
        found,
    )


def test_the_report_counts_every_guess(shown):
    content, text, _ = shown
    for words in ("8 of 8", "14 of 14", "1 of 1", "6 of 8"):
        assert words in text
    assert {letter: count["holds"] for letter, count in content["counts"].items()} == {
        "a": True,
        "b": True,
        "c": True,
    }
    json.dumps(content, allow_nan=False)


def test_the_worths_of_the_table_are_saved_too(shown):
    content, text, _ = shown
    saved = content["worth_every_move"][GAME]
    assert set(saved) >= {"16", "1024"}
    assert show(Interval(**saved["16"])) in text


def test_a_wrong_guess_is_shown_with_how_far_it_is_off(shown):
    one = shown[2][0]
    table = score_guesses.numbers_table([one._replace(guess=3 * one.real)])
    assert "off by 3.00 (too high)" in table and "0 of 1" in table


def test_a_number_that_does_not_exist_is_shown_as_that(shown):
    one = shown[2][0]._replace(real=None, interval=None)
    assert score_guesses.truth_words(one) == "**does not exist**"
