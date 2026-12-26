"""Checks of the script that works results out again: it must notice every change."""

import json
import shutil

import pytest

from overthink.tables import RESULTS
from scripts import last_call_control as control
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
    assert made_again.runs_that_disagree() == ["last_call leduc-5"]


def test_losses_that_differ_are_noticed():
    assert not made_again.differ([0.1, 0.2], [0.1, 0.2 + 1e-12])
    assert made_again.differ([0.1, 0.2], [0.1, 0.2001])
    with pytest.raises(ValueError, match="shorter|longer"):
        made_again.differ([0.1], [0.1, 0.2])


def test_the_control_runs_are_the_bots_of_the_main_runs(monkeypatch):
    saved = control.read_saved()
    monkeypatch.setattr(control, "read_saved", lambda: {4: saved[4]})
    assert made_again.controls_that_disagree() == []
    saved[4]["strong"][7][control.ONCE][3] *= 1.001
    assert made_again.controls_that_disagree() == ["last_call_control leduc-4"]


def test_the_trained_last_answer_is_the_same_in_both_sets(monkeypatch):
    saved = control.read_saved()
    saved[4]["weak"][0][control.TRAINED_LAST][2] *= 1.001
    monkeypatch.setattr(control, "read_saved", lambda: {4: saved[4]})
    assert made_again.controls_that_disagree() == ["last_call_control leduc-4"]


def test_the_looks_at_single_bots_use_the_main_runs(monkeypatch):
    decks = {name: made_again.saved_looks(name)[:1] for name in made_again.LOOKS}
    monkeypatch.setattr(made_again, "saved_looks", decks.get)
    assert made_again.looks_that_disagree() == []
    decks["why_early"][0]["bots"]["strong"][3]["thinks"] *= 1.001
    assert made_again.looks_that_disagree() == ["why_early leduc-14"]


def test_a_start_that_comes_out_different_is_named(monkeypatch):
    task = ("bluffs or why_early", 3, 1)
    assert made_again.start_differs(task) is None
    decks = made_again.saved_looks("bluffs")
    decks[0]["bots"]["same"][0]["old_after_reraise"] *= 1.5  # a value that no other file holds
    monkeypatch.setattr(made_again, "saved_looks", lambda _: decks)
    assert made_again.start_differs(task) == "bluffs or why_early leduc-3"


def test_every_deck_is_repeated_and_every_new_one_in_all_four_sets():
    tasks = made_again.repeats()
    assert {which for which, _, _ in tasks} == set(made_again.AGAIN)
    assert {ranks for _, ranks, _ in tasks} == {*range(3, 7), 8, 10, *range(13, 21)}
    assert all(sum(ranks == new for _, ranks, _ in tasks) == 4 for new in made_again.NEW_DECKS)
    assert len(set(tasks)) == len(tasks) == 29


def test_a_missing_number_is_a_difference():
    assert made_again.differ([0.1], [None])
