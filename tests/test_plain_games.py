"""Checks of the plain solver on OpenSpiel's games."""

import numpy as np
import pytest

from overthink import plain_games
from overthink.leduc import make_leduc
from overthink.plain_thinking import averages, count_positions, train
from overthink.score import loss_per_hand
from overthink.solver import average_strategy, start_training
from overthink.solver import train as python_train
from tests.fast_games import SMALL_GAMES, both_ways, random_bot


def test_even_turns_nothing_into_even_chances():
    assert plain_games.even([0.0, 0.0]) == [0.5, 0.5]
    assert plain_games.even([1.0, 3.0]) == [0.25, 0.75]


def test_averages_of_two_draws():
    found = averages({1.0: 0.5, -1.0: 0.5}, 2)
    assert found == {1.0: 0.25, 0.0: 0.5, -1.0: 0.25}


def test_an_unknown_game_is_refused():
    with pytest.raises(ValueError):
        plain_games.load_game("chess", 8)


@pytest.mark.parametrize(("family", "size"), SMALL_GAMES)
def test_strategies_survive_the_trip_to_openspiel(family, size):
    fast, _, _, matching = both_ways(family, size)
    there = matching.to_openspiel(random_bot(fast, 1))
    assert matching.to_openspiel(matching.to_flat(there)) == there
    # in Goofspiel some hands do not fit what everyone saw, so OpenSpiel never meets them
    missing = np.count_nonzero(matching.to_flat(there) == 0)
    assert missing == 0 or family == "goofspiel"


@pytest.mark.parametrize(("family", "size"), SMALL_GAMES[1:])
def test_positions_are_counted_the_same_way(family, size):
    fast, _, root, _ = both_ways(family, size)
    before_the_deal = 1 + size if family == "liars_dice" else 0  # chance alone is no position
    assert count_positions([(root, 1.0, 1.0, 1.0)]) - before_the_deal == fast.positions


def test_plain_training_matches_the_vectorised_solver():
    game, root = (both_ways("leduc", 3)[i] for i in (1, 2))
    theirs = loss_per_hand(
        make_leduc(3),
        average_strategy(python_train(make_leduc(3), start_training(make_leduc(3)), 4)),
    )
    ours = plain_games.openspiel_loss(game, root, train(root, 4))
    assert ours == pytest.approx(theirs, abs=1e-9)
