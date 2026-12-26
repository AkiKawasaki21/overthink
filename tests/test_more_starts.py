"""Checks of the runs with many more random starts."""

import json

import pytest

from overthink import more_starts
from overthink.locks import ROOT
from overthink.measures import average, stopping_level
from overthink.runs import RUNS, Run, load_curves

LEVELS = [1, 2, 4, 8, 16, 32, 64]


@pytest.fixture(scope="module")
def starts():
    return [more_starts.run_start(3, seed, LEVELS) for seed in (1, 2)]


def test_a_start_gives_the_very_numbers_of_the_planned_runs(starts):
    saved = load_curves(ROOT / RUNS, Run("leduc-3", "full", "simple"), "once")
    column = saved[0].budgets.index(more_starts.BUDGET)
    for start, curves in zip(starts, saved[:2], strict=True):
        places = [curves.levels.index(level) for level in LEVELS]
        assert start.trained == pytest.approx([curves.trained[i] for i in places], rel=1e-9)
        after = [curves.thinking[i][column] for i in places]
        assert start.thinking == pytest.approx(after, rel=1e-9)


def test_no_new_start_was_used_before():
    planned = json.loads((ROOT / "plan.json").read_text())["training"]["full"]["seeds"]
    assert len(more_starts.SEEDS) == 200 and min(more_starts.SEEDS) > planned


def test_a_saved_deck_can_be_measured(starts, tmp_path):
    path = more_starts.save_deck(tmp_path, 3, starts, LEVELS)
    assert path.name == "leduc-3.json"
    curves = more_starts.load_deck(tmp_path, 3)
    assert [c.trained for c in curves] == [
        pytest.approx(tuple(start.trained), rel=1e-9) for start in starts
    ]
    found = stopping_level(more_starts.BUDGET)(average(curves))
    assert found is not None and 8 < found < 64


def test_a_deck_with_a_repeated_start_is_refused(starts, tmp_path):
    with pytest.raises(ValueError, match="twice"):
        more_starts.save_deck(tmp_path, 3, [starts[0], starts[0]], LEVELS)
    copied = starts[0]._replace(seed=9)
    with pytest.raises(ValueError, match="same curve"):
        more_starts.save_deck(tmp_path, 3, [starts[0], copied], LEVELS)
