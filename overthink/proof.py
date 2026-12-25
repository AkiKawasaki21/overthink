"""Checks that prove a stage is finished. Used by scripts/prove.py.

Written before Stage 2, so that "done" was defined before the work was. These checks catch
mistakes and shortcuts. They cannot catch someone who sets out to fake results, so the
order of commits on GitHub is the public record.
"""

import json
import math
import re
import subprocess
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

from overthink.answers import (
    TIMINGS,
    Verdict,
    all_answers,
    check_prediction,
    open_answers,
    read_prediction,
)
from overthink.locks import PREDICTION, UNLOCK_TAG, opening_is_approved, prediction_is_public
from overthink.runs import expected_runs, run_problem

APPROVED_TAG = "stop-1-approved"
# The brief, the plan, everything that judges it, and the tests that say the judge is right.
FROZEN = (
    "BRIEF.md",
    "PLAN.md",
    "check",
    "plan.json",
    "scripts/prove.py",
    *(
        f"overthink/{name}.py"
        for name in ("answers", "intervals", "locks", "measures", "proof", "runs", "stopping")
    ),
    *(
        f"tests/{name}.py"
        for name in (
            "conftest",
            "made_up",
            "repos",
            "test_answers",
            "test_cost",
            "test_intervals",
            "test_locks",
            "test_measures",
            "test_proof",
            "test_runs",
            "test_stopping",
        )
    ),
)

OPENSPIEL, LINEAR, COST = "openspiel", "linear programming", "cost of thinking"
PYTHON = ("python training", "python thinking once", "python thinking every move")
SAFE = ("safe resolving", "safe max-margin")  # how much each raises the loss, solved fully
REFUSES = "refuses while locked"  # 0 if the fast solver refused, 1 if it ran
# The most two methods may disagree, in chips per hand (for costs, as a share of the cost).
# Set here, never in a results file. Python and C++ are compared on short runs, because
# rounding errors grow in long ones.
LIMITS = {
    OPENSPIEL: 1e-6,
    LINEAR: 1e-5,
    COST: 1e-9,
    REFUSES: 0.0,
    **dict.fromkeys(PYTHON, 1e-9),
    **dict.fromkeys(SAFE, 1e-6),
}
REQUIRED_SOLVER_CHECKS = (
    *((f"leduc-{ranks}", OPENSPIEL) for ranks in (3, 4, 5, 6, 8, 10, 13)),
    *((f"leduc-{ranks}", LINEAR) for ranks in (3, 4, 5, 6, 8, 10, 13, 16, 20)),
    *((f"liars_dice-{sides}", OPENSPIEL) for sides in (3, 4, 5, 6)),
    *((f"goofspiel-{cards}", OPENSPIEL) for cards in (4, 5)),
    *(
        (game, method)
        for game in ("leduc-3", "leduc-5", "leduc-8", "leduc-13", "liars_dice-3", "goofspiel-4")
        for method in (*PYTHON, COST)
    ),
    *((game, method) for game in ("leduc-3", "liars_dice-3", "goofspiel-4") for method in SAFE),
    *((game, REFUSES) for game in ("leduc-20", "liars_dice-6", "goofspiel-5")),
)
# Every kind of thinking must have been given the very same trained bots, judged the same way.
SAME_BOTS = (
    "solver",
    "seeds",
    "levels",
    "loss_trained",
    "random_play_loss",
    "positions_per_level",
)


class Check(NamedTuple):
    """One line of the proof."""

    name: str
    passed: bool
    detail: str


def check_runs(folder: Path, plan: Mapping, status: str) -> Check:
    """Every promised results file exists, is complete and is about the right bots."""
    name = f"All {status} runs are complete"
    runs = expected_runs(plan, status)
    missing = [run for run in runs if not (folder / run.path).exists()]
    if missing:
        return Check(name, False, f"{len(missing)} of {len(runs)} files are missing")
    bots: dict[tuple[str, str], tuple] = {}
    for run in runs:
        try:
            content = json.loads((folder / run.path).read_text())
            problem = run_problem(content, run, plan)
            made = tuple(content[field] for field in SAME_BOTS)
        except (ValueError, KeyError, TypeError) as error:
            problem, made = f"cannot be read ({type(error).__name__}: {error})", ()
        if not problem and bots.setdefault((run.folder, run.training), made) != made:
            problem = "used other trained bots than the files next to it"
        if problem:
            return Check(name, False, f"{run.path} {problem}")
    return Check(name, True, f"{len(runs)} files, every level, seed and budget present")


