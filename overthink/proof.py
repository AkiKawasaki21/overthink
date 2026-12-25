"""Checks that prove a stage is finished. Used by scripts/prove.py.

Written before Stage 2, so that "done" was defined before the work was.
"""

import json
import math
import subprocess
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

APPROVED_TAG = "stop-1-approved"
FROZEN = ("PLAN.md", "plan.json", "overthink/proof.py", "scripts/prove.py")
RUNS = Path("results/runs")
QUESTIONS = [str(number) for number in range(1, 7)]
ALLOWED_ANSWERS = {"yes", "no", "not reached"}
SMALLEST_LOSS = -1e-9  # a loss can only be negative by rounding

REQUIRED_SOLVER_CHECKS = (
    *((f"leduc-{ranks}", "openspiel") for ranks in (3, 4, 5, 6, 8, 10, 13)),
    *((f"leduc-{ranks}", "linear programming") for ranks in (3, 4, 5, 6, 8, 10, 13, 16, 20)),
    *((f"leduc-{ranks}", "python reference") for ranks in (3, 5, 8, 13)),
    *((f"liars_dice-{sides}", "openspiel") for sides in (3, 4, 5, 6)),
    *((f"goofspiel-{cards}", "openspiel") for cards in (4, 5)),
    *((game, "safe kinds never hurt") for game in ("leduc-3", "liars_dice-3", "goofspiel-4")),
)


class Check(NamedTuple):
    """One line of the proof."""

    name: str
    passed: bool
    detail: str


class Run(NamedTuple):
    """One results file the plan promises."""

    folder: str
    path: Path
    seeds: int


def expected_runs(plan: Mapping, status: str) -> list[Run]:
    """Every results file promised for `open` or `locked` games."""
    kinds = [*plan["thinking"], *plan["extra_thinking"]]
    runs = []
    for training, setup in plan["training"].items():
        for family, sizes in setup["sizes"].items():
            for size in sizes:
                if size not in plan["games"][family][status]:
                    continue
                folder = f"{family}-{size}"
                runs += [
                    Run(folder, Path(folder) / f"{training}-{kind}.json", setup["seeds"])
                    for kind in kinds
                ]
    return runs


def _numbers(value) -> Iterable:
    if isinstance(value, list):
        for item in value:
            yield from _numbers(item)
    else:
        yield value


def _problem(content: Mapping, seeds: int, budgets: Sequence[int]) -> str | None:
    """What is wrong with one results file, or None."""
    if len(content["seeds"]) < seeds:
        return f"has {len(content['seeds'])} of {seeds} seeds"
    if not set(budgets) <= set(content["budgets"]):
        return "misses some budgets"
    shape = (len(content["seeds"]), len(content["levels"]), len(content["budgets"]))
    trained, thinking = content["loss_trained"], content["loss_thinking"]
    if len(trained) != shape[0] or any(len(row) != shape[1] for row in trained):
        return "has gaps in the trained losses"
    if len(thinking) != shape[0] or any(
        len(rows) != shape[1] or any(len(row) != shape[2] for row in rows) for rows in thinking
    ):
        return "has gaps in the thinking losses"
    for number in _numbers([trained, thinking]):
        if number is None or not math.isfinite(number) or number < SMALLEST_LOSS:
            return f"has an impossible loss: {number}"
    return None


def check_runs(folder: Path, plan: Mapping, status: str) -> Check:
    """Every promised results file exists and is complete."""
    name = f"All {status} runs are complete"
    runs = expected_runs(plan, status)
    missing = [run for run in runs if not (folder / run.path).exists()]
    if missing:
        return Check(name, False, f"{len(missing)} of {len(runs)} files are missing")
    for run in runs:
        problem = _problem(json.loads((folder / run.path).read_text()), run.seeds, plan["budgets"])
        if problem:
            return Check(name, False, f"{run.path} {problem}")
    return Check(name, True, f"{len(runs)} files, every seed and budget present")


