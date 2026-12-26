"""Checks of the look at the last fold or call for bots of every strength."""

import json

import pytest

from overthink.last_call import LAST_CALL, LEVELS
from overthink.measures import bot_at
from overthink.patterns import MANY_STEPS
from scripts import last_call_strengths as look
from scripts.figures import load
from scripts.strengths import SHARES

SHORT = (24, 32)


@pytest.fixture(scope="module")
def starts():
    """Two random starts of the smallest deck, with two levels only."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(look, "MORE_LEVELS", SHORT)
        return [look.run_start(3, seed) for seed in (1, 2)]


def test_a_bot_that_thinks_everywhere_is_the_bot_of_the_main_runs(starts):
    for start, saved in zip(starts, load("leduc-3", "simple", "every_move").seeds, strict=False):
        levels = [saved.levels.index(level) for level in SHORT]
        steps = saved.budgets.index(MANY_STEPS)
        assert start["trained"] == pytest.approx([saved.trained[i] for i in levels], rel=1e-8)
        assert start[look.EVERYWHERE] == pytest.approx([saved.thinking[i][steps] for i in levels])
        assert start[LAST_CALL] != start[look.EVERYWHERE]


def test_the_two_sets_of_runs_become_one(starts, monkeypatch):
    monkeypatch.setattr(look, "MORE_LEVELS", SHORT)
    few = look.few_passes()[3][:2]
    group = look.joined(3, few, starts, LAST_CALL)
    one = group.seeds[0]
    assert one.levels == (*LEVELS, *SHORT) == tuple(sorted(one.levels))
    assert one.trained == (*few[0].trained, *starts[0]["trained"])
    assert one.thinking[-1] == (starts[0][LAST_CALL][-1],)


def test_every_strength_lies_between_two_levels():
    levels = (*LEVELS, *look.MORE_LEVELS)
    for ranks in (3, 4, 20):
        for seed in load(f"leduc-{ranks}", "simple", "every_move").seeds:
            for share in SHARES:
                assert levels[0] < bot_at(seed, share).training < levels[-1]


def test_a_missing_strength_stops_the_count():
    with pytest.raises(ValueError, match="no bot at 1%"):
        look.helped({3: {0.01: {LAST_CALL: None}}}, 0.01, LAST_CALL)


def test_the_saved_report_counts_every_deck_and_strength():
    content = json.loads((look.RESULTS / f"{look.NAME}.json").read_text())
    assert content["counts"].keys() == {str(share) for share in SHARES}
    weak = content["counts"]["0.25"]
    assert weak == {look.EVERYWHERE: 0, LAST_CALL: 14}  # what results/last_call.md says
