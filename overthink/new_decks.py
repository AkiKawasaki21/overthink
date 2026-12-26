"""Five new decks, run exactly like the decks of the plan, but only with simple and safe thinking.

Leduc with 14, 15, 17, 18 and 19 ranks is not in the plan. These runs test three guesses that were
pushed first (guesses.py). None of the nine answers depends on them.
"""

import json
import subprocess
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

from overthink.fast import built_version
from overthink.guesses import NEW_DECKS, TooEarlyError, changed_since, require_pushed
from overthink.locks import ROOT
from overthink.sweep import Sweep

FOLDER = Path("results/new_decks")
RUNS = FOLDER / "runs"
STARTED = FOLDER / "started.json"
KINDS = ("simple", "resolving")


def small_plan(plan: Mapping) -> dict:
    """The plan with other decks: full training only, and two kinds of thinking."""
    full = {**plan["training"]["full"], "sizes": {"leduc": list(NEW_DECKS)}}
    return {
        **plan,
        "games": {"leduc": {"open": list(NEW_DECKS), "scored": list(NEW_DECKS), "locked": []}},
        "training": {"full": full},
        "thinking": {kind: plan["thinking"][kind] for kind in KINDS},
    }


def sweep_of(plan: Mapping, root: Path = ROOT) -> Sweep:
    """Where the pieces and the results of the new decks are kept."""
    return Sweep(small_plan(plan), root / ".cache" / "new_decks" / built_version(), root / RUNS)


def _git(repo: Path, *words: str) -> str:
    found = subprocess.run(["git", *words], cwd=repo, capture_output=True, text=True, check=False)
    return found.stdout.strip()


def commit_on_github(repo: Path) -> str:
    """The newest commit of this branch, as GitHub itself reports it right now."""
    branch = _git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    answer = _git(repo, "ls-remote", "origin", f"refs/heads/{branch}")
    if not answer:
        raise TooEarlyError(f"GitHub does not answer, or does not know the branch {branch}")
    return answer.split()[0]


def write_down_the_start(repo: Path = ROOT) -> dict:
    """Keep proof that the guesses were on GitHub first. Only the first start counts, and the
    guesses and their rules may not change after it."""
    path = repo / STARTED
    if path.exists():
        started = json.loads(path.read_text())
        require_same_rules(started, repo)
        return started
    require_pushed(NEW_DECKS[0], repo)
    commit = commit_on_github(repo)
    if changed := changed_since(commit, repo):
        raise TooEarlyError(f"commit {commit[:7]} on GitHub has another {changed[0]}")
    content = {
        "guesses_on_github_in": commit,
        "first_run_began": datetime.now(UTC).isoformat(timespec="seconds"),
        "solver": built_version(),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, indent=1) + "\n")
    return content


def require_same_rules(started: Mapping, repo: Path = ROOT) -> None:
    """Stop if a guess, or a rule that judges it, changed after the first deck was run."""
    if changed := changed_since(started["guesses_on_github_in"], repo):
        raise ValueError(f"changed after the new decks were run: {', '.join(changed)}")
