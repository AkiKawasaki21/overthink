"""Checks of the one real hand that the paper and the demo page show."""

import json

import numpy as np
import pytest

from overthink.last_call import FEW
from overthink.leduc import OUTCOMES, Strategy, make_leduc
from overthink.leduc_layout import from_fast, to_fast
from overthink.patterns import MANY_STEPS
from overthink.sweep import open_game
from overthink.tables import RESULTS
from scripts import one_hand
from scripts.one_hand import CALL, FOLD, LAST, RAISE_AGAIN, Spot

RANKS = 4
LEVELS = [1, 2, 3, 4, 6, 8, 12, 16]


@pytest.fixture(scope="module")
def player():
    return one_hand.meet(RANKS, 8, 1)


def always(action: int) -> Strategy:
    """A bot that takes one action at its last fold or call, and otherwise plays at random."""
    leduc, game = make_leduc(RANKS), open_game("leduc", RANKS)
    bot = from_fast(leduc, game.random_play())
    last = np.zeros_like(bot.round2[LAST])
    last[action] = 1
    return bot._replace(round2=(*bot.round2[:LAST], last))


def test_only_one_answer_is_put_back(player):
    spot = Spot(LAST, 2, 3, 2)
    old, new = player.trained, player.thinking[MANY_STEPS]
    mixed = one_hand.with_answer(new, old, spot)
    differs = [a != b for a, b in zip(mixed.round2, new.round2, strict=True)]
    assert [bool(x.any()) for x in differs[:LAST]] == [False] * LAST
    assert {tuple(x[1:]) for x in np.argwhere(differs[LAST])} <= {(2, 3, 2)}
    assert np.array_equal(mixed.round2[LAST][:, 2, 3, 2], old.round2[LAST][:, 2, 3, 2])


def test_the_bot_after_thinking_is_the_one_in_the_saved_runs(player):
    saved = json.loads((RESULTS / "last_call.json").read_text())
    assert "leduc-4" in saved["ratios"]
    game, leduc = open_game("leduc", RANKS), make_leduc(RANKS)
    for steps, plan in player.thinking.items():
        assert game.loss(to_fast(leduc, plan)) == pytest.approx(player.losses[steps], rel=1e-12)


@pytest.mark.parametrize(
    ("ending", "fold", "call"), [(0, 5, 9), (1, 7, 11), (2, 7, 11), (4, 9, 13)]
)
def test_what_folding_and_calling_cost(ending, fold, call):
    # Everyone pays 1 to play. Raises cost 2 in round one and 4 in round two.
    assert one_hand.stakes(Spot(LAST, ending, 0, 1)) == (fold, call)


def test_calling_wins_ties_or_loses_by_the_cards():
    leduc, spot = make_leduc(6), Spot(LAST, 2, table=5, hand=4)
    sure = np.eye(6)
    worth = [one_hand.value_of_calling(leduc, spot, believed) for believed in sure]
    assert worth == [11, 11, 11, 11, 0, -11]  # the other king ties, the other ace has a pair
    pair = [one_hand.value_of_calling(leduc, spot._replace(hand=5), card) for card in sure[:5]]
    assert pair == [11] * 5


def test_beliefs_add_up_and_never_hold_a_card_that_is_gone():
    leduc = make_leduc(6)
    believed = one_hand.belief(leduc, Spot(LAST, 0, table=5, hand=5), np.ones(6))
    assert believed.sum() == pytest.approx(1) and believed[5] == 0
    believed = one_hand.belief(leduc, Spot(LAST, 0, table=5, hand=4), np.ones(6))
    assert believed[5] == pytest.approx(believed[0] / 2)  # one ace is on the table
    assert believed[4] == pytest.approx(believed[0] / 2)  # one king is in the bot's hand


