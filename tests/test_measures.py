"""Checks of the measures the plan is built on, using made-up curves with known answers."""

import pytest

from overthink.measures import (
    Curves,
    best_break_even_hands,
    ratios,
    training_to_match,
    weak_level,
    worth,
)

LEVELS = (1, 2, 4, 8, 16, 32)


def curves(**changes):
    """Loss falls as 8/passes. Thinking at budget 10 halves it, at budget 1 does nothing."""
    trained = tuple(8.0 / n for n in LEVELS)
    values = {
        "levels": LEVELS,
        "budgets": (1, 10),
        "random_play_loss": 8.0,
        "trained": trained,
        "thinking": tuple((loss, loss / 2) for loss in trained),
        "positions_per_level": 100.0,
        "positions_per_hand": tuple((5.0, 50.0) for _ in LEVELS),
    }
    return Curves(**{**values, **changes})


def test_training_to_match_reads_between_levels_on_a_log_scale():
    assert training_to_match(curves(), 1.0) == pytest.approx(8.0)
    assert training_to_match(curves(), 8.0 / 11.0) == pytest.approx(11.0)


def test_training_to_match_is_unknown_beyond_the_last_level():
    assert training_to_match(curves(), 0.01) is None


def test_training_to_match_uses_the_first_time_a_wobbly_curve_gets_there():
    wobbly = curves(trained=(8.0, 4.0, 1.0, 2.0, 0.5, 0.25))
    assert training_to_match(wobbly, 1.0) == pytest.approx(4.0)


def test_the_weak_bot_is_the_first_to_lose_a_quarter_of_random_play():
    assert LEVELS[weak_level(curves())] == 4


def test_no_weak_bot_when_training_never_gets_that_far():
    assert weak_level(curves(trained=(8.0,) * 6)) is None


def test_halving_the_loss_is_worth_twice_the_training_here():
    assert worth(curves(), level=2, budget=10) == pytest.approx(2.0)
    assert worth(curves(), level=2, budget=1) == pytest.approx(1.0)


def test_worth_is_unknown_when_no_amount_of_training_we_ran_matches():
    assert worth(curves(), level=5, budget=10) is None


def test_break_even_hands_pick_the_best_value_budget():
    # at 4 passes, thinking is worth 4 extra passes, or 400 positions, at 50 a hand
    hands, budget = best_break_even_hands(curves(), level=2)
    assert hands == pytest.approx(8.0)
    assert budget == 10


def test_break_even_hands_are_zero_when_thinking_only_hurts():
    worse = curves(thinking=tuple((loss * 2, loss * 3) for loss in curves().trained))
    assert best_break_even_hands(worse, level=2) == (0.0, None)


def test_ratios_compare_thinking_with_no_thinking():
    assert ratios(curves(), budget=10) == pytest.approx([0.5] * 6)


def test_an_unknown_budget_is_rejected():
    with pytest.raises(ValueError):
        ratios(curves(), budget=7)
