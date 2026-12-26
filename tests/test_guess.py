"""Checks of the text that GUESSES.md gets."""

import json

from overthink import guesses
from overthink.locks import ROOT
from scripts import guess

PREDICTION = (ROOT / "PREDICTION.md").read_text()
KNOWN = json.loads((ROOT / "results/patterns.json").read_text())


def test_the_text_holds_the_numbers_and_says_what_counts_as_right():
    text = guess.report(PREDICTION, KNOWN)
    assert guesses.read(text) == guesses.numbers_from(PREDICTION)
    for words in ("40 numbers", "70 rates", "5 decks", "118 of 126", "9 of 9", "0.533 to 1.20"):
        assert words in text
    assert "off by a factor of 1.91, as PREDICTION.md says" in text


def test_the_pushed_guesses_are_what_the_script_writes():
    assert (ROOT / guesses.GUESSES).read_text() == guess.report(PREDICTION, KNOWN)


def test_the_names_are_those_of_the_prediction():
    from scripts.predict import NAMES

    assert guesses.NAMES == NAMES
