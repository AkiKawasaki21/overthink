"""Checks of the look at why safe thinking has to keep up with training."""

import json

import pytest

from overthink.measures import Curves
from overthink.patterns import RATE_STEPS
from overthink.tables import Group
from scripts import speeds
from scripts.figures import load

LEVELS = (1, 4, 16, 32, 64, 128, 256, 512, 1024)


def made_up(p, q, left, a=1.0, c=0.2, growing=0.0):
    """A game that follows the formula in the script exactly, unless its share grows."""

    def after(level, steps):
        return left * level**growing * a * level**-p + c * steps**-q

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


@pytest.mark.parametrize(("p", "q", "left"), [(1.6, 1.7, 0.7), (1.5, 1.0, 0.5), (1.2, 2.0, 0.95)])
def test_the_fit_finds_the_numbers_of_the_formula(p, q, left):
    curves = made_up(p=p, q=q, left=left)
    found = speeds.fit(curves)
    assert found == pytest.approx((left, 0.2, q, 1.0), rel=1e-4)
    assert speeds.training_curve(curves) == pytest.approx((1.0, p))
    assert speeds.expected_growth(curves) == pytest.approx(q / p, rel=1e-4)


def test_the_power_is_that_of_the_solve_alone_and_not_of_the_whole_loss():
    """The mistake of the first version: the share that is left flattens the whole loss."""
    curves = made_up(p=1.6, q=1.7, left=0.7)
    whole = -speeds.slope(RATE_STEPS, curves.thinking[-1])
    assert whole < 1.6 < speeds.of_solving(curves)


def test_equal_speeds_and_a_fixed_share_make_it_grow_in_proportion():
    curves = made_up(p=1, q=1, left=0.5)
    assert speeds.of_training(curves) == pytest.approx(1)
    assert speeds.real_growth(curves) == pytest.approx(1, abs=0.05)
    assert speeds.agreement(curves) == pytest.approx(1, abs=0.05)


def test_slower_thinking_makes_it_grow_more_slowly():
    assert speeds.real_growth(made_up(p=1.5, q=1, left=0.5)) == pytest.approx(2 / 3, abs=0.05)


def test_the_formula_finds_the_stopping_points_of_a_game_that_follows_it():
    curves = made_up(p=1.2, q=1.3, left=0.6)
    assert speeds.stops_off(curves) == pytest.approx(1, abs=0.05)  # the levels are far apart
    twice = speeds.formula_stop(curves, 128) / speeds.formula_stop(curves, 64)
    assert twice == pytest.approx(2 ** (1.3 / 1.2), rel=1e-3)


def test_a_share_that_grows_breaks_the_formula():
    curves = made_up(p=1.5, q=1.5, left=0.6, growing=0.08)
    assert speeds.stops_off(curves) > 1.1 and speeds.agreement(curves) < 0.95


def test_growth_needs_enough_stopping_points():
    curves = made_up(p=1, q=1, left=0.0, c=1e-9)  # it always helps
    assert speeds.real_growth(curves) is None and speeds.agreement(curves) is None


def test_no_stopping_point_if_nothing_is_gained():
    with pytest.raises(ValueError, match="never helps"):
        speeds.formula_stop(made_up(p=1, q=1, left=1.1), 64)


def test_steps_that_were_not_run_stop_the_fit():
    curves = made_up(p=1, q=1, left=0.5)
    row = (None, *curves.thinking[2][1:])
    broken = curves._replace(thinking=(*curves.thinking[:2], row, *curves.thinking[3:]))
    with pytest.raises(ValueError, match="after 16 passes"):
        speeds.fit(broken)


def test_a_game_without_a_speed_stops_the_report():
    group = Group([made_up(p=1, q=1, left=1e-3, c=1e-9)] * 3)
    with pytest.raises(ValueError, match="no speed"):
        speeds.speeds_of(lambda *_: group, "made up", "once")


def test_the_search_ends_at_the_same_numbers_from_other_beginnings(monkeypatch):
    curves = [load(game, "resolving", "once").typical for game in ("leduc-3", "goofspiel-5")]
    before = [speeds.fit.__wrapped__(one) for one in curves]
    for share, power in ((0.3, 1.0), (1.0, 2.2)):
        monkeypatch.setattr(speeds, "START_SHARE", share)
        monkeypatch.setattr(speeds, "START_POWER", power)
        for one, first in zip(curves, before, strict=True):
            assert speeds.fit.__wrapped__(one) == pytest.approx(first, rel=1e-3)


@pytest.fixture(scope="module")
def found():
    names = ["leduc-6", "liars_dice-3", "goofspiel-4", "goofspiel-5"]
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
        shares = [share.centre for share in one.left]
        assert len(shares) == 3 and max(shares) < 1.15 * min(shares) < 0.9
    assert max(share.centre for share in found["goofspiel-5"]["once"].left) > 1


def test_the_formula_fits_poker_and_fails_in_the_larger_goofspiel(found):
    assert all(0.9 < one.agreement.centre < 1.1 for one in found["leduc-6"].values())
    assert all(one.losses_off < 1.1 for one in found["leduc-6"].values())
    assert found["goofspiel-5"]["once"].agreement.high < 0.6
    assert found["goofspiel-4"]["once"].expected.low > 1.1  # there solving improves faster


def test_the_report_names_each_family(found):
    words = "\n".join(speeds.report(found))
    for family in speeds.FAMILIES.values():
        assert f"- **{family}:**" in words
    assert json.loads(json.dumps(speeds.content_of(found), allow_nan=False)).keys() == found.keys()


def test_the_longest_solves_ever_run_must_leave_all_of_the_loss():
    rows = [
        {"kind": "resolving", "ratios": {"1024": 1.3, "65536": 1.002}},
        {"kind": "resolving", "ratios": {"1024": 1.05, "65536": 0.9999}},
        {"kind": "max_margin", "ratios": {"1024": 0.6, "65536": 0.43}},
    ]
    assert speeds.left_in_the_end(rows) == (65536, [0.9999, 1.002])
    rows[0]["ratios"]["65536"] = 0.95
    with pytest.raises(ValueError, match="almost nothing to gain"):
        speeds.left_in_the_end(rows)


def test_decks_are_listed_by_size():
    names = ["leduc-20", "liars_dice-3", "leduc-14", "leduc-3"]
    assert speeds.in_order(names) == ["leduc-3", "leduc-14", "leduc-20", "liars_dice-3"]
