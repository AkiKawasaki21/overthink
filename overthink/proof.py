"""Checks that prove a stage is finished. Used by scripts/prove.py.

Written before Stage 2, so that "done" was defined before the work was. These checks catch
mistakes and shortcuts. They cannot catch someone who sets out to fake results, so the
order of commits on GitHub is the public record.
"""

import json
import math
import re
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

OPENSPIEL, LINEAR, PYTHON = "openspiel", "linear programming", "python reference"
SAFE = "safe kinds never hurt"
# The most two methods may disagree, in chips per hand. Set here, never in a results file.
LIMITS = {OPENSPIEL: 1e-6, LINEAR: 1e-5, PYTHON: 1e-9, SAFE: 1e-6}
REQUIRED_SOLVER_CHECKS = (
    *((f"leduc-{ranks}", OPENSPIEL) for ranks in (3, 4, 5, 6, 8, 10, 13)),
    *((f"leduc-{ranks}", LINEAR) for ranks in (3, 4, 5, 6, 8, 10, 13, 16, 20)),
    *((f"leduc-{ranks}", PYTHON) for ranks in (3, 5, 8, 13)),
    *((f"liars_dice-{sides}", OPENSPIEL) for sides in (3, 4, 5, 6)),
    *((f"goofspiel-{cards}", OPENSPIEL) for cards in (4, 5)),
    *((game, SAFE) for game in ("leduc-3", "liars_dice-3", "goofspiel-4")),
)


class Check(NamedTuple):
    """One line of the proof."""

    name: str
    passed: bool
    detail: str


class Run(NamedTuple):
    """One results file the plan promises."""

    folder: str
    training: str
    thinking: str
    seeds: int

    @property
    def path(self) -> Path:
        return Path(self.folder) / f"{self.training}-{self.thinking}.json"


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
                runs += [Run(folder, training, kind, setup["seeds"]) for kind in kinds]
    return runs


def _numbers(value) -> Iterable:
    if isinstance(value, list):
        for item in value:
            yield from _numbers(item)
    else:
        yield value


def _has_shape(value, shape: Sequence[int]) -> bool:
    """Whether nested lists have exactly these lengths."""
    if not shape:
        return not isinstance(value, list)
    if not isinstance(value, list) or len(value) != shape[0]:
        return False
    return all(_has_shape(item, shape[1:]) for item in value)


def _rising(values: Sequence[float]) -> bool:
    return bool(values) and all(b > a for a, b in zip(values, values[1:], strict=False))


def _setup_problem(content: Mapping, run: Run, plan: Mapping) -> str | None:
    """Whether the file is about the right run and covers what the plan promised."""
    setup = plan["training"][run.training]
    named = (content["game"], content["training"], content["thinking"])
    if named != (run.folder, run.training, run.thinking):
        return f"holds results for {named}"
    if len(set(content["seeds"])) < run.seeds or len(set(content["seeds"])) != len(
        content["seeds"]
    ):
        return f"needs {run.seeds} different seeds"
    if not set(plan["budgets"]) <= set(content["budgets"]):
        return "misses some budgets"
    levels = content["levels"]
    if not _rising(levels) or len(levels) < setup.get("min_levels", 1):
        return "has too few training levels, or they do not rise"
    if not set(setup.get("levels", [])) <= set(levels):
        return "misses some planned training levels"
    if content["long_budget"] != plan["long_budget"] or levels[-1] not in content["long_levels"]:
        return "misses long thinking for the strongest bot"
    return None


def run_problem(content: Mapping, run: Run, plan: Mapping) -> str | None:
    """What is wrong with one results file, or None."""
    problem = _setup_problem(content, run, plan)
    if problem:
        return problem
    seeds, levels = len(content["seeds"]), len(content["levels"])
    shapes = {
        "loss_trained": (seeds, levels),
        "loss_thinking": (seeds, levels, len(content["budgets"])),
        "loss_long": (seeds, len(content["long_levels"])),
    }
    for field, shape in shapes.items():
        if not _has_shape(content[field], shape):
            return f"has gaps in {field}"
        for number in _numbers(content[field]):
            if number is None or not math.isfinite(number) or number < SMALLEST_LOSS:
                return f"has an impossible loss: {number}"
    return None


def check_runs(folder: Path, plan: Mapping, status: str) -> Check:
    """Every promised results file exists, is complete and is about the right game."""
    name = f"All {status} runs are complete"
    runs = expected_runs(plan, status)
    missing = [run for run in runs if not (folder / run.path).exists()]
    if missing:
        return Check(name, False, f"{len(missing)} of {len(runs)} files are missing")
    for run in runs:
        try:
            problem = run_problem(json.loads((folder / run.path).read_text()), run, plan)
        except (ValueError, KeyError, TypeError) as error:
            problem = f"cannot be read ({type(error).__name__}: {error})"
        if problem:
            return Check(name, False, f"{run.path} {problem}")
    return Check(name, True, f"{len(runs)} files, every level, seed and budget present")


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
    earlier = _git(repo, "merge-base", "--is-ancestor", last_prediction, first_result)
    passed = earlier.returncode == 0 and last_prediction != first_result
    detail = f"prediction {last_prediction[:7]}, first locked result {first_result[:7]}"
    return Check(name, passed, detail)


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
    size = difference if row["method"] == SAFE else abs(difference)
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
