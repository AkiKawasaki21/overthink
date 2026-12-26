"""Checks of the comparisons around the last fold or call."""

import json

import pytest

from overthink.intervals import Interval
from overthink.measures import bot_at
from overthink.patterns import MANY_STEPS
from scripts import last_call_control as control
from scripts.figures import load

SHORT = {"weak": (4, 6, 8, 12), "strong": (256, 384, 512)}


@pytest.fixture(scope="module")
def starts():
    """Two random starts of the smallest deck, with a few levels only."""
    return {
        kind: [control.run_start(3, seed, levels) for seed in (1, 2)]
        for kind, levels in SHORT.items()
    }


@pytest.mark.parametrize("kind", SHORT)
@pytest.mark.parametrize(
    ("way", "timing"), [(control.NESTED, "every_move"), (control.ONCE, "once")]
)
def test_the_plain_ways_are_the_bots_of_the_main_runs(starts, kind, way, timing):
    for start, saved in zip(starts[kind], load("leduc-3", "simple", timing).seeds, strict=False):
        levels = [saved.levels.index(level) for level in SHORT[kind]]
        steps = saved.budgets.index(MANY_STEPS)
        assert start["trained"] == pytest.approx([saved.trained[i] for i in levels], rel=1e-8)
        assert start[way] == pytest.approx([saved.thinking[i][steps] for i in levels])


def test_every_bot_lies_between_two_levels():
    for kind, (share, levels) in control.KINDS.items():
        for ranks in (3, 20):
            for seed in load(f"leduc-{ranks}", "simple", "every_move").seeds:
                assert levels[0] < bot_at(seed, share).training < levels[-1], kind


def test_other_answers_at_the_last_call_change_the_loss(starts):
    for some in starts.values():
        for start in some:
            assert start[control.TRAINED_LAST] != start[control.NESTED]
            assert start[control.PLANNED_LAST] != start[control.NESTED]


def test_a_deck_without_a_value_stops_the_report():
    value = Interval(1.5, 1.2, 1.8)
    ratios = {3: {control.ONCE: value}, 4: {control.ONCE: None}}
    with pytest.raises(ValueError, match="a deck has no value"):
        control.span(ratios, control.ONCE)


def test_the_report_has_both_kinds_and_can_be_saved(starts, monkeypatch):
    kinds = {name: kind._replace(levels=SHORT[name]) for name, kind in control.KINDS.items()}
    monkeypatch.setattr(control, "KINDS", kinds)
    content, parts = control.report({3: starts})
    text = "\n".join(parts)
    assert "## Weak bots" in text and "## Strong bots" in text
    assert all(way in text for way in control.WAYS_TO_PLAY)
    saved = json.loads(json.dumps(content, allow_nan=False))
    assert saved["runs"]["3"]["weak"][0].keys() == starts["weak"][0].keys()
    assert saved["ratios"]["strong"]["leduc-3"][control.NESTED]["centre"] > 100


def test_an_empty_report_never_replaces_saved_runs(monkeypatch):
    monkeypatch.setattr(control, "read_saved", dict)
    monkeypatch.setattr(control.sys, "argv", ["x", "report"])
    with pytest.raises(ValueError, match="no saved runs"):
        control.main()