def check_one_solver(folder: Path, rows: Sequence[Mapping]) -> Check:
    """The solver that was checked is the one that made every result."""
    name = "Every result comes from the solver that was checked"
    checked = {row.get("solver") for row in rows}
    used = {json.loads(path.read_text()).get("solver") for path in folder.rglob("*.json")}
    passed = len(checked) == 1 and checked == used and None not in checked
    return Check(
        name, passed, f"checked {sorted(map(str, checked))}, used {sorted(map(str, used))}"
    )


def _locked_names(plan: Mapping) -> list[str]:
    return sorted({run.folder for run in expected_runs(plan, "locked")})


def check_locked_untouched(results: Path, plan: Mapping) -> Check:
    """No file anywhere in the results folder is about a locked game."""
    names = _locked_names(plan)
    found = sorted(
        str(path.relative_to(results))
        for path in results.rglob("*")
        if any(name in str(path.relative_to(results)) for name in names)
    )
    detail = f"found {found[0]}" if found else f"no results for {', '.join(names)}"
    return Check("Locked games are untouched", not found, detail)


def _git(repo: Path, *words: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *words], cwd=repo, capture_output=True, text=True, check=False)


def _last_commit(repo: Path, path: str) -> str:
    return _git(repo, "log", "-1", "--format=%H", "--", path).stdout.strip()


def _first_commit_naming(repo: Path, names: Sequence[str]) -> str:
    """The oldest commit that added or changed a results file about these games."""
    log = _git(repo, "log", "--reverse", "--format=commit %H", "--name-only", "--", "results")
    commit = ""
    for line in log.stdout.splitlines():
        if line.startswith("commit "):
            commit = line.removeprefix("commit ")
        elif any(name in line for name in names):
            return commit
    return ""


def check_prediction_first(repo: Path, plan: Mapping) -> Check:
    """PREDICTION.md was last changed in a commit before any locked result appeared."""
    name = "The prediction came before the locked runs"
    last_prediction = _last_commit(repo, "PREDICTION.md")
    if not _git(repo, "show", "HEAD:PREDICTION.md").stdout.strip():
        return Check(name, False, "PREDICTION.md is missing or empty")
    first_result = _first_commit_naming(repo, _locked_names(plan))
    if not first_result:
        return Check(name, False, "no locked results are committed yet")
    passed = _came_before(repo, last_prediction, first_result)
    detail = f"prediction {last_prediction[:7]}, first locked result {first_result[:7]}"
    return Check(name, passed, detail)


def _came_before(repo: Path, first: str, second: str) -> bool:
    """Whether one commit is a true ancestor of another."""
    earlier = _git(repo, "merge-base", "--is-ancestor", first, second)
    return earlier.returncode == 0 and first != second


def check_opening_approved(repo: Path, plan: Mapping) -> Check:
    """The author's approval holds the final prediction and came before any locked result."""
    name = "The author approved opening the locked games first"
    if not opening_is_approved(repo):
        return Check(name, False, f"no tag {UNLOCK_TAG} with this {PREDICTION}")
    approved = _git(repo, "rev-parse", f"refs/tags/{UNLOCK_TAG}^{{commit}}").stdout.strip()
    first_result = _first_commit_naming(repo, _locked_names(plan))
    passed = bool(first_result) and _came_before(repo, approved, first_result)
    detail = f"approved {approved[:7]}, first locked result {first_result[:7] or 'missing'}"
    return Check(name, passed, detail)


def check_still_closed(repo: Path) -> Check:
    """Nobody has opened the locked games: the approval tag is neither here nor on GitHub."""
    here = _git(repo, "tag", "--list", UNLOCK_TAG).stdout.strip()
    there = _git(repo, "ls-remote", "--tags", "origin", UNLOCK_TAG)
    passed = not here and there.returncode == 0 and not there.stdout.strip()
    detail = "waiting for the author" if passed else f"the tag {UNLOCK_TAG} exists"
    return Check("The locked games are still closed", passed, detail)


def check_prediction_ready(repo: Path, plan: Mapping) -> Check:
    """PREDICTION.md is on GitHub and names every number the tests need."""
    name = "The prediction is complete and on GitHub"
    if not prediction_is_public(repo):
        return Check(name, False, f"{PREDICTION} is not on GitHub as it is here")
    try:
        check_prediction(read_prediction((repo / PREDICTION).read_text()), plan)
    except (ValueError, KeyError, TypeError) as error:
        return Check(name, False, f"incomplete ({type(error).__name__}: {error})")
    return Check(name, True, f"covers {', '.join(_locked_names(plan))}")


