"""Checks of where thinking stops helping."""

import pytest

from overthink.stopping import rising_fit, stopping_point


def test_a_rising_curve_is_left_alone():
    assert rising_fit([1.0, 2.0, 3.0]) == [1.0, 2.0, 3.0]


def test_a_dip_is_averaged_away():
    assert rising_fit([1.0, 3.0, 2.0, 4.0]) == pytest.approx([1.0, 2.5, 2.5, 4.0])


def test_a_falling_curve_becomes_flat():
    assert rising_fit([3.0, 2.0, 1.0]) == pytest.approx([2.0, 2.0, 2.0])


def test_the_stopping_point_is_read_between_levels_on_a_log_scale():
    # the ratio goes from 1/2 to 2 between 16 and 64 passes: halfway on a log scale is 32
    stop = stopping_point([4, 16, 64], [1.0, 1.0, 1.0], [0.25, 0.5, 2.0])
    assert stop.level == pytest.approx(32.0)


def test_the_stopping_loss_is_the_trained_loss_at_that_level():
    stop = stopping_point([4, 16, 64], [16.0, 4.0, 1.0], [4.0, 2.0, 2.0])
    assert stop.level == pytest.approx(32.0)
    assert stop.trained_loss == pytest.approx(2.0)


def test_a_wobble_gives_one_crossing():
    trained = [1.0] * 5
    stop = stopping_point([16, 32, 64, 128, 256], trained, [0.5, 0.9, 1.05, 0.95, 1.5])
    assert 32 < stop.level < 256


def test_never_reached_is_said_plainly():
    assert stopping_point([1, 2, 4], [1.0, 1.0, 1.0], [0.5, 0.6, 0.7]) is None


def test_hurting_from_the_start_is_flagged():
    stop = stopping_point([1, 2, 4], [1.0, 1.0, 1.0], [1.5, 2.0, 3.0])
    assert stop.level == 1
    assert stop.hurt_from_the_start


def test_a_real_crossing_is_not_flagged():
    assert not stopping_point([1, 2], [1.0, 1.0], [0.5, 2.0]).hurt_from_the_start


@pytest.mark.parametrize("levels", [[], [1, 1], [2, 1]])
def test_bad_levels_are_rejected(levels):
    with pytest.raises(ValueError):
        stopping_point(levels, [1.0] * len(levels), [1.0] * len(levels))
