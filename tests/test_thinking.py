"""Checks of the simple kind of thinking: a fresh solve of betting round two."""

import json
from pathlib import Path

import numpy as np
import pytest

from overthink.betting import last_own_node, nodes_from
from overthink.leduc import make_leduc
from overthink.score import loss_per_hand
from overthink.solver import average_strategy, start_training, train, uniform_strategy
from overthink.thinking import think_every_move, think_simple, think_simple_many
from tests import plain_thinker

SEEN_DECKS = (3, 5, 8, 13)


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


def test_what_can_follow_each_node():
    assert nodes_from(0) == (0, 1, 2, 3, 4, 5)
    assert nodes_from(1) == (1, 3, 5)
    assert nodes_from(2) == (2, 4)
    assert nodes_from(5) == (5,)


def test_where_each_player_last_decided():
    # nodes 0, 1 and 2 are first decisions, so nothing came before them
    assert [last_own_node(node) for node in range(6)] == [None, None, None, 0, 0, 1]


def test_these_tests_only_think_on_decks_already_seen():
    # the plan scores some decks and locks others, and nobody may think on those early
    plan = json.loads((Path(__file__).resolve().parent.parent / "plan.json").read_text())
    assert set(SEEN_DECKS).isdisjoint(plan["games"]["leduc"]["scored"])
    assert set(SEEN_DECKS).isdisjoint(plan["games"]["leduc"]["locked"])
    with pytest.raises(AssertionError):
        trained_bot(4, 1)


def trained_bot(ranks, passes, seed=None):
    assert ranks in SEEN_DECKS
    game = make_leduc(ranks)
    return game, average_strategy(train(game, start_training(game, seed), passes))


def test_thinking_about_many_bots_at_once_changes_nothing():
    game, first = trained_bot(5, 3)
    _, second = trained_bot(5, 9)
    together = think_simple_many(game, [first, second], budgets=[8])
    for bot, both in zip([first, second], together[8], strict=True):
        alone = think_simple(game, bot, budgets=[8])[8]
        for a, b in zip(both.round2, alone.round2, strict=True):
            np.testing.assert_allclose(a, b, atol=1e-12)


def test_rethinking_starts_like_thinking_once():
    # the first player's first decision in round two comes from the same solve either way
    game, bot = trained_bot(3, 8)
    once = think_simple(game, bot, budgets=[32])[32]
    every = think_every_move(game, [bot], budget=32)[0]
    np.testing.assert_allclose(every.round2[0], once.round2[0], atol=1e-12)
    for before, after in zip(bot.round1, every.round1, strict=True):
        np.testing.assert_array_equal(before, after)


def test_nobody_plans_while_waiting():
    # until a player has had a turn, all it knows about this round is the trained bot
    game, bot = trained_bot(5, 9)
    carried, trained = (
        think_every_move(game, [bot], budget=24, beliefs=beliefs)[0]
        for beliefs in ("carried", "trained")
    )
    for node in range(6):
        same = np.allclose(carried.round2[node], trained.round2[node], atol=1e-12)
        assert same == (last_own_node(node) is None)


def test_rethinking_gives_valid_probabilities():
    game, bot = trained_bot(5, 4)
    for beliefs in ("carried", "trained"):
        bot_after = think_every_move(game, [bot], budget=16, beliefs=beliefs)[0]
        for node in bot_after.round2:
            assert (node >= 0).all()
            np.testing.assert_allclose(node.sum(axis=0), 1.0, atol=1e-12)


@pytest.mark.parametrize("when", ["once", "carried", "trained"])
@pytest.mark.parametrize(("ranks", "seed"), [(3, None), (5, 7)])
def test_thinking_matches_a_plain_second_version(ranks, seed, when):
    # short runs only: rounding errors grow after a few hundred steps
    game, bot = trained_bot(ranks, 12, seed)
    if when == "once":
        ours = think_simple(game, bot, budgets=[16])[16]
    else:
        ours = think_every_move(game, [bot], budget=16, beliefs=when)[0]
    plain = plain_thinker.think(bot, ranks, 16, when)
    for (ending, public, betting, hand), expected in plain.items():
        node = list(plain_thinker.CHOICES).index(betting)
        actual = ours.round2[node][:, ending, public, hand]
        np.testing.assert_allclose(actual, expected, atol=1e-9, err_msg=f"{ending} {betting}")


def test_rethinking_hurts_a_bot_that_thinking_once_helps():
    game, bot = trained_bot(3, 16)
    once = think_simple(game, bot, budgets=[256])[256]
    every = think_every_move(game, [bot], budget=256)[0]
    assert loss_per_hand(game, once) < loss_per_hand(game, bot) < loss_per_hand(game, every)


def test_unknown_beliefs_are_rejected():
    game, bot = trained_bot(3, 1)
    with pytest.raises(ValueError):
        think_every_move(game, [bot], budget=4, beliefs="lucky")
