"""Checks of the script that proves a stage is done."""

import json
from pathlib import Path

import pytest

from overthink import locks, proof
from overthink.runs import expected_runs
from tests.made_up import PLAN, made_up_prediction, results
from tests.repos import commit, git


def save(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content))


def save_all(folder, status="open"):
    runs = expected_runs(PLAN, status)
    for run in runs:
        save(folder / run.path, results(run))
    return runs


def test_complete_runs_pass(tmp_path):
    save_all(tmp_path)
    check = proof.check_runs(tmp_path, PLAN, "open")
    assert check.passed, check.detail


def test_a_file_with_another_runs_results_is_caught(tmp_path):
    first, second, *_ = save_all(tmp_path)
    save(tmp_path / first.path, results(second))
    assert not proof.check_runs(tmp_path, PLAN, "open").passed


OTHER_BOTS = {
    "loss_trained": lambda rows: [[x * 1.01 for x in row] for row in rows],
    "solver": lambda _: "an older one",
    "random_play_loss": lambda loss: loss * 1.01,  # this decides which bots are weak or strong
    "positions_per_level": lambda positions: positions + 1,
    "levels": lambda levels: [2 * level for level in levels],
}


@pytest.mark.parametrize("field", OTHER_BOTS)
def test_every_kind_of_thinking_must_use_the_same_bots_and_solver(tmp_path, field):
    runs = [run for run in save_all(tmp_path) if run.training == "sampled"]
    content = results(runs[1])
    content[field] = OTHER_BOTS[field](content[field])
    save(tmp_path / runs[1].path, content)
    check = proof.check_runs(tmp_path, PLAN, "open")
    assert not check.passed and "other trained bots" in check.detail


def test_unreadable_files_fail_without_crashing(tmp_path):
    runs = save_all(tmp_path)
    (tmp_path / runs[0].path).write_text('{"game": "leduc-3", ')
    assert not proof.check_runs(tmp_path, PLAN, "open").passed
    save(tmp_path / runs[0].path, {"game": "leduc-3"})
    assert not proof.check_runs(tmp_path, PLAN, "open").passed


def test_missing_runs_are_counted(tmp_path):
    check = proof.check_runs(tmp_path, PLAN, "open")
    assert not check.passed
    assert "36 of 36" in check.detail


@pytest.mark.parametrize("hiding_place", ["runs/leduc-20/a.json", "tmp/leduc-20.json"])
def test_locked_results_are_noticed_anywhere(tmp_path, hiding_place):
    save(tmp_path / "game_sizes.json", {"size": 20})
    assert proof.check_locked_untouched(tmp_path, PLAN).passed
    save(tmp_path / hiding_place, {"loss": 1.0})
    assert not proof.check_locked_untouched(tmp_path, PLAN).passed


def test_prediction_must_be_committed_before_the_locked_run(repo):
    commit(repo, "PREDICTION.md")
    commit(repo, "results/runs/leduc-20/full-simple.json")
    assert proof.check_prediction_first(repo, PLAN).passed


def test_prediction_after_the_locked_run_fails(repo):
    commit(repo, "results/runs/leduc-20/full-simple.json")
    commit(repo, "PREDICTION.md")
    assert not proof.check_prediction_first(repo, PLAN).passed


def test_prediction_in_the_same_commit_fails(repo):
    (repo / "PREDICTION.md").write_text("x")
    commit(repo, "results/runs/leduc-20/full-simple.json")
    assert not proof.check_prediction_first(repo, PLAN).passed


def test_editing_the_prediction_after_unlocking_fails(repo):
    commit(repo, "PREDICTION.md")
    commit(repo, "results/runs/leduc-20/full-simple.json")
    commit(repo, "PREDICTION.md", "changed my mind")
    assert not proof.check_prediction_first(repo, PLAN).passed


def test_a_changed_plan_or_proof_is_noticed(repo):
    for name in proof.FROZEN:
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text("as approved")
    commit(repo, "other file")
    assert not proof.check_plan_frozen(repo).passed  # nobody has approved it yet
    git(repo, "tag", proof.APPROVED_TAG)
    commit(repo, "other file", "may change")
    assert proof.check_plan_frozen(repo).passed
    for name in proof.FROZEN:
        (repo / name).write_text("easier pass marks")
        assert not proof.check_plan_frozen(repo).passed, name
        (repo / name).write_text("as approved")
    assert proof.check_plan_frozen(repo).passed


