"""Prove that a stage is finished.

Usage: ./run python scripts/prove.py 1            before STOP 1
       ./run python scripts/prove.py prediction   before the locked games may open
       ./run python scripts/prove.py 2            before STOP 2
Prints one PASS or FAIL line per check, then READY FOR ... if all of them pass.
"""

import json
import subprocess
import sys
from pathlib import Path

from overthink import proof
from overthink.locks import PREDICTION, UNLOCK_TAG
from overthink.proof import Check
from overthink.runs import RUNS

ROOT = Path(__file__).resolve().parent.parent
DOCUMENTS = [
    "BRIEF.md",
    "CLAUDE.md",
    "README.md",
    "RELATED.md",
    "PLAN.md",
    "DECISIONS.md",
    "EXPLAIN.md",
    "LOG.md",
]
# what each goal is called in the last line, and in EXPLAIN.md
GOALS = {
    "1": ("STOP 1", "STOP 1"),
    "prediction": ("THE PREDICTION CHECK", "the prediction check"),
    "2": ("STOP 2", "STOP 2"),
}


def read(name: str, empty):
    path = ROOT / name
    return json.loads(path.read_text()) if path.exists() else empty


def prediction() -> str:
    path = ROOT / PREDICTION
    return path.read_text() if path.exists() else ""


def check_quality() -> Check:
    done = subprocess.run([str(ROOT / "check")], capture_output=True, text=True, check=False)
    tests = [line for line in done.stdout.splitlines() if " passed" in line or " failed" in line]
    detail = tests[-1].strip() if tests else "the checks did not finish"
    return Check("Lint, types and tests", done.returncode == 0, detail)


def check_quick_test() -> Check:
    report = read("results/quick_test.json", {"loss_checks": [], "stop_checks": []})
    rows = report["loss_checks"] + report["stop_checks"]
    matched = sum(row["match"] for row in rows)
    detail = f"{matched} of {len(rows)} numbers in the brief match"
    return Check("The quick test is reproduced", bool(rows) and matched == len(rows), detail)


def check_documents(goal: str) -> Check:
    name = "The documents are there and up to date"
    for document in DOCUMENTS:
        path = ROOT / document
        if not path.exists() or not path.read_text().strip():
            return Check(name, False, f"{document} is missing")
    if "How AI was used" not in (ROOT / "README.md").read_text():
        return Check(name, False, "README.md does not say how AI was used")
    if f"*Updated at {goal}.*" not in (ROOT / "EXPLAIN.md").read_text():
        return Check(name, False, f"EXPLAIN.md is not updated for {goal}")
    return Check(name, True, ", ".join(DOCUMENTS))


def before_stop_1(plan: dict) -> list[Check]:
    return [
        check_quality(),
        check_quick_test(),
        proof.check_locked_untouched(ROOT / "results", plan),
        proof.check_still_closed(ROOT),
    ]


def solver_and_open_runs(plan: dict) -> list[Check]:
    """What must hold before the locked games open, and still hold afterwards."""
    solver_checks = read("results/solver_checks.json", [])
    return [
        check_quality(),
        proof.check_tag_on_github(ROOT, proof.APPROVED_TAG),
        proof.check_plan_frozen(ROOT),
        proof.check_solver(solver_checks),
        proof.check_one_solver(ROOT / RUNS, solver_checks),
        proof.check_runs(ROOT / RUNS, plan, "open"),
    ]


def before_the_prediction_check(plan: dict) -> list[Check]:
    return [
        *solver_and_open_runs(plan),
        proof.check_open_answers(plan, ROOT / RUNS),
        proof.check_prediction_ready(ROOT, plan),
        proof.check_locked_untouched(ROOT / "results", plan),
        proof.check_still_closed(ROOT),
    ]


def before_stop_2(plan: dict) -> list[Check]:
    return [
        *solver_and_open_runs(plan),
        proof.check_prediction_first(ROOT, plan),
        proof.check_tag_on_github(ROOT, UNLOCK_TAG),
        proof.check_opening_approved(ROOT, plan),
        proof.check_runs(ROOT / RUNS, plan, "locked"),
        proof.check_answers(plan, ROOT / RUNS, prediction()),
    ]


CHECKS = {"1": before_stop_1, "prediction": before_the_prediction_check, "2": before_stop_2}


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in GOALS:
        print(__doc__)
        return 2
    title, words = GOALS[sys.argv[1]]
    checks = [
        *CHECKS[sys.argv[1]](read("plan.json", {})),
        check_documents(words),
        proof.check_no_co_authors(ROOT),
        proof.check_pushed(ROOT),
    ]
    print(proof.summary(checks, title))
    return 0 if all(check.passed for check in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
