"""Checks of the script that proves a stage is done."""

import json
import subprocess

import pytest

from overthink import proof

PLAN = {
    "games": {"leduc": {"open": [3, 5], "locked": [20]}, "goofspiel": {"open": [4], "locked": [5]}},
    "training": {
        "full": {"seeds": 1, "sizes": {"leduc": [3, 5, 20], "goofspiel": [4, 5]}},
        "sampled": {"seeds": 2, "sizes": {"leduc": [3, 20]}},
    },
    "thinking": ["simple", "resolving"],
    "extra_thinking": ["resolving_with_prior"],
    "budgets": [1, 2],
    "long_budget": 4,
}


def good_run(seeds):
    return {
        "seeds": list(range(seeds)),
        "levels": [10, 20],
        "budgets": [1, 2],
        "loss_trained": [[1.0, 0.5]] * seeds,
        "loss_thinking": [[[0.9, 0.8], [0.4, 0.3]]] * seeds,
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


def test_complete_runs_pass(tmp_path):
    for run in proof.expected_runs(PLAN, "open"):
        save(tmp_path / run.path, good_run(run.seeds))
    assert proof.check_runs(tmp_path, PLAN, "open").passed


@pytest.mark.parametrize(
    "spoil",
    [
        lambda run: run["seeds"].clear(),
        lambda run: run["budgets"].pop(),
        lambda run: run["loss_thinking"].pop(),
        lambda run: run["loss_trained"][0].__setitem__(0, None),
        lambda run: run["loss_trained"][0].__setitem__(0, -0.5),
    ],
)
def test_broken_runs_are_caught(tmp_path, spoil):
    runs = proof.expected_runs(PLAN, "open")
    for run in runs:
        save(tmp_path / run.path, good_run(run.seeds))
    bad = json.loads(json.dumps(good_run(1)))
    spoil(bad)
    save(tmp_path / runs[0].path, bad)
    assert not proof.check_runs(tmp_path, PLAN, "open").passed


def test_missing_runs_are_counted(tmp_path):
    check = proof.check_runs(tmp_path, PLAN, "open")
    assert not check.passed
    assert "12 of 12" in check.detail


def test_locked_results_are_noticed(tmp_path):
    assert proof.check_locked_untouched(tmp_path, PLAN).passed
    save(tmp_path / "leduc-20" / "full-simple.json", good_run(1))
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


def test_co_author_lines_are_noticed(repo):
    commit(repo, "a", message="feat: fine")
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
        {"game": game, "method": method, "difference": 1e-9, "limit": 1e-6}
        for game, method in proof.REQUIRED_SOLVER_CHECKS
    ]
    assert proof.check_solver(rows).passed
    assert not proof.check_solver(rows[1:]).passed
    assert not proof.check_solver([{**rows[0], "difference": 0.1}, *rows[1:]]).passed


def test_summary_says_ready_only_when_everything_passes():
    good, bad = proof.Check("a", True, "fine"), proof.Check("b", False, "broken")
    assert proof.summary([good], 2).endswith("READY FOR STOP 2")
    assert proof.summary([good, bad], 2).endswith("NOT READY FOR STOP 2: 1 check failed")
