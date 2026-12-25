"""Checks that the fast solver keeps the locked games closed by itself."""

import json

import pytest

from overthink import fast as fast_module
from overthink import locks
from overthink.fast import KINDS, TIMINGS, FastGame
from tests.repos import commit, git

PLAN = json.loads((locks.ROOT / "plan.json").read_text())
LOCKED = [(family, size) for family, setup in PLAN["games"].items() for size in setup["locked"]]
OPEN = [(family, size) for family, setup in PLAN["games"].items() for size in setup["open"]]
not_approved_yet = pytest.mark.skipif(
    locks.opening_is_approved(), reason="the author has opened the locked games"
)


@pytest.mark.parametrize(("family", "size"), OPEN)
def test_open_games_are_never_refused(family, size):
    assert not FastGame(family, size).refuses


@not_approved_yet
@pytest.mark.parametrize(("family", "size"), LOCKED)
def test_locked_games_are_refused_even_if_python_forgets_to_ask(family, size, monkeypatch):
    monkeypatch.setattr(fast_module, "require_open", lambda family, size: None)
    game = FastGame(family, size)
    assert game.refuses  # so nothing below can really run
    random_play = game.random_play()
    attempts = [
        lambda: game.train([1]),
        lambda: game.train_sampled(1, [1]),
        lambda: game.train_network(1, [1]),
        lambda: game.one_step(random_play, [1]),
        *(
            lambda kind=kind, timing=timing: game.think(random_play, kind, timing, [1])
            for kind in KINDS
            for timing in TIMINGS
        ),
    ]
    for attempt in attempts:
        with pytest.raises(locks.LockedGameError):
            attempt()


@not_approved_yet
def test_python_asks_first(monkeypatch):
    monkeypatch.setattr(fast_module, "_call", lambda *_: pytest.fail("the C++ was called"))
    game = FastGame.__new__(FastGame)
    game.family, game.size, game.strategy_size, game._solver = "leduc", 20, 1, None
    with pytest.raises(locks.LockedGameError):
        game.train([1])


@pytest.mark.parametrize(("family", "size"), LOCKED)
def test_random_play_may_be_scored_on_locked_games(family, size):
    game = FastGame(family, size)
    assert game.loss(game.random_play()) > 0


def test_only_the_approved_prediction_on_github_opens_them(pushed_repo):
    def refuses() -> bool:
        return FastGame("goofspiel", 5, pushed_repo).refuses

    commit(pushed_repo, "PREDICTION.md", "5 cards: 1.5")
    assert refuses()
    git(pushed_repo, "push", "-u", "origin", "main")
    assert refuses()  # no approval
    git(pushed_repo, "tag", locks.UNLOCK_TAG)
    assert not refuses()
    (pushed_repo / "PREDICTION.md").write_text("5 cards: 1.6")
    assert refuses()  # changed after the approval
    commit(pushed_repo, "PREDICTION.md", "5 cards: 1.6")
    git(pushed_repo, "push")
    assert refuses()  # not the one that was approved


def test_a_copy_on_another_local_branch_opens_nothing(repo):
    commit(repo, "PREDICTION.md", "5 cards: 1.5")
    git(repo, "tag", locks.UNLOCK_TAG)
    git(repo, "checkout", "-b", "work")
    git(repo, "branch", "-u", "main")
    assert FastGame("goofspiel", 5, repo).refuses