def test_every_frozen_file_exists():
    root = Path(__file__).resolve().parent.parent
    assert [name for name in proof.FROZEN if not (root / name).exists()] == []


def test_an_empty_prediction_fails(repo):
    commit(repo, "PREDICTION.md", " ")
    commit(repo, "results/runs/leduc-20/full-simple.json")
    assert not proof.check_prediction_first(repo, PLAN).passed


def test_co_author_lines_are_noticed(repo):
    commit(repo, "a", message="docs: say that co-authored-by lines are not used")
    assert proof.check_no_co_authors(repo).passed
    commit(repo, "b", message="feat: bad\n\nCo-Authored-By: someone <x@example.com>")
    assert not proof.check_no_co_authors(repo).passed


def test_uncommitted_or_unpushed_work_is_noticed(repo):
    commit(repo, "a")
    assert not proof.check_pushed(repo).passed


def test_answers_are_worked_out_from_the_results(tmp_path):
    save_all(tmp_path, "open")
    early = proof.check_open_answers(PLAN, tmp_path)
    assert early.passed, early.detail
    save_all(tmp_path, "locked")
    text = "```json\n" + json.dumps(made_up_prediction()) + "\n```"
    check = proof.check_answers(PLAN, tmp_path, text)
    assert check.passed, check.detail
    for found in (early, check):
        assert "once: 1 yes" in found.detail and "every move: 1 yes" in found.detail
    assert "6 " in check.detail and "6 " not in early.detail


def test_answers_without_results_or_prediction_fail(tmp_path):
    assert not proof.check_open_answers(PLAN, tmp_path).passed
    save_all(tmp_path, "open")
    save_all(tmp_path, "locked")
    assert not proof.check_answers(PLAN, tmp_path, "").passed
    assert not proof.check_answers(PLAN, tmp_path, "```json\n{}\n```").passed


def test_solver_checks_must_cover_the_list_and_agree():
    rows = [
        {"game": game, "method": method, "difference": 0.0 if method == proof.REFUSES else 1e-10}
        for game, method in proof.REQUIRED_SOLVER_CHECKS
    ]
    assert proof.check_solver(rows).passed
    assert not proof.check_solver(rows[1:]).passed
    for wrong in (0.1, -0.1, None, float("nan")):
        assert not proof.check_solver([{**rows[0], "difference": wrong}, *rows[1:]]).passed


def test_results_must_come_from_the_solver_that_was_checked(tmp_path):
    save_all(tmp_path)
    assert proof.check_one_solver(tmp_path, [{"solver": "made up"}]).passed
    assert not proof.check_one_solver(tmp_path, [{"solver": "newer"}]).passed
    assert not proof.check_one_solver(tmp_path, [{"solver": "made up"}, {}]).passed
    assert not proof.check_one_solver(tmp_path, []).passed


def test_a_results_file_cannot_set_its_own_limit():
    rows = [
        {"game": game, "method": method, "difference": 5.0, "limit": 1e9}
        for game, method in proof.REQUIRED_SOLVER_CHECKS
    ]
    assert not proof.check_solver(rows).passed


def test_the_solver_must_be_seen_to_refuse_locked_games():
    rows = [
        {"game": game, "method": method, "difference": 0.0}
        for game, method in proof.REQUIRED_SOLVER_CHECKS
    ]
    refusals = [i for i, row in enumerate(rows) if row["method"] == proof.REFUSES]
    assert {rows[i]["game"] for i in refusals} == {"leduc-20", "liars_dice-6", "goofspiel-5"}
    rows[refusals[0]]["difference"] = 1.0  # it ran
    assert not proof.check_solver(rows).passed


