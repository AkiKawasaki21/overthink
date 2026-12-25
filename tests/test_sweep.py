"""Checks of the code that runs the experiments, on a tiny plan."""

import json

import numpy as np
import pytest

from overthink import sweep as sweep_module
from overthink.fast import SAMPLED, FastGame
from overthink.leduc import make_leduc
from overthink.measures import WEAK_SHARE
from overthink.runs import run_problem
from overthink.score import loss_per_hand
from overthink.solver import average_strategy, start_training
from overthink.solver import train as python_train
from overthink.sweep import (
    WALKS_PER_PASS,
    Group,
    Sweep,
    check_settings,
    first_regrets,
    groups,
    join,
    levels_near,
    long_places,
    open_game,
    seeds_of,
    think_and_save,
    tidy,
    train_and_save,
)

TINY_PLAN = {
    "games": {
        "leduc": {"open": [3], "scored": [], "locked": [20]},
        "goofspiel": {"open": [4], "scored": [4], "locked": [5]},
    },
    "training": {
        "full": {
            "seeds": 3,
            "levels": [1, 8, 64, 256, 512],
            "sizes": {"leduc": [3, 20], "goofspiel": [4, 5]},
        },
        "sampled": {
            "seeds": 2,
            "min_levels": 3,
            "levels_double": True,
            "sizes": {"leduc": [3]},
        },
        "network": {"seeds": 2, "min_levels": 2, "sizes": {"goofspiel": [4]}},
    },
    "thinking": {
        "simple": ["once", "every_move"],
        "resolving": ["once", "every_move"],
        "one_step": ["every_move"],
    },
    "budgets": [1, 4],
    "long_budget": 16,
}


@pytest.fixture
def tiny(tmp_path, monkeypatch):
    monkeypatch.setattr(sweep_module, "SAMPLED_LEVELS", [1, 2, 4])
    monkeypatch.setattr(sweep_module, "NETWORK_LEVELS", [20_000, 40_000])
    return Sweep(TINY_PLAN, tmp_path / "pieces", tmp_path / "runs")


def run(sweep, group, kind):
    for seed in seeds_of(sweep.plan, group.training):
        train_and_save(sweep, group, seed)
    long = long_places(sweep, group)
    for seed in seeds_of(sweep.plan, group.training):
        think_and_save(sweep, group, seed, kind, long)
    return json.loads(join(sweep, group, kind).read_text())


def test_locked_games_are_only_listed_when_asked_for():
    assert Group("leduc", 20, "full") not in groups(TINY_PLAN, "open")
    assert groups(TINY_PLAN, "locked") == [
        Group("leduc", 20, "full"),
        Group("goofspiel", 5, "full"),
    ]
    assert len(groups(TINY_PLAN, "open")) == 4


@pytest.mark.parametrize("group", groups(TINY_PLAN, "open"), ids=lambda g: f"{g.game}-{g.training}")
@pytest.mark.parametrize("kind", list(TINY_PLAN["thinking"]))
def test_every_group_ends_in_a_complete_results_file(tiny, group, kind):
    content = run(tiny, group, kind)
    named = sweep_module.Run(group.game, group.training, kind)
    assert run_problem(content, named, TINY_PLAN) is None
    assert content["solver"] == sweep_module.built_version()
    per_hand = content["timings"]["every_move"]["positions_per_hand"]
    assert np.all(np.diff([row[:2] for seed in per_hand for row in seed]) > 0)


def test_bots_near_the_strong_point_get_the_long_budget(tiny):
    content = run(tiny, Group("leduc", 3, "full"), "simple")
    typical = np.exp(np.log(np.array(content["loss_trained"][1:])).mean(axis=0))
    strong = int(np.argmax(typical <= 0.001 * content["random_play_loss"]))
    assert strong >= 2
    for table in content["timings"].values():
        for seed in table["loss"]:
            assert seed[0][-1] is None
            assert seed[strong][-1] is not None and seed[strong - 1][-1] is not None


def test_leduc_starts_are_those_of_the_pilots():
    game, fast = make_leduc(3), FastGame("leduc", 3)
    ours = fast.loss(fast.train([12], first_regrets(fast, 5))[0])
    pilots = average_strategy(python_train(game, start_training(game, 5), 12))
    assert ours == pytest.approx(loss_per_hand(game, pilots), abs=1e-12)
    assert first_regrets(fast, 0) is None


def test_finished_pieces_are_not_run_again(tiny, monkeypatch):
    group = Group("leduc", 3, "sampled")
    first = run(tiny, group, "simple")
    monkeypatch.setattr(sweep_module, "train", lambda *_: pytest.fail("trained again"))
    monkeypatch.setattr(sweep_module, "think", lambda *_: pytest.fail("thought again"))
    assert run(tiny, group, "simple") == first


def test_pieces_made_with_other_settings_are_not_reused(tiny, monkeypatch):
    check_settings(tiny)
    check_settings(tiny)
    monkeypatch.setattr(sweep_module, "NETWORK_LEVELS", [20_000, 80_000])
    with pytest.raises(ValueError, match="other settings"):
        check_settings(tiny)


def test_levels_near_covers_every_seed_that_may_be_left_out():
    steady = [8.0, 4.0, 2.0, 1.0, 0.5, 0.25]
    assert levels_near([steady, steady], 1.0) == [2, 3]
    late = [8.0, 8.0, 8.0, 8.0, 4.0, 0.9]  # without the steady seed the point moves here
    both = levels_near([steady, late], 1.0)
    assert set(both) >= {2, 3, 4, 5}
    assert levels_near([steady, steady], 0.01) == []


def test_incomplete_results_are_refused(tiny, monkeypatch):
    group = Group("leduc", 3, "full")
    monkeypatch.setattr(sweep_module, "long_places", lambda *_: [])
    for seed in seeds_of(TINY_PLAN, "full"):
        train_and_save(tiny, group, seed)
        think_and_save(tiny, group, seed, "simple", [])
    with pytest.raises(ValueError, match="long budget"):
        join(tiny, group, "simple")


def test_tidy_rounds_numbers_and_keeps_gaps():
    assert tidy({"a": [1.23456789012345, None], "b": 3}) == {"a": [1.23456789, None], "b": 3}


def test_sampled_training_is_measured_before_the_first_full_pass():
    """In big decks a bot is better than weak after one pass, so measuring must start earlier."""
    assert sweep_module.SAMPLED_LEVELS[:4] == [0.125, 0.25, 0.5, 1.0]
    game = open_game("leduc", 13)
    pass_cost = WALKS_PER_PASS * game.positions
    strategies, *_ = game.train_sampled(1, [0.125 * pass_cost, pass_cost], SAMPLED)
    early, late = (game.loss(strategy) / game.loss(game.random_play()) for strategy in strategies)
    assert late < WEAK_SHARE < early


def test_more_measurements_do_not_change_sampled_training():
    game = open_game("leduc", 3)
    few, *_ = game.train_sampled(1, [4000.0, 8000.0], SAMPLED)
    more, *_ = game.train_sampled(1, [500.0, 1000.0, 2000.0, 4000.0, 8000.0], SAMPLED)
    np.testing.assert_array_equal(few, more[-2:])
