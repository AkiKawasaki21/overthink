"""Checks of the results files: which must exist, and what counts as complete."""

import copy

import pytest

from overthink.measures import STRONG_SHARE, average, bot_at
from overthink.runs import Run, expected_runs, read_curves, run_problem
from tests.made_up import PLAN, results

FULL = Run("leduc-3", "full", "simple")
SAMPLED = Run("leduc-3", "sampled", "simple")


def test_expected_runs_cover_every_kind_and_respect_the_lock():
    open_runs = expected_runs(PLAN, "open")
    locked = expected_runs(PLAN, "locked")
    assert len(open_runs) == (4 + 3 + 1 + 1) * 4  # games times kinds of thinking
    assert {run.folder for run in locked} == {"leduc-20", "liars_dice-6", "goofspiel-5"}
    assert {run.folder for run in open_runs}.isdisjoint(run.folder for run in locked)


def test_complete_files_have_no_problem():
    for run in expected_runs(PLAN, "open"):
        assert run_problem(results(run), run, PLAN) is None


def test_the_even_start_is_kept_out_of_the_averages():
    content = results(FULL)
    assert content["seeds"] == [0, 1, 2, 3]
    curves = read_curves(content, "once")
    assert [c.trained for c in curves] == [tuple(row) for row in content["loss_trained"][1:]]
    assert curves[0].budgets == (32, 1024, 4096)


def changed(content, **changes):
    return {**copy.deepcopy(content), **changes}


SPOILED = {
    "no seeds": {"seeds": []},
    "a repeated seed": {"seeds": [0, 1, 1]},
    "too few seeds besides the even start": {"seeds": [0, 1]},
    "a missing budget": {"budgets": [32, 4096]},
    "no long budget": {"budgets": [32, 1024]},
    "no levels": {"levels": []},
    "levels that do not rise": {"levels": [20, 10]},
    "a loss that is missing": {"loss_trained": [[None, 0.5]] * 3},
    "a loss that is negative": {"loss_trained": [[-0.5, 0.5]] * 3},
    "a seed without results": {"loss_trained": [[1.0, 0.5]] * 2},
    "another game's results": {"game": "leduc-4"},
    "another kind of training": {"training": "full"},
    "another kind of thinking": {"thinking": "resolving"},
    "a missing timing": {"timings": {}},
}


@pytest.mark.parametrize("fault", SPOILED)
def test_broken_files_are_caught(fault):
    assert run_problem(results(SAMPLED), SAMPLED, PLAN) is None
    spoiled = changed(results(SAMPLED), **SPOILED[fault])
    assert run_problem(spoiled, SAMPLED, PLAN) is not None


@pytest.mark.parametrize("field", ["loss", "positions_per_hand"])
@pytest.mark.parametrize("bad", [None, float("nan"), -1.0, "0.5"])
def test_every_planned_budget_needs_a_real_number(field, bad):
    content = results(SAMPLED)
    content["timings"]["every_move"][field][0][0] = [bad, 0.5, 0.5]
    assert run_problem(content, SAMPLED, PLAN) is not None


def test_seeds_must_really_differ():
    content = results(FULL)
    content["loss_trained"] = [content["loss_trained"][0]] * len(content["seeds"])
    assert "same" in run_problem(content, FULL, PLAN)


def test_a_trained_bot_never_loses_nothing():
    content = results(SAMPLED)
    content["loss_trained"][1][0] = 0.0
    assert run_problem(content, SAMPLED, PLAN) is not None


def test_thinking_is_never_free():
    content = results(SAMPLED)
    content["timings"]["once"]["positions_per_hand"][0][0][0] = 0.0
    assert run_problem(content, SAMPLED, PLAN) is not None


def test_every_file_says_which_solver_made_it():
    assert run_problem(changed(results(SAMPLED), solver=""), SAMPLED, PLAN) is not None


def test_full_training_must_use_the_planned_levels():
    content = results(FULL)
    shifted = changed(content, levels=[level + 1 for level in content["levels"]])
    assert run_problem(shifted, FULL, PLAN) is not None


def without_long_runs(content, levels):
    for seed in content["timings"]["once"]["loss"]:
        for level in levels:
            seed[level][-1] = None
    return content


def test_the_long_budget_is_only_needed_around_the_strong_bot():
    content = results(FULL)
    strong = bot_at(average(read_curves(content, "once")), STRONG_SHARE)
    after = next(i for i, level in enumerate(content["levels"]) if level >= strong.training)
    others = [i for i in range(len(content["levels"])) if i not in (after - 1, after)]
    assert run_problem(without_long_runs(content, others), FULL, PLAN) is None
    problem = run_problem(without_long_runs(content, [after]), FULL, PLAN)
    assert problem is not None and "long budget" in problem


def test_a_long_run_cannot_be_nonsense():
    content = results(FULL)
    content["timings"]["once"]["loss"][0][0][-1] = float("inf")
    assert run_problem(content, FULL, PLAN) is not None