def check_tag_on_github(repo: Path, tag: str) -> Check:
    """The tag exists here and points at the same commit on GitHub."""
    here = _git(repo, "rev-parse", "--verify", f"{tag}^{{commit}}").stdout.strip()
    listed = _git(repo, "ls-remote", "--tags", "origin", tag, f"{tag}^{{}}").stdout.split()
    passed = bool(here) and here in listed
    return Check(f"The tag {tag} is on GitHub", passed, f"at {here[:7]}" if passed else "it is not")


def check_plan_frozen(repo: Path) -> Check:
    """The plan, and the code that judges it, are exactly what was approved."""
    name = "The plan and this proof are unchanged since STOP 1"
    if _git(repo, "rev-parse", "--verify", APPROVED_TAG).returncode != 0:
        return Check(name, False, f"the tag {APPROVED_TAG} does not exist yet")
    changed = _git(repo, "diff", "--name-only", APPROVED_TAG, "--", *FROZEN).stdout
    return Check(name, not changed, f"changed: {changed.split()}" if changed else "no changes")


def check_no_co_authors(repo: Path) -> Check:
    """No commit message carries a co-author line."""
    messages = _git(repo, "log", "--format=%B").stdout
    found = len(re.findall(r"^\s*co-authored-by:", messages, re.IGNORECASE | re.MULTILINE))
    return Check("No co-author lines in commits", found == 0, f"{found} found")


def check_pushed(repo: Path) -> Check:
    """Everything is committed and on GitHub."""
    name = "Everything is committed and pushed"
    if _git(repo, "status", "--porcelain").stdout.strip():
        return Check(name, False, "there are uncommitted changes")
    here = _git(repo, "rev-parse", "HEAD").stdout.strip()
    there = _git(repo, "rev-parse", "@{upstream}")
    passed = there.returncode == 0 and there.stdout.strip() == here
    return Check(name, passed, f"at {here[:7]}" if passed else "GitHub is behind this folder")


def _within_limit(row: Mapping) -> bool:
    """Whether two methods agree. Safe kinds may lower the loss, only not raise it."""
    difference = row["difference"]
    if difference is None or not math.isfinite(difference):
        return False
    size = difference if row["method"] in SAFE else abs(difference)
    return size <= LIMITS[row["method"]]


def check_solver(rows: Sequence[Mapping]) -> Check:
    """The fast solver agrees with every second opinion the plan lists."""
    name = "The solver agrees with every second opinion"
    seen = {(row["game"], row["method"]) for row in rows}
    missing = [pair for pair in REQUIRED_SOLVER_CHECKS if pair not in seen]
    if missing:
        return Check(name, False, f"{len(missing)} checks missing, first {missing[0]}")
    wrong = [row for row in rows if not _within_limit(row)]
    if wrong:
        return Check(name, False, f"{len(wrong)} disagree, first {wrong[0]['game']}")
    return Check(name, True, f"{len(rows)} comparisons, all within their limits")


def _check_found(name: str, work_out: Callable[[], Mapping[str, Mapping[str, Verdict]]]) -> Check:
    """Work the answers out here, and list them."""
    try:
        found = work_out()
    except (OSError, ValueError, KeyError, TypeError) as error:
        return Check(name, False, f"cannot be worked out ({type(error).__name__}: {error})")
    given = [
        f"{timing.replace('_', ' ')}: "
        + ", ".join(f"{key} {by[timing].answer}" for key, by in found.items() if timing in by)
        for timing in TIMINGS
    ]
    return Check(name, True, "; ".join(given))


def check_open_answers(plan: Mapping, runs: Path) -> Check:
    """Every question the open games can settle has an answer."""
    name = "Every question about the open games has an answer"
    return _check_found(name, lambda: open_answers(plan, runs))


def check_answers(plan: Mapping, runs: Path, prediction: str) -> Check:
    """Every question in the plan has an answer, worked out from the results files."""
    name = "Every question in the plan has an answer"
    return _check_found(name, lambda: all_answers(plan, runs, prediction))


def summary(checks: Sequence[Check], goal: str) -> str:
    """The proof as text, ending in one clear line."""
    lines = [f"{'PASS' if c.passed else 'FAIL'}  {c.name}: {c.detail}" for c in checks]
    failed = sum(not c.passed for c in checks)
    if failed:
        plural = "check" if failed == 1 else "checks"
        lines.append(f"NOT READY FOR {goal}: {failed} {plural} failed")
    else:
        lines.append(f"READY FOR {goal}")
    return "\n".join(lines)
