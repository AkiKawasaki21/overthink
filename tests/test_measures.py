"""Checks of the measures the plan is built on, using made-up curves with known answers."""

import math

import pytest

from overthink.measures import (
    LONG_BUDGET,
    STRONG_SHARE,
    WEAK_SHARE,
    Curves,
    average,
    best_break_even_hands,
    bot_at,
    crossings_of,
    growth,
    measured,
    only_a_lower_limit,
    planning_again,
    ratio,
    stop,
    stopping_level,
    stopping_loss,
    training_to_match,
    weak_worth,
    weak_worth_or_limit,
    worth,
    worth_at,
    worth_or_limit_at,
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


def test_weak_and_strong_bots_are_where_the_plan_puts_them():
    # 25% and 0.1% of random play's loss, and long thinking is 4,096 steps
    assert (WEAK_SHARE, STRONG_SHARE, LONG_BUDGET) == (0.25, 0.001, 4096)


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


def test_a_bot_already_past_the_target_at_the_first_level_is_not_judged():
    # its first level loses half of random play, so nobody knows when it passed 75%
    head_start = curves(random_play_loss=16.0)
    assert bot_at(head_start, 0.75) is None
    assert bot_at(head_start, 0.5).training == pytest.approx(1.0)


BETTER = curves(thinking=tuple((loss, 0.01) for loss in curves().trained))
AWFUL = curves(thinking=tuple((loss, 100.0) for loss in curves().trained))


@pytest.mark.parametrize("off_the_curve", [BETTER, AWFUL])
def test_worth_off_either_end_of_the_curve_is_unknown(off_the_curve):
    assert worth(off_the_curve, bot_at(off_the_curve, 0.25), 10) is None
    assert weak_worth(10)(off_the_curve) is None


def test_a_limit_on_worth_is_known_off_either_end():
    assert weak_worth_or_limit(10)(BETTER) == pytest.approx(32 / 4)  # at least this
    assert weak_worth_or_limit(10)(AWFUL) == pytest.approx(1 / 4)  # at most this
    assert weak_worth_or_limit(10)(curves()) == pytest.approx(2.0)


def test_an_exact_worth_needs_no_extra_training_beyond_it():
    # a strong bot near the end of training still has an exact worth if the match is on the curve
    strong = 8.0 / 24 / 8.0  # reached at 24 passes, of 32
    slight = curves(thinking=tuple((loss, loss / 1.2) for loss in curves().trained))
    assert worth_at(strong, 10)(slight) == pytest.approx(1.2, rel=0.02)
    assert worth_or_limit_at(strong, 10)(slight) == worth_at(strong, 10)(slight)


def test_worth_can_be_read_at_any_strength():
    assert worth_at(0.25, 10)(curves()) == pytest.approx(2.0)
    assert worth_at(1 / 16, 10)(curves()) == pytest.approx(2.0)
    assert worth_at(0.001, 10)(curves()) is None


def test_it_is_known_when_worth_is_only_a_lower_limit():
    # better than all our training: worth is at least the limit, and nobody knows how much more
    assert only_a_lower_limit(BETTER, 0.25, 10)
    assert not only_a_lower_limit(AWFUL, 0.25, 10)  # an upper limit, which settles a no
    assert not only_a_lower_limit(curves(), 0.25, 10)
    assert not only_a_lower_limit(curves(), 0.001, 10)  # never that strong
    assert not only_a_lower_limit(BETTER, 0.25, 4096)  # never run


def test_break_even_hands_pick_the_best_value_budget():
    # at 4 passes, thinking is worth 4 extra passes, or 400 positions, at 50 a hand
    hands, budget = best_break_even_hands(curves(), bot_at(curves(), 0.25))
    assert hands == pytest.approx(8.0)
    assert budget == 10


def test_break_even_hands_are_zero_when_thinking_only_hurts():
    worse = curves(thinking=tuple((loss * 2, loss * 3) for loss in curves().trained))
    assert best_break_even_hands(worse, bot_at(worse, 0.25)) == (0.0, None)


def test_break_even_hands_ignore_the_long_budget():
    # it is only run near the strong bot, so it must not decide anything elsewhere
    with_long = curves(
        budgets=(10, LONG_BUDGET),
        thinking=tuple((loss / 2, loss / 4) for loss in curves().trained),
        positions_per_hand=tuple((50.0, 1.0) for _ in LEVELS),
    )
    assert best_break_even_hands(with_long, bot_at(with_long, 0.25)) == (pytest.approx(8.0), 10)


def test_ratio_compares_thinking_with_no_thinking():
    assert ratio(bot_at(curves(), 0.1), 10) == pytest.approx(0.5)
    assert ratio(bot_at(curves(), 0.1), 7) is None


def test_stopping_point_of_a_curve():
    # thinking always leaves a loss of 1, which training alone reaches at 8 passes
    floor = curves(thinking=tuple((1.0, 1.0) for _ in LEVELS))
    assert stop(floor, 10).level == pytest.approx(8.0)
    assert stop(curves(), 10) is None


def test_no_stopping_point_when_thinking_hurts_from_the_first_level():
    harmful = curves(thinking=tuple((2 * loss, 3 * loss) for loss in curves().trained))
    assert stop(harmful, 10).hurt_from_the_start
    assert stopping_level(10)(harmful) is None
    assert stopping_loss(10)(harmful) is None


def test_crossings_are_counted_before_smoothing():
    ratios = (0.5, 1.5, 0.8, 0.9, 1.2, 2.0)
    wobbly = curves(
        thinking=tuple((x, x * r) for x, r in zip(curves().trained, ratios, strict=True))
    )
    assert crossings_of(wobbly, 10) == 3
    assert crossings_of(curves(), 10) == 0


def test_measured_gives_the_typical_value_and_an_interval():
    seeds = [scaled(factor) for factor in (0.8, 1.0, 1.25)]
    result = measured(seeds, lambda c: training_to_match(c, 1.0))
    assert result.centre == pytest.approx(8.0)
    assert result.low < 8.0 < result.high


def test_measured_is_nothing_when_one_seed_decides_whether_it_is_reached():
    seeds = [scaled(1.0), scaled(1.0), scaled(0.1)]
    assert measured(seeds, lambda c: training_to_match(c, 0.2)) is None


def times_worse(factor):
    """The same trained bots, whose thinking leaves `factor` times the loss."""

    def change(base):
        return base._replace(
            thinking=tuple(tuple(factor * loss for loss in row) for row in base.thinking)
        )

    return change


def test_planning_again_is_compared_for_the_same_bots():
    once = [scaled(factor) for factor in (0.8, 1.0, 1.25)]
    every = [times_worse(factor)(c) for c, factor in zip(once, (1.4, 1.5, 1.6), strict=True)]
    result = planning_again(once, every, 0.25, 10)
    assert result.centre == pytest.approx((1.4 * 1.5 * 1.6) ** (1 / 3))
    assert result.low < result.centre < result.high
    assert planning_again(once, every, 0.0001, 10) is None


def test_planning_again_needs_the_very_same_bots():
    with pytest.raises(ValueError):
        planning_again([scaled(1.0)] * 2, [scaled(1.1)] * 2, 0.25, 10)


def test_growth_is_the_change_for_a_tenfold_bigger_game():
    # three sizes whose training curves shift by a factor of 2 for each tenfold growth
    sizes = [[scaled(shift * wobble) for wobble in (0.9, 1.0, 1.1)] for shift in (1, 2, 4)]
    result = growth(sizes, [10, 100, 1000], lambda c: training_to_match(c, 2.0))
    assert result.centre == pytest.approx(2.0)
    assert math.isclose(result.low, 2.0) and math.isclose(result.high, 2.0)


def test_growth_needs_the_same_seeds_everywhere():
    with pytest.raises(ValueError):
        growth([[curves()] * 3, [curves()] * 2], [1, 10], lambda c: 1.0)
