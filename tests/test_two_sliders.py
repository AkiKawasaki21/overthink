"""Checks of the data behind the two sliders of the demo page."""

import json
from copy import deepcopy

import pytest

from overthink.intervals import Interval
from overthink.runs import RUNS, Run
from overthink.tables import RESULTS, load_group
from scripts import two_sliders
from scripts.two_sliders import CLOSE, PLAYER, THINKER


@pytest.fixture(scope="module")
def found():
    return two_sliders.collect(json.loads((RESULTS / "one_hand.json").read_text()))


@pytest.mark.parametrize(
    ("low", "high", "who"),
    [(0.5, 0.9, THINKER), (1.1, 1.3, PLAYER), (0.9, 1.1, CLOSE), (0.9, 1.0, CLOSE)],
)
def test_a_bot_wins_only_if_the_whole_interval_agrees(low, high, who):
    assert two_sliders.winner(Interval((low + high) / 2, low, high)) == who


def test_every_position_of_both_sliders_has_a_result(found):
    assert len(found["training"]) == 20 and len(found["steps"]) == 11
    for kind in found["kinds"].values():
        for name in ("loss", "ratio", "winner"):
            assert [len(row) for row in kind[name]] == [11] * 20


def test_the_ratios_are_the_two_losses_divided(found):
    for kind in found["kinds"].values():
        for plain, losses, ratios in zip(
            found["trained"], kind["loss"], kind["ratio"], strict=True
        ):
            for loss, ratio in zip(losses, ratios, strict=True):
                assert ratio["centre"] == pytest.approx(loss / plain, rel=1e-9)


def test_the_sliders_begin_where_long_thinking_hurts_and_short_thinking_helps(found):
    row = found["training"].index(found["begin"]["training"])
    winners = dict(zip(found["steps"], found["kinds"]["simple"]["winner"][row], strict=True))
    assert winners[1024] == PLAYER and winners[16] == THINKER
    assert found["kinds"]["resolving"]["winner"][row][-1] == THINKER


def test_the_report_refuses_another_beginning(found):
    assert "The sliders begin at 8 passes" in "".join(two_sliders.report(found))
    changed = deepcopy(found)
    changed["begin"]["training"] = 1
    with pytest.raises(ValueError, match="no longer begin"):
        two_sliders.report(changed)


def test_the_saved_file_is_up_to_date(found):
    saved = json.loads((RESULTS / "two_sliders.json").read_text())
    assert saved == json.loads(json.dumps(found))


def test_a_missing_result_stops_the_page_instead_of_moving_the_others(monkeypatch):
    group = load_group(two_sliders.ROOT / RUNS, Run("leduc-6", "full", "simple"), "every_move")
    real = two_sliders.measure
    calls = iter(range(10_000))
    monkeypatch.setattr(
        two_sliders, "measure", lambda *some: None if next(calls) == 1 else real(*some)
    )
    with pytest.raises(ValueError, match="missing after 1 passes"):
        two_sliders.one_kind(group, (1, 16))
