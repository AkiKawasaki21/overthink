"""Checks of the rules that count the right guesses, on a deck whose numbers are known."""

import json

import pytest

from overthink import guesses, judge
from overthink.judge import Count
from overthink.locks import ROOT
from overthink.patterns import rate_of
from overthink.runs import RUNS
from overthink.tables import Group
from scripts import locked_games, score_guesses
from tests.test_patterns import curves

PREDICTION = (ROOT / "PREDICTION.md").read_text()
GAME, RIVALS = "leduc-20", {20: 16}


@pytest.fixture(scope="module")
def load():
    return score_guesses.loader(ROOT / RUNS)


@pytest.fixture(scope="module")
def found(load):
    """Guess (a), as if 20 ranks were the only new deck, with the plan's 20 starts everywhere."""
    curves = guesses.curves_in(PREDICTION)
    by_timing = {
        way: {name: curves[name, way](20) for name in guesses.NAMES} for way in guesses.TIMINGS
    }

    def many(game):
        return load(game, "simple", "once")

    return judge.first_guess({"a": {GAME: by_timing}}, load, many, load, RIVALS)


def test_the_known_answers_for_20_ranks_come_out(found):
    known = json.loads((ROOT / "results/locked_games.json").read_text())["numbers"]
    real = {(row["name"], row["timing"]): row["real"] for row in known}
    assert len(found) == len(real) == 8
    for one in found:
        assert one.real == pytest.approx(real[one.name, one.timing], rel=1e-9)
    assert judge.count(found) == Count(8, 8)  # the plan called all eight right


def test_whole_intervals_and_copies_are_judged_too(found):
    unsure = {(one.name, one.timing) for one in found if not one.wholly}
    assert unsure == {("stopping_point", "once"), ("break_even_hands", "once")}
    assert judge.count_wholly(found) == Count(6, 8)
    assert sum(one.copy_right for one in found) == 6  # copying 16 ranks gets 6 of the 8 right


def test_only_the_first_number_comes_from_the_many_starts(load):
    asked = []

    def many(game):
        asked.append(game)
        return load(game, "simple", "once")

    def other(game, kind, timing):
        assert (kind, timing) != ("simple", "once") or asked  # read right after `many`
        return load(game, kind, timing)

    groups = {
        (name, way): judge.group_for(other, many, GAME, name, way)
        for name in guesses.NAMES
        for way in guesses.TIMINGS
    }
    assert asked == [GAME]
    assert groups[guesses.SAFE, "once"] is load(GAME, "resolving", "once")
    assert groups["worth", "every_move"] is load(GAME, "simple", "every_move")


def test_rates_and_decks_are_counted(load):
    speeds, decks = judge.second_guess(load, [GAME]), judge.third_guess(load, [GAME])
    assert judge.count(speeds) == Count(14, 14)
    assert judge.count(decks) == judge.count_wholly(decks) == Count(1, 1)
    assert decks[0].best == 16


def test_a_middle_value_counts_even_if_one_start_alone_carries_it():
    """Two starts always gain. The third loses late, and only with it is there a stopping point."""
    helped = curves(lambda level, steps: 0.9 / level)
    turned = curves(lambda level, steps: (0.5 if level < 16 else 3.0) / level)
    rate = rate_of(Group([helped, helped, turned]), 16)
    assert rate.middle is not None and rate.interval is None
    assert rate.near and not rate.wholly_near


def test_a_number_is_right_within_the_plans_factors():
    assert judge.number_is_right("worth", 1.24, 1.0)
    assert not judge.number_is_right("worth", 1.26, 1.0)
    assert judge.number_is_right("safe_worth", 1.0, 1.09)
    assert not judge.number_is_right("safe_worth", 1.0, 1.11)


@pytest.mark.parametrize("truth", [None, 0.0])
def test_a_number_that_does_not_exist_counts_as_wrong(truth):
    assert not judge.number_is_right("break_even_hands", 1.0, truth)
    assert not judge.number_is_right("break_even_hands", 0.0, 1.0)


def test_a_guess_holds_if_nine_of_ten_parts_are_right():
    assert Count(36, 40).holds and not Count(35, 40).holds
    assert Count(63, 70).holds and not Count(62, 70).holds
    assert Count(5, 5).holds and not Count(4, 5).holds
    with pytest.raises(ValueError, match="nothing"):
        _ = Count(0, 0).holds


def test_the_numbers_are_read_as_in_the_plan():
    assert set(judge.READS) == set(locked_games.READS) == set(guesses.NAMES)
