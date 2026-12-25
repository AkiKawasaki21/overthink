"""Checks that locked games cannot be trained or thought about too early."""

import numpy as np
import pytest

from overthink import locks
from overthink.leduc import make_leduc
from overthink.resolving import think_resolving
from overthink.score import loss_per_hand
from overthink.solver import start_training, uniform_strategy
from overthink.thinking import think_every_move, think_simple
from tests.repos import commit, git


@pytest.fixture
def opened(monkeypatch):
    """Choose whether the locked games count as open."""
    return lambda is_open: monkeypatch.setattr(locks, "locked_games_are_open", lambda: is_open)


def test_locked_games_come_from_the_plan():
    assert locks.is_locked("leduc", 20)
    assert locks.is_locked("liars_dice", 6)
    assert locks.is_locked("goofspiel", 5)
    assert not locks.is_locked("leduc", 16)


def test_training_and_thinking_on_a_locked_game_are_refused(opened):
    opened(False)
    game = make_leduc(20)
    random_play = uniform_strategy(game)
    with pytest.raises(locks.LockedGameError):
        start_training(game)
    with pytest.raises(locks.LockedGameError):
        think_simple(game, random_play, [1])
    with pytest.raises(locks.LockedGameError):
        think_every_move(game, [random_play], 1)
    with pytest.raises(locks.LockedGameError):
        think_resolving(game, [random_play], [1])


def test_random_play_may_still_be_scored_on_a_locked_game(opened):
    opened(False)
    game = make_leduc(20)
    assert loss_per_hand(game, uniform_strategy(game)) > 0


def test_an_open_lock_allows_training(opened):
    opened(True)
    assert np.all(start_training(make_leduc(20)).regrets.round1[0] == 0)


def test_this_repository_refuses_until_the_author_has_tagged_it():
    if locks.opening_is_approved():
        pytest.skip("the author has opened the locked games")
    with pytest.raises(locks.LockedGameError):
        start_training(make_leduc(20))


def test_a_copy_on_another_local_branch_is_not_on_github(repo):
    commit(repo, "PREDICTION.md", "20 ranks: 2.1")
    git(repo, "tag", locks.UNLOCK_TAG)
    git(repo, "checkout", "-b", "work")
    git(repo, "branch", "-u", "main")
    assert not locks.prediction_is_public(repo)
    assert not locks.locked_games_are_open(repo)


def approve(repo, *more):
    git(repo, "tag", *more, locks.UNLOCK_TAG)


def test_a_public_prediction_alone_does_not_open_the_locked_games(pushed_repo):
    commit(pushed_repo, "PREDICTION.md", "20 ranks: 2.1")
    git(pushed_repo, "push", "-u", "origin", "main")
    assert locks.prediction_is_public(pushed_repo)
    assert not locks.locked_games_are_open(pushed_repo)
    approve(pushed_repo)
    assert locks.locked_games_are_open(pushed_repo)


def test_a_tag_alone_does_not_open_the_locked_games(pushed_repo):
    commit(pushed_repo, "README.md")
    approve(pushed_repo)
    assert not locks.locked_games_are_open(pushed_repo)
    commit(pushed_repo, "PREDICTION.md", "20 ranks: 2.1")
    git(pushed_repo, "push", "-u", "origin", "main")
    assert not locks.locked_games_are_open(pushed_repo)  # approved before it was written


def test_approval_only_counts_for_the_prediction_that_was_approved(pushed_repo):
    commit(pushed_repo, "PREDICTION.md", "20 ranks: 2.1")
    approve(pushed_repo)
    commit(pushed_repo, "PREDICTION.md", "20 ranks: 1.9")
    git(pushed_repo, "push", "-u", "origin", "main")
    assert not locks.locked_games_are_open(pushed_repo)


def test_a_branch_with_the_tags_name_opens_nothing(pushed_repo):
    commit(pushed_repo, "PREDICTION.md", "20 ranks: 2.1")
    git(pushed_repo, "push", "-u", "origin", "main")
    git(pushed_repo, "branch", locks.UNLOCK_TAG)
    assert not locks.locked_games_are_open(pushed_repo)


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
