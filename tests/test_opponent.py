"""Checks of the perfect opponent, hand by hand."""

import numpy as np
import pytest

from overthink.leduc import ROUND_TREE, Fold, make_leduc
from overthink.opponent import FIRST, SECOND, best_moves, habit, perfect_lies
from overthink.score import best_response_value
from overthink.solver import average_strategy, start_training, train, uniform_strategy


def always(game, first_moves, later_move):
    """A bot that makes one fixed move at each place."""
    bot = uniform_strategy(game)

    def fixed(numbers, moves):
        made = tuple(np.zeros_like(block) for block in numbers)
        for block, move in zip(made, moves, strict=True):
            block[move] = 1.0
        return made

    later = [later_move(node) for node in ROUND_TREE]
    return bot._replace(round1=fixed(bot.round1, first_moves), round2=fixed(bot.round2, later))


def never_folds(node):
    """Call if there is a raise, check if there is none."""
    return 1 if isinstance(node.results[0], Fold) else 0


def always_folds(_node):
    return 0


@pytest.mark.parametrize("player", [FIRST, SECOND])
def test_the_winnings_of_all_hands_add_up_to_the_known_value(player):
    game = make_leduc(5)
    bot = average_strategy(train(game, start_training(game, 1), 12))
    wins, _ = best_moves(game, bot, player)
    assert wins.sum() == pytest.approx(best_response_value(game, bot, player), abs=1e-12)


def test_strong_hands_set_a_trap_for_a_bot_that_folds_now_but_pays_later():
    # after a check it folds to a raise, but in round two it calls everything
    game = make_leduc(3)
    lies = perfect_lies(game, always(game, [0, 0, 1, 0, 1, 1], never_folds))
    assert lies.checks_back[0] == 0  # the weakest hand takes the pot at once
    assert lies.checks_back[-1] == 1  # the strongest waits for more


def test_weak_hands_bluff_a_bot_that_reraises_and_then_gives_up():
    game = make_leduc(3)
    lies = perfect_lies(game, always(game, [0, 0, 2, 0, 1, 1], always_folds))
    np.testing.assert_array_equal(lies.raises_and_calls, 1.0)


def test_a_habit_is_how_often_the_bot_does_it_itself():
    game = make_leduc(3)
    lies = habit(uniform_strategy(game))
    np.testing.assert_allclose(lies.checks_back, 1 / 2)
    np.testing.assert_allclose(lies.raises_and_calls, 1 / 2 * 1 / 2)
