"""Checks of the exchange rate between training and thinking."""

import pytest

from overthink.worth import break_even_hands, crossings, training_needed


def test_training_needed_interpolates_between_passes():
    losses = [4.0, 2.0, 1.0]  # after 1, 2 and 3 passes
    assert training_needed(losses, 3.0) == pytest.approx(1.5)
    assert training_needed(losses, 1.0) == pytest.approx(3.0)


def test_training_needed_uses_the_first_time_the_loss_is_reached():
    losses = [4.0, 1.0, 2.0, 0.5]
    assert training_needed(losses, 1.0) == pytest.approx(2.0)


def test_training_needed_is_one_pass_when_the_target_is_worse_than_one_pass():
    assert training_needed([4.0, 2.0], 9.0) == pytest.approx(1.0)


def test_training_needed_is_unknown_when_the_curve_never_gets_there():
    assert training_needed([4.0, 2.0], 0.1) is None


def test_training_needed_rejects_an_empty_curve():
    with pytest.raises(ValueError):
        training_needed([], 1.0)


def test_crossings_reports_every_change_of_sign():
    ratios = {16: 0.5, 64: 0.9, 128: 1.005, 192: 0.945, 256: 1.27}
    assert crossings(ratios) == [(64, 128), (128, 192), (192, 256)]


def test_crossings_is_empty_when_thinking_always_helps():
    assert crossings({1: 0.5, 2: 0.6}) == []


def test_break_even_hands_divides_extra_training_by_cost_per_hand():
    hands = break_even_hands(extra_passes=2.0, pass_cost=100.0, thinking_cost_per_hand=50.0)
    assert hands == pytest.approx(4.0)


def test_thinking_that_needs_no_extra_training_to_match_is_worth_no_hands():
    assert break_even_hands(-1.0, 100.0, 50.0) == 0.0
