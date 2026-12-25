"""Prove that a stage is finished.

Usage: ./run python scripts/prove.py 1    (or 2)
Prints one PASS or FAIL line per check, then READY FOR STOP n if all of them pass.
"""

import json
import subprocess
import sys
from pathlib import Path

from overthink import proof
from overthink.locks import PREDICTION
from overthink.proof import Check
from overthink.runs import RUNS

ROOT = Path(__file__).resolve().parent.parent
DOCUMENTS = ["README.md", "RELATED.md", "PLAN.md", "DECISIONS.md", "EXPLAIN.md", "LOG.md"]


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


def check_documents(stop: int) -> Check:
    name = "The documents are there and up to date"
    for document in DOCUMENTS:
        path = ROOT / document
        if not path.exists() or not path.read_text().strip():
            return Check(name, False, f"{document} is missing")
    if "How AI was used" not in (ROOT / "README.md").read_text():
        return Check(name, False, "README.md does not say how AI was used")
    if f"*Updated at STOP {stop}.*" not in (ROOT / "EXPLAIN.md").read_text():
        return Check(name, False, f"EXPLAIN.md is not updated for STOP {stop}")
    return Check(name, True, ", ".join(DOCUMENTS))


def checks_for(stop: int) -> list[Check]:
    plan = read("plan.json", {})
    runs = ROOT / RUNS
    ending = [proof.check_no_co_authors(ROOT), proof.check_pushed(ROOT)]
    if stop == 1:
        untouched = proof.check_locked_untouched(ROOT / "results", plan)
        return [check_quality(), check_quick_test(), check_documents(1), untouched, *ending]
    solver_checks = read("results/solver_checks.json", [])
    return [
        check_quality(),
        proof.check_tag_on_github(ROOT, proof.APPROVED_TAG),
        proof.check_plan_frozen(ROOT),
        proof.check_solver(solver_checks),
        proof.check_one_solver(runs, solver_checks),
        proof.check_runs(runs, plan, "open"),
        proof.check_prediction_first(ROOT, plan),
        proof.check_runs(runs, plan, "locked"),
        proof.check_answers(plan, runs, prediction()),
        check_documents(2),
        *ending,
    ]


def main() -> int:
    if sys.argv[1:] not in (["1"], ["2"]):
        print(__doc__)
        return 2
    stop = int(sys.argv[1])
    checks = checks_for(stop)
    print(proof.summary(checks, stop))
    return 0 if all(check.passed for check in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