def check_locked_untouched(folder: Path, plan: Mapping) -> Check:
    """No locked game has been trained or thought about."""
    touched = sorted(
        {r.folder for r in expected_runs(plan, "locked") if (folder / r.folder).exists()}
    )
    detail = f"found results for {', '.join(touched)}" if touched else "no results exist for them"
    return Check("Locked games are untouched", not touched, detail)


def _git(repo: Path, *words: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *words], cwd=repo, capture_output=True, text=True, check=False)


def _commits(repo: Path, *paths: str) -> list[str]:
    """Commits that touched these paths, newest first."""
    return _git(repo, "log", "--format=%H", "--", *paths).stdout.split()


def check_prediction_first(repo: Path, plan: Mapping) -> Check:
    """PREDICTION.md was last changed in a commit before any locked result appeared."""
    name = "The prediction came before the locked runs"
    predicted = _commits(repo, "PREDICTION.md")
    folders = sorted({str(RUNS / run.folder) for run in expected_runs(plan, "locked")})
    unlocked = _commits(repo, *folders)
    if not predicted:
        return Check(name, False, "PREDICTION.md is not committed")
    if not unlocked:
        return Check(name, False, "no locked results are committed yet")
    last_prediction, first_result = predicted[0], unlocked[-1]
    earlier = _git(repo, "merge-base", "--is-ancestor", last_prediction, first_result)
    passed = earlier.returncode == 0 and last_prediction != first_result
    detail = f"prediction {last_prediction[:7]}, first locked result {first_result[:7]}"
    return Check(name, passed, detail)


def check_plan_frozen(repo: Path) -> Check:
    """The plan, and the code that judges it, are exactly what was approved."""
    name = "The plan and this proof are unchanged since STOP 1"
    if _git(repo, "rev-parse", "--verify", APPROVED_TAG).returncode != 0:
        return Check(name, False, f"the tag {APPROVED_TAG} does not exist yet")
    changed = _git(repo, "diff", "--name-only", APPROVED_TAG, "--", *FROZEN).stdout
    return Check(name, not changed, f"changed: {changed.split()}" if changed else "no changes")


def check_no_co_authors(repo: Path) -> Check:
    """No commit message carries a co-author line."""
    messages = _git(repo, "log", "--format=%B").stdout.lower()
    found = messages.count("co-authored-by")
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


def check_solver(rows: Sequence[Mapping]) -> Check:
    """The fast solver agrees with every second opinion the plan lists."""
    name = "The solver agrees with every second opinion"
    seen = {(row["game"], row["method"]) for row in rows}
    missing = [pair for pair in REQUIRED_SOLVER_CHECKS if pair not in seen]
    if missing:
        return Check(name, False, f"{len(missing)} checks missing, first {missing[0]}")
    wrong = [row for row in rows if not row["difference"] <= row["limit"]]
    if wrong:
        return Check(name, False, f"{len(wrong)} disagree, first {wrong[0]['game']}")
    return Check(name, True, f"{len(rows)} comparisons, all within their limits")


def check_answers(answers: Mapping) -> Check:
    """Each of the six questions has a clear answer with evidence."""
    name = "Every question in the plan has an answer"
    for question in QUESTIONS:
        entry = answers.get(question, {})
        if entry.get("answer") not in ALLOWED_ANSWERS or not entry.get("evidence"):
            return Check(name, False, f"question {question} has no clear answer with evidence")
    given = ", ".join(f"{q}: {answers[q]['answer']}" for q in QUESTIONS)
    return Check(name, True, given)


def summary(checks: Sequence[Check], stop: int) -> str:
    """The proof as text, ending in one clear line."""
    lines = [f"{'PASS' if c.passed else 'FAIL'}  {c.name}: {c.detail}" for c in checks]
    failed = sum(not c.passed for c in checks)
    if failed:
        plural = "check" if failed == 1 else "checks"
        lines.append(f"NOT READY FOR STOP {stop}: {failed} {plural} failed")
    else:
        lines.append(f"READY FOR STOP {stop}")
    return "\n".join(lines)