@pytest.mark.parametrize("steps", [FEW, MANY_STEPS])
def test_the_beliefs_explain_the_answer_of_the_fast_solver(player, steps):
    """The beliefs come from plain Python, the answers from the C++ solver."""
    leduc = make_leduc(RANKS)
    reach = one_hand.nested_reach(leduc, player.trained, steps)
    checked = 0
    for ending in range(OUTCOMES):
        for table in range(RANKS):
            for hand in range(RANKS):
                spot = Spot(LAST, ending, table, hand)
                believed = one_hand.belief(leduc, spot, reach[ending, table])
                fold, _ = one_hand.stakes(spot)
                gain = one_hand.value_of_calling(leduc, spot, believed) + fold
                if abs(gain) < 0.5 or not np.isfinite(gain):
                    continue  # too close to a tie to say, or the opponent never gets here
                calls = player.thinking[steps].round2[LAST][CALL, ending, table, hand]
                assert (calls > 0.5) == (gain > 0), spot
                checked += 1
    assert checked > 20


def test_a_perfect_opponent_bluffs_with_every_card_when_the_bot_always_folds():
    leduc, spot = make_leduc(RANKS), Spot(LAST, 2, table=3, hand=2)
    against_a_folder = one_hand.raises_again_with(leduc, always(FOLD), spot)
    assert against_a_folder[:3] == [True] * 3  # with a pair, just calling wins as many chips
    against_a_caller = one_hand.raises_again_with(leduc, always(CALL), spot)
    assert against_a_caller[3] and not against_a_caller[0]
    assert RAISE_AGAIN == 2


def test_the_worst_answer_is_found_by_trying_them_all(player):
    spot, saved = one_hand.most_harmful(player, RANKS)
    game, leduc = open_game("leduc", RANKS), make_leduc(RANKS)
    old, new = player.trained, player.thinking[MANY_STEPS]
    fixed = game.loss(to_fast(leduc, one_hand.with_answer(new, old, spot)))
    assert saved == pytest.approx(player.losses[MANY_STEPS] - fixed)
    for ending in range(OUTCOMES):
        other = spot._replace(ending=ending)
        loss = game.loss(to_fast(leduc, one_hand.with_answer(new, old, other)))
        assert loss >= fixed - 1e-12


def test_a_bot_that_does_not_get_worse_has_no_worst_answer(player):
    same = player._replace(thinking=dict.fromkeys(player.thinking, player.trained))
    with pytest.raises(ValueError, match="no single answer"):
        one_hand.most_harmful(same, RANKS)


def test_the_deck_and_the_level_come_from_a_rule():
    assert one_hand.worst_deck() == 6
    passes = one_hand.first_weak_level(3, LEVELS)
    game = open_game("leduc", 3)
    assert passes in LEVELS
    assert game.loss(game.train([passes])[0]) < game.loss(game.random_play())


def test_a_change_of_mind_needs_a_call_before_and_a_fold_after(player):
    spot = Spot(LAST, 2, 3, 2)
    caller, folder = always(CALL), always(FOLD)
    turned = player._replace(trained=caller, thinking={FEW: caller, MANY_STEPS: folder})
    assert one_hand.changed_its_mind(turned, spot)
    assert not one_hand.changed_its_mind(turned, spot._replace(place=1))
    assert not one_hand.changed_its_mind(turned._replace(trained=folder), spot)


def test_cards_are_named_in_words():
    view = {"perfect_opponent_raises_with": [False] * 5 + [True]}
    assert one_hand.raising_cards(view) == "A"
    assert one_hand.raising_cards({"perfect_opponent_raises_with": [True] * 6}) == "every card"
    assert one_hand.raising_cards({"perfect_opponent_raises_with": [False] * 6}) == "no card"


def test_the_saved_hand_says_what_the_page_says():
    found = json.loads((RESULTS / "one_hand.json").read_text())
    before, few, many = (found["views"][key] for key in ("0", str(FEW), str(MANY_STEPS)))
    assert found["bots_that_fold_there_and_called_before"] == found["bots"] == 20
    assert before["calls"] > 0.5 and few["calls"] > 0.5 and many["calls"] < 0.05
    assert few["loss"] < before["loss"] < many["loss"]
    assert abs(many["calling_is_worth"] + found["fold_costs"]) < 0.1  # a near tie
    assert sum(before["perfect_opponent_raises_with"]) == 1
    assert all(many["perfect_opponent_raises_with"])
