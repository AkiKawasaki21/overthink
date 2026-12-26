"""Checks of the report on what long thinking costs."""

import json

import pytest

from overthink.measures import WEAK_SHARE, best_break_even_hands, bot_at
from overthink.runs import RUNS, Run
from overthink.tables import load_group
from scripts import price


@pytest.fixture(scope="module")
def found():
    """Two games of the plan and a new deck."""
    plan = json.loads((price.ROOT / "plan.json").read_text())
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(price, "every_game", lambda _: ["leduc-5", "goofspiel-4"])
        patch.setattr(price, "NEW_DECKS", (14,))
        patch.setattr(price, "games", lambda: ["leduc-5", "goofspiel-4", "leduc-14"])
        return price.collect(plan)


def test_the_price_of_the_best_number_of_steps_is_the_plans_own(found):
    typical = load_group(price.ROOT / RUNS, Run("leduc-5", "full", "resolving"), "once").typical
    best, steps = best_break_even_hands(typical, bot_at(typical, WEAK_SHARE))
    one = found.prices["resolving"]["once"]["leduc-5"]
    assert (one.best, one.best_steps) == (best, steps)
    assert price.hands_with(steps)(typical) == pytest.approx(best)
    assert one.long < one.best and one.long_interval.low < one.long < one.long_interval.high


def test_it_agrees_with_the_report_on_all_kinds(found):
    saved = json.loads((price.ROOT / "results/thinking_kinds.json").read_text())
    for kind, by_timing in found.prices.items():
        for timing, by_game in by_timing.items():
            for game, one in by_game.items():
                if game == "leduc-14":
                    continue  # not in the plan
                planned = saved[timing][kind][game]["break_even_hands"]
                assert one.best == pytest.approx(planned[0], rel=1e-6)


def test_thinking_that_hurts_pays_for_no_hand(found):
    one = found.prices["simple"]["every_move"]["leduc-5"]
    assert one.long == 0 and one.long_interval is None and one.best > 1
    assert price.cell(one) == "12.0 (8)"
    assert price.cell(one._replace(best=0.0, best_steps=None)) == price.NOTHING


def test_the_update_is_not_counted_as_solving(found):
    assert len(price.solving(found.prices)) == 4 * 2 * 2 + 2 * 2  # and the new deck, for two kinds
    assert (
        found.prices["one_step"]["every_move"]["leduc-5"].long
        > 1
        > max(one.long for one in price.solving(found.prices))
    )


def test_a_new_deck_has_a_price_for_the_two_kinds_that_were_run_there(found):
    has = {
        kind for kind, by_timing in found.prices.items() if "leduc-14" in by_timing["every_move"]
    }
    assert has == {"simple", "resolving"}
    row = next(
        line
        for line in "\n".join(price.report(found)).splitlines()
        if line.startswith("| Leduc, 14 ranks")
    )
    assert row.count(price.NOT_RUN) == 5  # two safe kinds with two timings, and the update


TRAINING = {"leduc-3": 5.9, "leduc-5": 9.3, "goofspiel-4": 4.8, "liars_dice-3": 13.2}


def test_long_thinking_can_pay_for_some_hands_of_a_strong_bot(found):
    strong = price.strong_price("leduc-5", "max_margin", "every_move")
    assert strong.low > found.prices["max_margin"]["every_move"]["leduc-5"].long
    most, where = price.dearest(found)
    assert most.centre >= strong.centre and ", " in where
    assert price.strong_price("leduc-5", "simple", "every_move") is None  # makes it far worse


def test_the_page_knows_its_most_hands():
    hands = price.most_on_the_page()
    assert 1 < hands < 3


def test_the_words_change_if_long_solves_ever_pay(found):
    assert "do not pay for even one hand" in "\n".join(price.report(found))
    prices = found.prices
    dear = prices["simple"]["once"]["leduc-5"]._replace(long=1.5)
    changed = {**prices, "simple": {**prices["simple"], "once": {"leduc-5": dear}}}
    with pytest.raises(ValueError, match="other words"):
        price.report(found._replace(prices=changed))


def test_the_report_says_how_little_training_a_weak_bot_has():
    words = price.training_words(TRAINING)
    assert "5 to 13 passes in all 4 games (6 to 9 in Leduc, 13 to 13 in Liar's Dice" in words


def test_a_weak_bot_in_the_new_decks_is_like_the_known_ones(monkeypatch):
    monkeypatch.setattr(price, "games", lambda: ["leduc-13", "leduc-14"])
    known, new = price.training_of_weak_bots().values()
    assert known == pytest.approx(new, rel=0.2)
