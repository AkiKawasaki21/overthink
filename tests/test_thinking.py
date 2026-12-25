"""Checks of the simple kind of thinking: a fresh solve of betting round two."""

import numpy as np
import pytest

from overthink.leduc import make_leduc
from overthink.score import loss_per_hand
from overthink.solver import average_strategy, start_training, train, uniform_strategy
from overthink.thinking import think_simple


def test_thinking_keeps_round_one_unchanged():
    game = make_leduc(3)
    trained = average_strategy(train(game, start_training(game), 4))
    thought = think_simple(game, trained, budgets=[8])[8]
    for before, after in zip(trained.round1, thought.round1, strict=True):
        np.testing.assert_array_equal(before, after)


def test_budgets_from_one_run_match_separate_runs():
    game = make_leduc(3)
    trained = average_strategy(train(game, start_training(game), 4))
    together = think_simple(game, trained, budgets=[4, 16])
    alone = think_simple(game, trained, budgets=[4])
    for a, b in zip(together[4].round2, alone[4].round2, strict=True):
        np.testing.assert_allclose(a, b, atol=1e-12)


def test_one_step_of_thinking_is_random_play_in_round_two():
    game = make_leduc(3)
    trained = average_strategy(train(game, start_training(game), 4))
    thought = think_simple(game, trained, budgets=[1])[1]
    for ours, flat in zip(thought.round2, uniform_strategy(game).round2, strict=True):
        np.testing.assert_allclose(ours, flat, atol=1e-12)


def test_probabilities_stay_valid():
    game = make_leduc(5)
    trained = average_strategy(train(game, start_training(game), 2))
    thought = think_simple(game, trained, budgets=[32])[32]
    for node in thought.round1 + thought.round2:
        assert (node >= 0).all()
        np.testing.assert_allclose(node.sum(axis=0), 1.0, atol=1e-12)


def test_thinking_helps_a_barely_trained_bot():
    game = make_leduc(3)
    trained = average_strategy(train(game, start_training(game), 1))
    thought = think_simple(game, trained, budgets=[1024])[1024]
    assert loss_per_hand(game, thought) < 0.5 * loss_per_hand(game, trained)


@pytest.mark.parametrize("budgets", [[], [0], [1.5, 3]])
def test_bad_budgets_are_rejected(budgets):
    game = make_leduc(3)
    with pytest.raises(ValueError):
        think_simple(game, uniform_strategy(game), budgets=budgets)
