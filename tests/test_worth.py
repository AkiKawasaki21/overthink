"""Checks of the exchange rate between training and thinking, and of the cost unit."""

import math

import pytest

from overthink.cost import (
    positions_in_game,
    positions_per_pass,
    positions_per_thinking_step,
)
from overthink.leduc import OUTCOMES, make_leduc
from overthink.worth import break_even_hands, training_needed


def test_training_needed_interpolates_between_passes():
    losses = [4.0, 2.0, 1.0]  # after 1, 2 and 3 passes
    assert training_needed(losses, 3.0) == pytest.approx(1.5)
    assert training_needed(losses, 1.0) == pytest.approx(3.0)


def test_training_needed_uses_the_first_time_the_loss_is_reached():
    losses = [4.0, 1.0, 2.0, 0.5]
    assert training_needed(losses, 1.0) == pytest.approx(2.0)


def test_training_needed_is_one_pass_when_the_target_is_worse_than_one_pass():
    assert training_needed([4.0, 2.0], 9.0) == pytest.approx(1.0)


def test_training_needed_is_infinite_when_never_reached():
    assert math.isinf(training_needed([4.0, 2.0], 0.1))


def test_break_even_hands_divides_extra_training_by_cost_per_hand():
    hands = break_even_hands(extra_passes=2.0, pass_cost=100.0, thinking_cost_per_hand=50.0)
    assert hands == pytest.approx(4.0)


def test_thinking_that_needs_no_extra_training_to_match_is_worth_no_hands():
    assert break_even_hands(-1.0, 100.0, 50.0) == 0.0


def brute_force_positions(ranks):
    """Count positions one by one, straight from the rules."""
    betting_positions = 15  # 6 decisions, 4 folds, 5 round endings
    round1 = round2 = 0
    for mine in range(ranks):
        for theirs in range(ranks):
            round1 += betting_positions
            for public in range(ranks):
                if not mine == theirs == public:
                    round2 += OUTCOMES * betting_positions
    return round1 + round2


@pytest.mark.parametrize("ranks", [3, 5, 8])
def test_position_count_matches_counting_one_by_one(ranks):
    assert positions_in_game(make_leduc(ranks)) == brute_force_positions(ranks)


def test_every_round_two_position_together_costs_less_than_a_full_pass():
    game = make_leduc(5)
    all_positions = OUTCOMES * game.ranks * positions_per_thinking_step(game)
    assert all_positions < positions_per_pass(game)
    assert all_positions > 0.9 * positions_per_pass(game)
