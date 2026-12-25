"""Checks that locked games cannot be trained or thought about too early."""

import numpy as np
import pytest

from overthink import locks
from overthink.leduc import make_leduc
from overthink.score import loss_per_hand
from overthink.solver import start_training, uniform_strategy
from overthink.thinking import think_every_move, think_simple
from tests.repos import commit, git


@pytest.fixture
def prediction(monkeypatch):
    """Choose whether the prediction counts as public."""
    return lambda public: monkeypatch.setattr(locks, "prediction_is_public", lambda: public)


def test_locked_games_come_from_the_plan():
    assert locks.is_locked("leduc", 20)
    assert locks.is_locked("liars_dice", 6)
    assert locks.is_locked("goofspiel", 5)
    assert not locks.is_locked("leduc", 16)


def test_training_and_thinking_on_a_locked_game_are_refused(prediction):
    prediction(False)
    game = make_leduc(20)
    random_play = uniform_strategy(game)
    with pytest.raises(locks.LockedGameError):
        start_training(game)
    with pytest.raises(locks.LockedGameError):
        think_simple(game, random_play, [1])
    with pytest.raises(locks.LockedGameError):
        think_every_move(game, [random_play], 1)


def test_random_play_may_still_be_scored_on_a_locked_game(prediction):
    prediction(False)
    game = make_leduc(20)
    assert loss_per_hand(game, uniform_strategy(game)) > 0


def test_the_lock_opens_once_the_prediction_is_public(prediction):
    prediction(True)
    assert np.all(start_training(make_leduc(20)).regrets.round1[0] == 0)


def test_the_prediction_must_be_pushed_and_unchanged(pushed_repo):
    assert not locks.prediction_is_public(pushed_repo)
    commit(pushed_repo, "PREDICTION.md", "20 ranks: 2.1")
    assert not locks.prediction_is_public(pushed_repo)
    git(pushed_repo, "push", "-u", "origin", "main")
    assert locks.prediction_is_public(pushed_repo)
    (pushed_repo / "PREDICTION.md").write_text("20 ranks: 1.9")
    assert not locks.prediction_is_public(pushed_repo)


def test_an_empty_prediction_opens_nothing(pushed_repo):
    commit(pushed_repo, "PREDICTION.md", " ")
    git(pushed_repo, "push", "-u", "origin", "main")
    assert not locks.prediction_is_public(pushed_repo)
