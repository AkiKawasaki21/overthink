"""Checks of how much of a bot's play counts as a real mix."""

import itertools

import numpy as np
import pytest

from overthink.leduc import OUTCOMES, make_leduc
from overthink.mixing import EVERY_DECISION, is_mixed, share_mixed
from overthink.solver import average_strategy, start_training, train, uniform_strategy
from overthink.thinking import think_simple

# the moves of both players that lead from the start of a round to each decision:
# (decision, move) pairs, in the tree of leduc.py
PATHS = {0: [], 1: [(0, 0)], 2: [(0, 1)], 3: [(0, 0), (1, 1)], 4: [(0, 1), (2, 2)]}
PATHS[5] = [(0, 0), (1, 1), (3, 2)]
ENDS = [[(0, 0), (1, 0)], [(0, 1), (2, 1)], [(0, 0), (1, 1), (3, 1)], [(0, 1), (2, 2), (4, 1)]]
ENDS.append([(0, 0), (1, 1), (3, 2), (5, 1)])
ACTS = (0, 1, 1, 0, 0, 1)  # who decides at each node


def count_by_hand(game, bot, decisions):
    """Goes through every pair of hands, public card and way to get there, one at a time."""
    mixed = total = 0.0
    cards = range(game.ranks)
    for mine, theirs, public, end in itertools.product(cards, cards, cards, range(OUTCOMES)):
        hands = (mine, theirs)
        opening = game.deal_with_public[public, mine, theirs]
        for node, move in ENDS[end]:
            opening *= bot.round1[node][move, hands[ACTS[node]]]
        for decision in decisions:
            chance = opening
            for node, move in PATHS[decision]:
                chance *= bot.round2[node][move, end, public, hands[ACTS[node]]]
            row = bot.round2[decision][:, end, public, hands[ACTS[decision]]]
            total += chance
            mixed += chance * (row.max() < 0.98)
    return mixed / total


@pytest.mark.parametrize("decisions", [EVERY_DECISION, (4, 5)])
def test_the_share_is_weighted_by_how_often_a_decision_comes_up(decisions):
    game = make_leduc(3)
    trained = average_strategy(train(game, start_training(game, 1), 64))
    for bot in (trained, think_simple(game, trained, [64])[64]):
        expected = count_by_hand(game, bot, decisions)
        assert 0 < expected < 1
        assert share_mixed(game, bot, decisions) == pytest.approx(expected)


def test_even_play_is_all_mixed():
    game = make_leduc(5)
    assert share_mixed(game, uniform_strategy(game)) == pytest.approx(1.0)


def test_almost_certain_moves_are_not_a_mix():
    plan = np.array([[0.99, 0.97, 0.5], [0.01, 0.03, 0.5]])
    assert is_mixed(plan).tolist() == [False, True, True]