def test_safe_kinds_may_lower_the_loss_but_not_raise_it():
    rows = [
        {"game": game, "method": method, "difference": 0.0}
        for game, method in proof.REQUIRED_SOLVER_CHECKS
    ]
    safe = [i for i, row in enumerate(rows) if row["method"] in proof.SAFE]
    assert len(safe) == 2 * 3  # two kinds in three games
    for place in safe:
        rows[place]["difference"] = -0.3
        assert proof.check_solver(rows).passed
        rows[place]["difference"] = 0.001
        assert not proof.check_solver(rows).passed
        rows[place]["difference"] = 0.0


def test_training_and_both_ways_of_thinking_are_checked_apart():
    checked = {method for game, method in proof.REQUIRED_SOLVER_CHECKS if game == "leduc-13"}
    assert checked == {
        "openspiel",
        "linear programming",
        "python training",
        "python thinking once",
        "python thinking every move",
        "cost of thinking",
    }
    assert set(proof.LIMITS) == {method for _, method in proof.REQUIRED_SOLVER_CHECKS}


def test_summary_says_ready_only_when_everything_passes():
    good, bad = proof.Check("a", True, "fine"), proof.Check("b", False, "broken")
    assert proof.summary([good], "STOP 2").endswith("\nREADY FOR STOP 2")
    assert proof.summary([good], "THE PREDICTION CHECK").endswith(
        "\nREADY FOR THE PREDICTION CHECK"
    )
    assert proof.summary([good, bad], "STOP 2").endswith("NOT READY FOR STOP 2: 1 check failed")


UNLOCK = locks.UNLOCK_TAG
LOCKED_RESULT = "results/runs/leduc-20/full-simple.json"


def test_the_locked_games_are_closed_until_the_tag_exists_anywhere(pushed_repo):
    commit(pushed_repo, "PREDICTION.md")
    assert proof.check_still_closed(pushed_repo).passed
    git(pushed_repo, "tag", UNLOCK)
    assert not proof.check_still_closed(pushed_repo).passed
    git(pushed_repo, "push", "origin", UNLOCK)
    git(pushed_repo, "tag", "-d", UNLOCK)
    assert not proof.check_still_closed(pushed_repo).passed  # it is still on GitHub


def test_opening_must_be_approved_before_the_first_locked_result(repo):
    commit(repo, "PREDICTION.md")
    assert not proof.check_opening_approved(repo, PLAN).passed
    git(repo, "tag", UNLOCK)
    commit(repo, LOCKED_RESULT)
    assert proof.check_opening_approved(repo, PLAN).passed


def test_approval_after_the_first_locked_result_fails(repo):
    commit(repo, "PREDICTION.md")
    commit(repo, LOCKED_RESULT)
    git(repo, "tag", UNLOCK)
    assert not proof.check_opening_approved(repo, PLAN).passed


def test_approval_of_another_prediction_fails(repo):
    commit(repo, "PREDICTION.md", "first guess")
    git(repo, "tag", UNLOCK)
    commit(repo, "PREDICTION.md", "second guess")
    commit(repo, LOCKED_RESULT)
    assert not proof.check_opening_approved(repo, PLAN).passed


def test_the_prediction_must_be_public_and_complete(pushed_repo):
    commit(pushed_repo, "PREDICTION.md", "about 2")
    git(pushed_repo, "push", "-u", "origin", "main")
    assert not proof.check_prediction_ready(pushed_repo, PLAN).passed
    text = "```json\n" + json.dumps(made_up_prediction()) + "\n```"
    commit(pushed_repo, "PREDICTION.md", text)
    assert not proof.check_prediction_ready(pushed_repo, PLAN).passed  # not on GitHub yet
    git(pushed_repo, "push")
    check = proof.check_prediction_ready(pushed_repo, PLAN)
    assert check.passed, check.detail


def test_a_tag_must_be_the_same_on_github(pushed_repo):
    repo = pushed_repo
    commit(repo, "a")
    git(repo, "tag", "ok")
    assert not proof.check_tag_on_github(repo, "ok").passed
    git(repo, "push", "origin", "ok")
    assert proof.check_tag_on_github(repo, "ok").passed
    commit(repo, "b")
    git(repo, "tag", "-f", "ok")
    assert not proof.check_tag_on_github(repo, "ok").passed
