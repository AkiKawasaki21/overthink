"""Checks of the fast solver's games, scoring and full training."""

import json

import numpy as np
import pytest

from overthink import plain_games
from overthink.fast import FastGame
from overthink.leduc import make_leduc
from overthink.leduc_layout import from_fast, to_fast
from overthink.locks import ROOT
from overthink.plain_thinking import train as plain_train
from overthink.score import loss_per_hand
from overthink.solver import average_strategy, start_training, train, uniform_strategy
from tests.fast_games import SMALL_GAMES, both_ways, is_strategy, largest_gap, random_start


def test_positions_match_the_count_in_the_plan():
    # counting is allowed for the locked games too
    counted = json.loads((ROOT / "results" / "game_sizes.json").read_text())
    for row in counted:
        assert FastGame(row["family"], row["size"]).positions == row["positions"]


@pytest.mark.parametrize(("family", "size"), SMALL_GAMES)
def test_losses_match_openspiel(family, size):
    fast, game, root, matching = both_ways(family, size)
    for strategy in (fast.random_play(), *fast.train([1, 6], random_start(fast, 3))):
        assert is_strategy(fast, strategy)
        theirs = plain_games.openspiel_loss(game, root, matching.to_openspiel(strategy))
        assert fast.loss(strategy) == pytest.approx(theirs, abs=1e-9)


@pytest.mark.parametrize("ranks", [3, 5])
def test_training_on_leduc_matches_the_python_solver(ranks):
    game, fast = make_leduc(ranks), FastGame("leduc", ranks)
    start = start_training(game, seed=7)
    levels = [1, 9, 32]
    ours = fast.train(levels, to_fast(game, start.regrets))
    state = start
    for level, strategy in zip(levels, ours, strict=True):
        state = train(game, state, level - state.passes)
        expected = average_strategy(state)
        np.testing.assert_allclose(strategy, to_fast(game, expected), atol=1e-9)
        assert fast.loss(strategy) == pytest.approx(loss_per_hand(game, expected), abs=1e-12)


@pytest.mark.parametrize(("family", "size"), SMALL_GAMES[1:])
def test_training_matches_the_plain_solver(family, size):
    fast, _, root, matching = both_ways(family, size)
    start = random_start(fast, 5)
    expected = plain_train(root, 12, matching.to_openspiel(start))
    found = matching.to_openspiel(fast.train([12], start)[0])
    assert largest_gap(found, expected) < 1e-9


@pytest.mark.parametrize("ranks", [3, 8])
def test_leduc_strategies_survive_a_change_of_layout(ranks):
    game, fast = make_leduc(ranks), FastGame("leduc", ranks)
    flat = random_start(fast, 1)
    np.testing.assert_array_equal(to_fast(game, from_fast(game, flat)), flat)
    np.testing.assert_array_equal(to_fast(game, uniform_strategy(game)), fast.random_play())


def test_one_long_run_gives_the_same_as_stopping_on_the_way():
    fast = FastGame("liars_dice", 3)
    start = random_start(fast, 2)
    together = fast.train([3, 10], start)
    np.testing.assert_array_equal(together[0], fast.train([3], start)[0])
    np.testing.assert_array_equal(together[1], fast.train([10], start)[0])


def test_training_without_a_start_begins_with_even_play():
    fast = FastGame("goofspiel", 4)
    np.testing.assert_allclose(fast.train([1])[0], fast.random_play())


@pytest.mark.parametrize("levels", [[], [0], [4, 4], [5, 2]])
def test_levels_must_rise(levels):
    with pytest.raises(ValueError):
        FastGame("leduc", 3).train(levels)


def test_what_does_not_fit_is_refused():
    with pytest.raises(ValueError):
        FastGame("chess", 8)
    with pytest.raises(ValueError):
        FastGame("goofspiel", 6)
    with pytest.raises(ValueError):
        FastGame("leduc", 3).loss(np.zeros(5))
