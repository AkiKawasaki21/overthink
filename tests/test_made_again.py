"""Checks of the script that works results out again: it must notice every change."""

import json
import shutil

import pytest

from overthink.tables import RESULTS
from scripts import made_again


@pytest.mark.parametrize(
    ("one", "other", "equal"),
    [
        ({"a": [1.0, "x", None]}, {"a": [1.0 + 1e-11, "x", None]}, True),
        ({"a": 1.0}, {"a": 1.0001}, False),
        ({"a": 1.0}, {"a": 1.0, "b": 2}, False),
        ([1.0], [1.0, 1.0], False),
        ({"a": True}, {"a": False}, False),
        ({"a": True}, {"a": 1}, False),
        ({"a": None}, {"a": 0.0}, False),
        ({"a": "yes"}, {"a": "no"}, False),
        ({"a": 0.0}, {"a": 1e-9}, False),
    ],
)
def test_only_the_last_digits_may_differ(one, other, equal):
    assert made_again.same(one, other) is equal


@pytest.fixture
def copied(tmp_path, monkeypatch):
    """The saved patterns report in a folder of its own, where it can be changed."""
    for ending in ("json", "md"):
        shutil.copy(RESULTS / f"patterns.{ending}", tmp_path)
    monkeypatch.setattr(made_again, "RESULTS", tmp_path)
    monkeypatch.setattr(made_again.sys, "argv", ["x"])
    return tmp_path


def test_a_report_that_nobody_touched_comes_out_the_same(copied):
    assert made_again.differences(("patterns", ())) == []


def test_one_changed_number_is_noticed(copied):
    path = copied / "patterns.json"
    content = json.loads(path.read_text())
    content["worth_every_move"]["leduc-20"]["16"]["centre"] *= 1.001
    path.write_text(json.dumps(content))
    assert made_again.differences(("patterns", ())) == ["patterns.json"]


def test_one_changed_word_is_noticed(copied):
    path = copied / "patterns.md"
    path.write_text(path.read_text().replace("Made by", "Made for", 1))
    assert made_again.differences(("patterns", ())) == ["patterns.md"]


def test_the_two_sets_of_runs_share_their_bots(monkeypatch):
    calls = made_again.saved_calls()
    monkeypatch.setattr(made_again, "saved_calls", lambda: {5: calls[5]})
    assert made_again.runs_that_disagree() == []
    calls[5][3].thinking["nowhere"][2][0] *= 1.001
    assert made_again.runs_that_disagree() == ["leduc-5"]


def test_losses_that_differ_are_noticed():
    assert not made_again.differ([0.1, 0.2], [0.1, 0.2 + 1e-12])
    assert made_again.differ([0.1, 0.2], [0.1, 0.2001])
    with pytest.raises(ValueError, match="shorter|longer"):
        made_again.differ([0.1], [0.1, 0.2])


def test_every_new_deck_is_repeated_in_both_sets():
    tasks = made_again.repeats()
    assert len(tasks) == 10 and len({seed for _, _, seed in tasks}) == 10
