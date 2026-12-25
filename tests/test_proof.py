"""Checks of the script that proves a stage is done."""

import json
import subprocess

import pytest

from overthink import proof

PLAN = {
    "games": {"leduc": {"open": [3, 5], "locked": [20]}, "goofspiel": {"open": [4], "locked": [5]}},
    "training": {
        "full": {
            "seeds": 1,
            "levels": [1, 4, 16],
            "sizes": {"leduc": [3, 5, 20], "goofspiel": [4, 5]},
        },
        "sampled": {"seeds": 2, "min_levels": 2, "sizes": {"leduc": [3, 20]}},
    },
    "thinking": ["simple", "resolving"],
    "extra_thinking": ["resolving_with_prior"],
    "budgets": [1, 2],
    "long_budget": 4,
}


def good_run(run):
    """A complete results file for one promised run."""
    levels = PLAN["training"][run.training].get("levels", [10, 20])
    return {
        "game": run.folder,
        "training": run.training,
        "thinking": run.thinking,
        "seeds": list(range(run.seeds)),
        "levels": levels,
        "budgets": [1, 2],
        "loss_trained": [[1.0 / n for n in levels]] * run.seeds,
        "loss_thinking": [[[0.9 / n, 0.8 / n] for n in levels]] * run.seeds,
        "long_budget": 4,
        "long_levels": levels[-1:],
        "loss_long": [[0.7]] * run.seeds,
    }


def save(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content))


