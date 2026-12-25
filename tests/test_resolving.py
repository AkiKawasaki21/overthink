"""Checks of safe thinking: the resolving gadget."""

import numpy as np
import pytest

from overthink.resolving import plan_for_seat, think_resolving, think_resolving_every_move
from overthink.score import loss_per_hand
from overthink.thinking import stack_plans, starting_reach
from tests import plain_thinker
from tests.test_thinking import trained_bot

LEFT_OVER = 5e-5  # chips per hand that may be left after 4,000 steps


def resolved(game, bot, steps, when):
    if when == "once":
        return think_resolving(game, [bot], [steps])[steps][0]
    return think_resolving_every_move(game, [bot], steps)[0]


@pytest.mark.parametrize("when", ["once", "carried"])
@pytest.mark.parametrize(("ranks", "seed"), [(3, None), (5, 7)])
def test_it_matches_a_plain_second_version(ranks, seed, when):
    game, bot = trained_bot(ranks, 12, seed)
    ours = resolved(game, bot, 12, when)
    plain = plain_thinker.think_safely(bot, ranks, 12, when)
    for (ending, public, betting, hand), expected in plain.items():
        node = list(plain_thinker.CHOICES).index(betting)
        actual = ours.round2[node][:, ending, public, hand]
        np.testing.assert_allclose(actual, expected, atol=1e-9, err_msg=f"{ending} {betting}")


@pytest.mark.parametrize("when", ["once", "carried"])
def test_solved_well_it_never_raises_the_loss(when):
    made = [trained_bot(3, passes) for passes in (2, 16, 128)]
    game, bots, steps = made[0][0], [bot for _, bot in made], 4000
    if when == "once":
        after = think_resolving(game, bots, [steps])[steps]
    else:
        after = think_resolving_every_move(game, bots, steps)
    for old, new in zip(bots, after, strict=True):
        assert loss_per_hand(game, new) <= loss_per_hand(game, old) + LEFT_OVER


def test_it_helps_where_simple_thinking_hurts():
    game, bot = trained_bot(3, 64)
    before = loss_per_hand(game, bot)
    for when in ("once", "carried"):
        assert loss_per_hand(game, resolved(game, bot, 1024, when)) < before


def test_the_second_player_keeps_the_trained_bots_promises_at_its_first_turn():
    # it makes no plan while it waits, so the trained bot is the last plan it had
    game, bot = trained_bot(5, 9)
    trained, start = stack_plans([bot]), starting_reach(game, [bot])
    every = think_resolving_every_move(game, [bot], 24)[0]
    for node in (1, 2):
        plan = plan_for_seat(game, 1, start[1], trained, [24], node)[24]
        np.testing.assert_allclose(every.round2[node], plan[node][:, 0], atol=1e-12)


def test_round_one_is_untouched_and_play_is_valid():
    game, bot = trained_bot(5, 6)
    for when in ("once", "carried"):
        after = resolved(game, bot, 16, when)
        for old, new in zip(bot.round1, after.round1, strict=True):
            np.testing.assert_array_equal(old, new)
        for node in after.round2:
            assert (node >= 0).all()
            np.testing.assert_allclose(node.sum(axis=0), 1.0, atol=1e-12)


def test_budgets_and_bots_can_share_one_run():
    game, first = trained_bot(5, 3)
    _, second = trained_bot(5, 9)
    together = think_resolving(game, [first, second], [4, 8])
    alone = think_resolving(game, [second], [4])[4][0]
    for a, b in zip(together[4][1].round2, alone.round2, strict=True):
        np.testing.assert_allclose(a, b, atol=1e-12)
