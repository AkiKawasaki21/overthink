"""Checks of the search for the decisions where long thinking does its harm."""

import numpy as np
import pytest

from overthink import last_call
from overthink.guesses import TooEarlyError
from overthink.intervals import Interval
from overthink.last_call import KEPT, LAST_CALL, LEVELS
from overthink.leduc import make_leduc
from overthink.leduc_layout import from_fast
from overthink.locks import ROOT
from overthink.runs import RUNS, Run, load_curves
from overthink.sweep import open_game
from scripts import last_call as script


@pytest.fixture(scope="module")
def starts():
    return [last_call.run_start(3, seed) for seed in (1, 2, 3)]


def test_thinking_without_kept_answers_gives_the_planned_runs(starts):
    saved = load_curves(ROOT / RUNS, Run("leduc-3", "full", "simple"), "every_move")
    for start, curves in zip(starts, saved[:3], strict=True):
        assert start.trained == pytest.approx(curves.trained[: len(LEVELS)], rel=1e-9)
        for level, losses in enumerate(start.thinking["nowhere"]):
            planned = [curves.thinking[level][curves.budgets.index(s)] for s in last_call.STEPS]
            assert losses == pytest.approx(planned, rel=1e-9)


def test_only_the_named_places_keep_the_old_answer():
    game, leduc = open_game("leduc", 3), make_leduc(3)
    old = from_fast(leduc, game.train([4])[0])
    new = from_fast(leduc, game.random_play())
    kept = last_call.keep_old(old, new, KEPT[LAST_CALL])
    for place in range(6):
        source = old if place in (4, 5) else new
        assert np.array_equal(kept.round2[place], source.round2[place])
    assert all(np.array_equal(a, b) for a, b in zip(kept.round1, new.round1, strict=True))


def test_keeping_every_answer_undoes_the_thinking(starts):
    game, leduc = open_game("leduc", 3), make_leduc(3)
    flat = game.train([8])[0]
    old = from_fast(leduc, flat)
    plan = from_fast(leduc, game.think(flat, "simple", "every_move", [16]).strategies[0])
    everywhere = last_call.keep_old(old, plan, range(6))
    assert all(np.array_equal(a, b) for a, b in zip(everywhere.round2, old.round2, strict=True))


def test_the_weak_bot_is_read_for_every_way_of_keeping_answers(starts):
    found = last_call.weak_bot(last_call.groups(3, starts))
    assert set(found) == set(KEPT)
    kept, plain = found[LAST_CALL][1024], found["nowhere"][1024]
    assert kept is not None and plain is not None and kept.centre < plain.centre


def test_a_new_deck_needs_its_guess_on_github(monkeypatch):
    monkeypatch.setattr(last_call, "require_pushed", lambda ranks: None)
    monkeypatch.setattr(last_call, "changed_since", lambda *_: [last_call.GUESS])
    with pytest.raises(TooEarlyError, match=last_call.GUESS):
        last_call.run_start(14, 1)
    monkeypatch.setattr(last_call, "changed_since", lambda *_: pytest.fail("not a new deck"))
    last_call.require_guess(16)


def test_the_guess_is_right_only_if_thinking_helps_again():
    def deck(ratio):
        return {LAST_CALL: {1024: ratio}}

    assert last_call.harm_is_gone(deck(Interval(0.9, 0.8, 1.1)))
    assert not last_call.harm_is_gone(deck(Interval(1.1, 0.8, 1.3)))
    assert not last_call.harm_is_gone(deck(None))


def test_the_words_count_decks(starts):
    text = script.guess_words({3: starts})
    assert "in 1 of 1 decks" in text or "in 0 of 1 decks" in text
    assert "14, 15, 17, 18 and 19 ranks" in text and "at least 90% of the decks" in text