def git(folder, *words):
    who = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(["git", *who, *words], cwd=folder, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-b", "main")
    return tmp_path


def commit(folder, name, content="x", message="m"):
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    git(folder, "add", "-A")
    git(folder, "commit", "-m", message)


def test_expected_runs_cover_every_kind_and_respect_the_lock():
    open_runs = proof.expected_runs(PLAN, "open")
    locked_runs = proof.expected_runs(PLAN, "locked")
    assert len(open_runs) == 3 * (2 + 1) + 3 * 1  # three kinds of thinking each
    assert {run.folder for run in open_runs} == {"leduc-3", "leduc-5", "goofspiel-4"}
    assert {run.folder for run in locked_runs} == {"leduc-20", "goofspiel-5"}


def save_all(folder, status="open"):
    runs = proof.expected_runs(PLAN, status)
    for run in runs:
        save(folder / run.path, good_run(run))
    return runs


def test_complete_runs_pass(tmp_path):
    save_all(tmp_path)
    check = proof.check_runs(tmp_path, PLAN, "open")
    assert check.passed, check.detail


SPOILED = {
    "no seeds": {"seeds": []},
    "a repeated seed": {"seeds": [0, 0]},
    "a missing budget": {"budgets": [1]},
    "no levels": {"levels": [], "loss_trained": [[], []], "loss_thinking": [[], []]},
    "levels that do not rise": {"levels": [20, 10]},
    "a gap in the thinking losses": {"loss_thinking": [[[0.9, 0.8]]] * 2},
    "a loss that is missing": {"loss_trained": [[None, 0.5]] * 2},
    "a loss that is negative": {"loss_trained": [[-0.5, 0.5]] * 2},
    "no long thinking for the strongest bot": {"long_levels": [10]},
    "the wrong long budget": {"long_budget": 3},
    "another game's results": {"game": "leduc-5"},
    "another kind of training": {"training": "full"},
    "another kind of thinking": {"thinking": "resolving"},
}


@pytest.mark.parametrize("fault", SPOILED)
def test_broken_runs_are_caught(tmp_path, fault):
    runs = save_all(tmp_path)
    target = next(r for r in runs if r.training == "sampled" and r.thinking == "simple")
    save(tmp_path / target.path, {**good_run(target), **SPOILED[fault]})
    assert not proof.check_runs(tmp_path, PLAN, "open").passed


def test_full_training_must_use_the_planned_levels(tmp_path):
    runs = save_all(tmp_path)
    short = good_run(runs[0])
    short.update(levels=[1, 4], long_levels=[4])
    short.update(loss_trained=[[1.0, 0.5]], loss_thinking=[[[0.9, 0.8], [0.4, 0.3]]])
    save(tmp_path / runs[0].path, short)
    assert not proof.check_runs(tmp_path, PLAN, "open").passed


def test_unreadable_files_fail_without_crashing(tmp_path):
    runs = save_all(tmp_path)
    (tmp_path / runs[0].path).write_text('{"game": "leduc-3", ')
    assert not proof.check_runs(tmp_path, PLAN, "open").passed
    save(tmp_path / runs[0].path, {"game": "leduc-3"})
    assert not proof.check_runs(tmp_path, PLAN, "open").passed


def test_missing_runs_are_counted(tmp_path):
    check = proof.check_runs(tmp_path, PLAN, "open")
    assert not check.passed
    assert "12 of 12" in check.detail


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


@pytest.mark.parametrize("edited", proof.FROZEN)
def test_a_changed_plan_or_proof_is_noticed(repo, edited):
    for name in proof.FROZEN:
        commit(repo, name)
    assert not proof.check_plan_frozen(repo).passed  # nobody has approved it yet
    git(repo, "tag", proof.APPROVED_TAG)
    assert proof.check_plan_frozen(repo).passed
    commit(repo, edited, "easier pass marks")
    assert not proof.check_plan_frozen(repo).passed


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


@pytest.mark.parametrize(
    ("answers", "passed"),
    [
        ({str(n): {"answer": "no", "evidence": "x"} for n in range(1, 7)}, True),
        ({str(n): {"answer": "yes", "evidence": "x"} for n in range(1, 6)}, False),
        ({str(n): {"answer": "maybe", "evidence": "x"} for n in range(1, 7)}, False),
        ({str(n): {"answer": "yes", "evidence": ""} for n in range(1, 7)}, False),
    ],
)
def test_every_question_needs_an_answer_with_evidence(answers, passed):
    assert proof.check_answers(answers).passed is passed


def test_solver_checks_must_cover_the_list_and_agree():
    rows = [
        {"game": game, "method": method, "difference": 1e-10}
        for game, method in proof.REQUIRED_SOLVER_CHECKS
    ]
    assert proof.check_solver(rows).passed
    assert not proof.check_solver(rows[1:]).passed
    for wrong in (0.1, -0.1, None, float("nan")):
        assert not proof.check_solver([{**rows[0], "difference": wrong}, *rows[1:]]).passed


def test_a_results_file_cannot_set_its_own_limit():
    rows = [
        {"game": game, "method": method, "difference": 5.0, "limit": 1e9}
        for game, method in proof.REQUIRED_SOLVER_CHECKS
    ]
    assert not proof.check_solver(rows).passed


def test_safe_kinds_may_lower_the_loss_but_not_raise_it():
    rows = [
        {"game": game, "method": method, "difference": 0.0}
        for game, method in proof.REQUIRED_SOLVER_CHECKS
    ]
    safe = [i for i, row in enumerate(rows) if row["method"] == proof.SAFE]
    rows[safe[0]]["difference"] = -0.3
    assert proof.check_solver(rows).passed
    rows[safe[0]]["difference"] = 0.001
    assert not proof.check_solver(rows).passed


def test_summary_says_ready_only_when_everything_passes():
    good, bad = proof.Check("a", True, "fine"), proof.Check("b", False, "broken")
    assert proof.summary([good], 2).endswith("READY FOR STOP 2")
    assert proof.summary([good, bad], 2).endswith("NOT READY FOR STOP 2: 1 check failed")


def test_a_tag_must_be_the_same_on_github(repo, tmp_path_factory):
    remote = tmp_path_factory.mktemp("remote")
    git(remote, "init", "--bare")
    git(repo, "remote", "add", "origin", str(remote))
    commit(repo, "a")
    git(repo, "tag", "ok")
    assert not proof.check_tag_on_github(repo, "ok").passed
    git(repo, "push", "origin", "ok")
    assert proof.check_tag_on_github(repo, "ok").passed
    commit(repo, "b")
    git(repo, "tag", "-f", "ok")
    assert not proof.check_tag_on_github(repo, "ok").passed
