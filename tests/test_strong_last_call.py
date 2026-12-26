"""Checks of the look at strong bots that keep some trained answers."""

import json

import pytest

from overthink.last_call import LAST_CALL
from overthink.measures import STRONG_SHARE, bot_at
from overthink.patterns import MANY_STEPS
from scripts import strong_last_call as strong
from scripts.figures import load


@pytest.fixture(scope="module")
def starts():
    return [strong.run_start(3, seed) for seed in (1, 2)]


def test_a_bot_that_keeps_nothing_is_the_one_of_the_main_runs(starts):
    for start, saved in zip(starts, load("leduc-3", "simple", "every_move").seeds, strict=False):
        levels = [saved.levels.index(level) for level in strong.LEVELS]
        steps = saved.budgets.index(MANY_STEPS)
        assert start["trained"] == pytest.approx([saved.trained[i] for i in levels], rel=1e-8)
        assert start["nowhere"] == pytest.approx([saved.thinking[i][steps] for i in levels])


def test_a_bot_that_keeps_every_answer_would_be_the_trained_one(monkeypatch):
    monkeypatch.setattr(strong, "PLACES", {"everywhere": tuple(range(6))})
    found = strong.run_start(3, 1, (96, 128))
    assert found["everywhere"] == pytest.approx(found["trained"], rel=1e-9)


def test_every_strong_bot_lies_between_two_levels():
    for ranks in (3, 20):
        for seed in load(f"leduc-{ranks}", "simple", "every_move").seeds:
            assert strong.LEVELS[0] < bot_at(seed, STRONG_SHARE).training < strong.LEVELS[-1]


def test_the_report_names_every_place_and_can_be_saved(starts):
    content, parts = strong.report({3: starts})
    text = "\n".join(parts)
    assert all(f"Keeps: {where}" in text for where in strong.PLACES)
    assert content["ratios"]["leduc-3"][LAST_CALL]["centre"] > 1
    assert (
        json.loads(json.dumps(content, allow_nan=False))["runs"]["3"][0].keys() == starts[0].keys()
    )


def test_an_empty_report_never_replaces_saved_runs(monkeypatch):
    monkeypatch.setattr(strong, "read_saved", dict)
    monkeypatch.setattr(strong.sys, "argv", ["x", "report"])
    with pytest.raises(ValueError, match="no saved runs"):
        strong.main()
