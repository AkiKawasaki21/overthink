"""Checks of the report on 200 new random starts."""

import pytest

from overthink.answers import read_prediction
from overthink.intervals import Interval
from overthink.locks import ROOT
from overthink.measures import stopping_level
from overthink.runs import RUNS, Run, load_curves
from overthink.tables import Group
from scripts import more_starts_report as again


@pytest.fixture(scope="module")
def evidence():
    return again.frozen_evidence(read_prediction((ROOT / "PREDICTION.md").read_text()))


@pytest.fixture(scope="module")
def rule(evidence):
    return again.rule_for(evidence)


def test_cutting_a_curve_to_one_budget_keeps_its_stopping_point():
    whole = load_curves(ROOT / RUNS, Run("leduc-8", "full", "simple"), "once")
    read = stopping_level(again.BUDGET)
    assert read(again.planned(8).typical) == pytest.approx(read(Group(whole).typical), rel=1e-12)
    assert len(again.planned(8).seeds) == 20


def test_the_rule_repeats_the_scored_answer(rule, evidence):
    assert rule(evidence["truth"][again.STOP]) == "yes"
    assert rule(104.0) == rule(102.0) == "no"  # what the second reviewer found


def test_the_rule_says_yes_in_one_range(rule):
    low, high = again.yes_range(rule)
    assert low == pytest.approx(134.2 / 1.25, abs=0.1)  # the curve from small decks is close
    assert high == pytest.approx(124.0 * 1.25, abs=0.1)  # the curve from all decks is close


def test_a_range_that_the_grid_does_not_cover_is_refused():
    with pytest.raises(ValueError, match="one range"):
        again.yes_range(lambda value: "yes")
    with pytest.raises(ValueError, match="one range"):
        again.yes_range(lambda value: "yes" if value < 60 or 80 < value < 100 else "no")


def test_a_clear_result_is_not_called_a_coin_toss():
    limits = (107.4, 155.0)
    assert "just above" in again.coin_toss_words(Interval(109.0, 95.0, 126.0), limits, 0.55)
    with pytest.raises(ValueError, match="other words"):
        again.coin_toss_words(Interval(130.0, 120.0, 140.0), limits, 0.99)


def test_drawing_all_starts_once_gives_their_own_answer(rule):
    group = again.planned(20)
    found = again.share_of_yes(group, rule, len(group.seeds), repeats=False)
    assert found == 1.0  # the plan's 20 starts said yes


def test_the_table_shows_every_way_to_measure(evidence):
    truths = [again.Truth("The plan's 20 starts", Interval(116.7, 88.0, 154.8), "yes")]
    text = again.truth_table(truths, evidence)
    for words in ("117 (88.0 to 155)", "124", "134", "86.7", "1.35 (too low)", "**yes**"):
        assert words in text
