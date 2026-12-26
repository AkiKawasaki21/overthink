"""Checks of the note that stands next to the yes for question 6, thinking once."""

import copy
import json

import pytest

from overthink.locks import ROOT
from scripts.notes import new_starts_note

CONTENT = json.loads((ROOT / "results/more_starts.json").read_text())


def test_the_note_says_what_the_new_starts_show():
    note = new_starts_note(CONTENT)
    for words in ("109 (94.7 to 126) passes", "not 117", "below 107", "61.4%", "coin toss"):
        assert words in note


@pytest.mark.parametrize("name", ["answers", "summary", "locked_games"])
def test_the_note_is_in_every_report_that_shows_the_answer(name):
    assert new_starts_note() in (ROOT / f"results/{name}.md").read_text()


def test_the_note_refuses_words_that_no_longer_fit():
    changed = copy.deepcopy(CONTENT)
    changed["question_6_once"][1]["answer"] = "no"
    with pytest.raises(ValueError, match="other words"):
        new_starts_note(changed)
