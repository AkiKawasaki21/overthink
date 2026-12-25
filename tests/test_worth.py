"""Checks of the exchange rate between training and thinking, and of the cost unit."""

import pytest

from overthink.cost import (
    chance_of_round_two,
    positions_in_game,
    positions_per_pass,
    positions_per_thinking_step,
)
from overthink.leduc import OUTCOMES, make_leduc
from overthink.solver import uniform_strategy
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


def always(strategy, action_by_node):
    """A copy of `strategy` that picks one fixed action at each round-one node."""
    fixed = []
    for node, action in zip(strategy.round1, action_by_node, strict=True):
        choice = node * 0.0
        choice[action] = 1.0
        fixed.append(choice)
    return strategy._replace(round1=tuple(fixed))


def test_checking_every_time_always_reaches_round_two():
    game = make_leduc(4)
    checker = always(uniform_strategy(game), [0, 0, 1, 1, 1, 1])
    assert chance_of_round_two(game, checker) == pytest.approx(1.0)


def test_raising_into_a_fold_never_reaches_round_two():
    game = make_leduc(4)
    folder = always(uniform_strategy(game), [1, 0, 0, 0, 0, 0])
    assert chance_of_round_two(game, folder) == pytest.approx(0.0)


def test_random_play_reaches_round_two_as_worked_out_by_hand():
    # check-check 1/4; raise-call 1/6; check-raise-call 1/12;
    # raise-raise-call 1/12; check-raise-raise-call 1/24
    game = make_leduc(3)
    by_hand = 1 / 4 + 1 / 6 + 1 / 12 + 1 / 12 + 1 / 24
    assert chance_of_round_two(game, uniform_strategy(game)) == pytest.approx(by_hand)
