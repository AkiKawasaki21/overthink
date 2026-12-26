"""Checks of the look at why safe thinking has to keep up with training."""

import json

import pytest

from overthink.measures import Curves
from overthink.patterns import RATE_STEPS
from overthink.tables import Group
from scripts import speeds
from scripts.figures import load

LEVELS = (1, 4, 16, 32, 64, 128, 256, 512, 1024)


def made_up(p, q, left, a=1.0, c=0.2):
    """A game that follows the formula in the script exactly."""

    def after(level, steps):
        return left * a * level**-p + c * steps**-q

    return Curves(
        levels=LEVELS,
        budgets=RATE_STEPS,
        random_play_loss=a,
        trained=tuple(a * level**-p for level in LEVELS),
        thinking=tuple(tuple(after(level, steps) for steps in RATE_STEPS) for level in LEVELS),
        positions_per_level=1.0,
        positions_per_hand=tuple((1.0,) * len(RATE_STEPS) for _ in LEVELS),
    )


def test_a_slope_is_the_power():
    assert speeds.slope([16, 64, 256], [3 * n**-1.5 for n in (16, 64, 256)]) == pytest.approx(-1.5)


def test_equal_speeds_and_a_fixed_share_make_it_grow_in_proportion():
    curves = made_up(p=1, q=1, left=0.5)
    assert speeds.of_training(curves) == pytest.approx(1)
    assert speeds.of_stopping(curves) == pytest.approx(1, abs=0.05)


def test_slower_thinking_makes_it_grow_more_slowly():
    assert speeds.of_stopping(made_up(p=1.5, q=1, left=0.5)) == pytest.approx(2 / 3, abs=0.05)


def test_growth_needs_enough_stopping_points():
    assert speeds.of_stopping(made_up(p=1, q=1, left=0.0, c=1e-9)) is None  # it always helps


def test_a_game_without_a_speed_stops_the_report():
    group = Group([made_up(p=1, q=1, left=0.0, c=1e-9)] * 3)
    with pytest.raises(ValueError, match="no speed"):
        speeds.speeds_of(lambda *_: group, "made up", "once")


@pytest.fixture(scope="module")
def found():
    names = ["leduc-6", "liars_dice-3", "goofspiel-5"]
    return {
        game: {timing: speeds.speeds_of(load, game, timing) for timing in ("once", "every_move")}
        for game in names
    }


def test_the_share_left_is_measured_for_better_bots_too():
    curves = made_up(p=1, q=1, left=0.5, c=1e-9)
    assert [speeds.left_at(share)(curves) for share in (0.25, 0.05, 0.01)] == pytest.approx(
        [0.5] * 3
    )


def test_perfect_thinking_takes_a_fixed_share_in_poker_and_nothing_in_goofspiel(found):
    for one in found["leduc-6"].values():
        shares = [share.centre for share in one.shares]
        assert len(shares) == 3 and max(shares) < 1.15 * min(shares) < 0.9
    assert max(share.centre for share in found["goofspiel-5"]["once"].shares) > 1


def test_poker_grows_nearly_in_proportion_and_goofspiel_does_not(found):
    assert all(0.9 < one.growth.centre < 1.1 for one in found["leduc-6"].values())
    assert all(one.growth.centre < 0.7 for one in found["goofspiel-5"].values())
    assert found["goofspiel-5"]["once"].left.centre > 0.95 > found["leduc-6"]["once"].left.centre


def test_the_report_names_each_family(found):
    words = "\n".join(speeds.report(found))
    assert "**Leduc has both, nearly:**" in words and "**Liar's Dice:**" in words
    assert json.loads(json.dumps(speeds.content_of(found), allow_nan=False)).keys() == found.keys()


def test_decks_are_listed_by_size():
    names = ["leduc-20", "liars_dice-3", "leduc-14", "leduc-3"]
    assert speeds.in_order(names) == ["leduc-3", "leduc-14", "leduc-20", "liars_dice-3"]
