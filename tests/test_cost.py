"""Checks of the cost unit: game positions visited."""

import numpy as np
import pytest

from overthink.cost import (
    chance_of_decision,
    chance_of_round_two,
    positions_in_game,
    positions_per_pass,
    positions_per_plan,
    positions_per_thinking_step,
    thinking_positions_every_move,
    thinking_positions_per_hand,
)
from overthink.leduc import OUTCOMES, make_leduc
from overthink.solver import uniform_strategy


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


def test_a_later_decision_costs_less_to_think_about():
    game = make_leduc(3)
    pairs = 2 * int(np.count_nonzero(game.deal_with_public[0]))
    costs = [positions_per_thinking_step(game, node) / pairs for node in range(6)]
    assert costs == [15, 8, 6, 6, 3, 3]  # decisions and endings, counted by hand


def test_how_often_random_play_reaches_each_decision():
    game = make_leduc(3)
    start, *later = [chance_of_decision(game, uniform_strategy(game), n) for n in range(6)]
    assert start == pytest.approx(chance_of_round_two(game, uniform_strategy(game)))
    assert later == pytest.approx([start / 2, start / 2, start / 4, start / 6, start / 12])


def test_cost_of_thinking_before_every_move():
    game = make_leduc(3)
    bot = uniform_strategy(game)
    whole = thinking_positions_per_hand(game, bot, 10)
    # seat one: 15 + 6/4 + 3/6 per hand in round two; seat two: 8/2 + 6/2 + 3/12, and
    # nothing at the start of the round, because it waits for its turn
    every = thinking_positions_every_move(game, bot, 10)
    assert every / whole == pytest.approx((17 + 7.25) / 2 / 15)


def test_cost_of_a_safe_plan():
    # the opponent's choice to leave or stay adds 2 positions a walk, and finding the
    # promises takes one extra walk without it
    game = make_leduc(3)
    pairs = int(np.count_nonzero(game.deal_with_public[0]))
    assert positions_per_plan(game, 10) == 10 * 2 * 15 * pairs
    assert positions_per_plan(game, 10, safe=True) == (10 * 2 * 17 + 15) * pairs
    assert positions_per_plan(game, 10, root=4, safe=True) == (10 * 2 * 5 + 3) * pairs


def test_a_safe_bot_pays_for_every_plan_it_makes():
    game = make_leduc(3)
    bot = uniform_strategy(game)
    whole = positions_per_plan(game, 10, safe=True)
    reached = chance_of_round_two(game, bot)
    assert thinking_positions_per_hand(game, bot, 10, safe=True) == pytest.approx(reached * whole)
    plans = [
        chance_of_decision(game, bot, node) * positions_per_plan(game, 10, node, safe=True)
        for node in range(6)
    ]
    every = thinking_positions_every_move(game, bot, 10, safe=True)
    assert every == pytest.approx(sum(plans) / 2)  # each decision is one seat's plan
