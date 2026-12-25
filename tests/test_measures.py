"""Checks of the measures the plan is built on, using made-up curves with known answers."""

import math

import pytest

from overthink.measures import (
    Curves,
    average,
    best_break_even_hands,
    bot_at,
    growth,
    measured,
    ratio,
    stop,
    training_to_match,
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


def scaled(factor):
    """The same curves with every loss multiplied."""
    base = curves()
    return base._replace(
        trained=tuple(factor * loss for loss in base.trained),
        thinking=tuple(tuple(factor * loss for loss in row) for row in base.thinking),
    )


def test_training_to_match_reads_between_levels_on_a_log_scale():
    assert training_to_match(curves(), 1.0) == pytest.approx(8.0)
    assert training_to_match(curves(), 8.0 / 11.0) == pytest.approx(11.0)


def test_training_to_match_is_unknown_beyond_the_last_level():
    assert training_to_match(curves(), 0.01) is None


def test_training_to_match_uses_the_first_time_a_wobbly_curve_gets_there():
    wobbly = curves(trained=(8.0, 4.0, 1.0, 2.0, 0.5, 0.25))
    assert training_to_match(wobbly, 1.0) == pytest.approx(4.0)


def test_averaging_uses_the_geometric_mean_for_losses():
    middle = average([scaled(0.5), scaled(2.0)])
    assert middle.trained == pytest.approx(curves().trained)
    assert middle.thinking[2] == pytest.approx(curves().thinking[2])


def test_averaging_keeps_gaps_as_gaps():
    gap = tuple((loss, None) for loss in curves().trained)
    assert average([curves(thinking=gap)] * 2).thinking[0] == (pytest.approx(8.0), None)


def test_seeds_that_do_not_line_up_are_rejected():
    with pytest.raises(ValueError):
        average([curves(), curves(budgets=(1, 11))])


def test_a_bot_is_found_at_an_exact_strength_between_levels():
    # a third of random play's loss falls between 2 and 4 passes
    bot = bot_at(curves(), 1 / 3)
    assert bot.training == pytest.approx(3.0)
    assert bot.loss == pytest.approx(8.0 / 3)
    assert bot.thinking[10] == pytest.approx(4.0 / 3)
    assert bot.cost[10] == pytest.approx(50.0)


def test_no_bot_when_training_never_gets_that_far():
    assert bot_at(curves(), 0.001) is None


def test_budgets_that_were_not_run_are_left_out():
    gap = tuple((loss, None) for loss in curves().trained)
    assert set(bot_at(curves(thinking=gap), 0.3).thinking) == {1}


def test_halving_the_loss_is_worth_twice_the_training_here():
    bot = bot_at(curves(), 0.25)
    assert worth(curves(), bot, 10) == pytest.approx(2.0)
    assert worth(curves(), bot, 1) == pytest.approx(1.0)


def test_worth_beyond_the_curve_is_the_least_it_could_be():
    better = curves(thinking=tuple((loss, 0.01) for loss in curves().trained))
    assert worth(better, bot_at(better, 0.25), 10) == pytest.approx(32 / 4)


def test_break_even_hands_pick_the_best_value_budget():
    # at 4 passes, thinking is worth 4 extra passes, or 400 positions, at 50 a hand
    hands, budget = best_break_even_hands(curves(), bot_at(curves(), 0.25))
    assert hands == pytest.approx(8.0)
    assert budget == 10


def test_break_even_hands_are_zero_when_thinking_only_hurts():
    worse = curves(thinking=tuple((loss * 2, loss * 3) for loss in curves().trained))
    assert best_break_even_hands(worse, bot_at(worse, 0.25)) == (0.0, None)


def test_ratio_compares_thinking_with_no_thinking():
    assert ratio(bot_at(curves(), 0.1), 10) == pytest.approx(0.5)
    assert ratio(bot_at(curves(), 0.1), 7) is None


def test_stopping_point_of_a_curve():
    # thinking always leaves a loss of 1, which training alone reaches at 8 passes
    floor = curves(thinking=tuple((1.0, 1.0) for _ in LEVELS))
    assert stop(floor, 10).level == pytest.approx(8.0)
    assert stop(curves(), 10) is None


def test_measured_gives_the_typical_value_and_an_interval():
    seeds = [scaled(factor) for factor in (0.8, 1.0, 1.25)]
    result = measured(seeds, lambda c: training_to_match(c, 1.0))
    assert result.centre == pytest.approx(8.0)
    assert result.low < 8.0 < result.high


def test_measured_is_nothing_when_one_seed_decides_whether_it_is_reached():
    seeds = [scaled(1.0), scaled(1.0), scaled(0.1)]
    assert measured(seeds, lambda c: training_to_match(c, 0.2)) is None


def test_growth_is_the_change_for_a_tenfold_bigger_game():
    # three sizes whose training curves shift by a factor of 2 for each tenfold growth
    sizes = [[scaled(shift * wobble) for wobble in (0.9, 1.0, 1.1)] for shift in (1, 2, 4)]
    result = growth(sizes, [10, 100, 1000], lambda c: training_to_match(c, 2.0))
    assert result.centre == pytest.approx(2.0)
    assert math.isclose(result.low, 2.0) and math.isclose(result.high, 2.0)


def test_growth_needs_the_same_seeds_everywhere():
    with pytest.raises(ValueError):
        growth([[curves()] * 3, [curves()] * 2], [1, 10], lambda c: 1.0)
