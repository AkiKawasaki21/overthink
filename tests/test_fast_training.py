"""Checks of training on samples and of small neural networks."""

import numpy as np
import pytest

from overthink.fast import FastGame, NetworkRecipe, SampledRecipe
from tests.fast_games import SMALL_GAMES, is_strategy

SMALL_NETWORK = NetworkRecipe(hidden=32, hands_per_round=64, batches=4, batch_size=64)


@pytest.mark.parametrize(("family", "size"), SMALL_GAMES)
def test_sampled_training_gets_close_to_perfect_play(family, size):
    fast = FastGame(family, size)
    trained = fast.train_sampled(1, [2_000, 2_000_000])
    early, late = (fast.loss(bot) for bot in trained.strategies)
    assert all(is_strategy(fast, bot) for bot in trained.strategies)
    assert late < early / 5
    assert late < 0.05 * fast.loss(fast.random_play())


def test_sampled_training_counts_its_positions():
    fast = FastGame("leduc", 3)
    levels = [1_000, 2_000, 4_000]
    visited = fast.train_sampled(1, levels).positions
    longest_hand = 200  # one more hand for each seat, at most
    for level, real in zip(levels, visited, strict=True):
        assert level <= real <= level + longest_hand


@pytest.mark.parametrize("recipe", [SampledRecipe(True, False), SampledRecipe(False, True)])
def test_other_sampled_recipes_learn_too(recipe):
    fast = FastGame("leduc", 3)
    late = fast.train_sampled(1, [1_000_000], recipe).strategies[0]
    assert fast.loss(late) < 0.2 * fast.loss(fast.random_play())


@pytest.mark.parametrize(("family", "size"), SMALL_GAMES)
def test_networks_learn_every_game(family, size):
    fast = FastGame(family, size)
    trained = fast.train_network(1, [1_000_000])
    assert is_strategy(fast, trained.strategies[0])
    assert fast.loss(trained.strategies[0]) < 0.75 * fast.loss(fast.random_play())
    assert trained.positions[0] >= 1_000_000
    assert trained.arithmetic[0] > 1000 * trained.positions[0]


@pytest.mark.parametrize("train", ["sampled", "network"])
def test_a_seed_decides_everything(train):
    fast = FastGame("liars_dice", 3)

    def run(seed):
        if train == "sampled":
            return fast.train_sampled(seed, [5_000]).strategies[0]
        return fast.train_network(seed, [20_000], SMALL_NETWORK).strategies[0]

    np.testing.assert_array_equal(run(1), run(1))
    assert not np.array_equal(run(1), run(2))
