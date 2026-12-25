"""Checks of the reference Leduc code against OpenSpiel and against known facts."""

import numpy as np
import pytest

from overthink.leduc import make_leduc
from overthink.openspiel_bridge import (
    openspiel_cfr_plus_losses,
    openspiel_loss,
    openspiel_random_play_loss,
)
from overthink.score import best_response_values, loss_per_hand
from overthink.solver import average_strategy, start_training, train, uniform_strategy
from overthink.thinking import think_simple
from tests.card_level import card_level_loss

RANDOM_PLAY_LOSS_3_RANKS = 2.3736
LEDUC_VALUE_FIRST_PLAYER = -0.085606


def random_strategy(game, seed):
    rng = np.random.default_rng(seed)

    def draw(shape):
        weights = rng.exponential(size=shape)
        return weights / weights.sum(axis=0, keepdims=True)

    base = uniform_strategy(game)
    return type(base)(
        round1=tuple(draw(s.shape) for s in base.round1),
        round2=tuple(draw(s.shape) for s in base.round2),
    )


@pytest.mark.parametrize("ranks", [3, 5, 13])
def test_deal_probabilities_sum_to_one(ranks):
    game = make_leduc(ranks)
    assert game.deal.sum() == pytest.approx(1.0)
    assert game.deal_with_public.sum() == pytest.approx(1.0)


def test_no_rank_can_appear_three_times():
    game = make_leduc(4)
    for rank in range(4):
        assert game.deal_with_public[rank, rank, rank] == 0.0


def test_random_play_loses_what_openspiel_says():
    game = make_leduc(3)
    assert loss_per_hand(game, uniform_strategy(game)) == pytest.approx(
        RANDOM_PLAY_LOSS_3_RANKS, abs=5e-5
    )


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_scoring_matches_openspiel_on_random_strategies(seed):
    game = make_leduc(3)
    strategy = random_strategy(game, seed)
    assert loss_per_hand(game, strategy) == pytest.approx(openspiel_loss(strategy), abs=1e-9)


def test_training_matches_openspiel_cfr_plus():
    game = make_leduc(3)
    passes = [1, 2, 4, 16, 64]
    expected = openspiel_cfr_plus_losses(passes)
    state = start_training(game)
    done = 0
    for count in passes:
        state = train(game, state, count - done)
        done = count
        ours = loss_per_hand(game, average_strategy(state))
        assert ours == pytest.approx(expected[count], abs=1e-9)


def test_long_training_reaches_the_known_game_value():
    game = make_leduc(3)
    state = train(game, start_training(game), 2000)
    first, second = best_response_values(game, average_strategy(state))
    assert first >= LEDUC_VALUE_FIRST_PLAYER - 1e-6
    assert -second <= LEDUC_VALUE_FIRST_PLAYER + 1e-6
    assert first + second < 1e-3


def test_training_does_not_change_its_input_state():
    game = make_leduc(3)
    state = train(game, start_training(game), 3)
    before = [r.copy() for r in state.regrets.round2]
    train(game, state, 2)
    for old, new in zip(before, state.regrets.round2, strict=True):
        np.testing.assert_array_equal(old, new)


@pytest.mark.parametrize("ranks", [2, 3, 4, 5])
def test_scoring_matches_dealing_real_cards(ranks):
    game = make_leduc(ranks)
    trained = average_strategy(train(game, start_training(game), 3))
    bots = [uniform_strategy(game), random_strategy(game, 7), trained]
    bots.append(think_simple(game, trained, [16])[16])
    for bot in bots:
        assert loss_per_hand(game, bot) == pytest.approx(card_level_loss(ranks, bot), abs=1e-12)


@pytest.mark.parametrize("ranks", [3, 8])
def test_one_pass_of_training_is_still_random_play(ranks):
    game = make_leduc(ranks)
    after_one = average_strategy(train(game, start_training(game), 1))
    for ours, flat in zip(after_one.round1, uniform_strategy(game).round1, strict=True):
        np.testing.assert_allclose(ours, flat, atol=1e-12)


def test_too_few_ranks_is_rejected():
    with pytest.raises(ValueError):
        make_leduc(1)


@pytest.mark.parametrize("ranks", [3, 5, 8])
def test_random_play_matches_openspiel_for_bigger_decks(ranks):
    game = make_leduc(ranks)
    ours = loss_per_hand(game, uniform_strategy(game))
    assert ours == pytest.approx(openspiel_random_play_loss(ranks), abs=1e-9)


def test_training_matches_openspiel_for_a_bigger_deck():
    game = make_leduc(5)
    expected = openspiel_cfr_plus_losses([3, 12], ranks=5)
    state = train(game, start_training(game), 3)
    assert loss_per_hand(game, average_strategy(state)) == pytest.approx(expected[3], abs=1e-9)
    state = train(game, state, 9)
    assert loss_per_hand(game, average_strategy(state)) == pytest.approx(expected[12], abs=1e-9)


def test_random_starts_are_repeatable_and_differ():
    game = make_leduc(3)

    def loss(seed):
        return loss_per_hand(game, average_strategy(train(game, start_training(game, seed), 5)))

    assert loss(1) == loss(1)
    assert loss(1) != loss(2)
    assert loss(1) != loss(None)


def test_a_random_start_plays_its_own_random_strategy_first():
    game = make_leduc(3)
    after_one = average_strategy(train(game, start_training(game, 5), 1))
    even = uniform_strategy(game)
    assert not np.allclose(after_one.round1[0], even.round1[0])


def test_random_starts_reach_the_same_game_value():
    game = make_leduc(3)
    state = train(game, start_training(game, 11), 2000)
    assert loss_per_hand(game, average_strategy(state)) < 1e-3
